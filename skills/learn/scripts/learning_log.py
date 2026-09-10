#!/usr/bin/env python3
"""Record one learning event; both Typst logs read the same atomic JSON store."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile

STORE = Path('learning-log/events.json')
FIELDS = {'id', 'date', 'session', 'unit', 'source', 'question', 'answer',
          'score', 'feedback', 'next', 'status', 'errors', 'evidence', 'supersedes'}
ERROR_FIELDS = {'id', 'status', 'correction', 'action', 'category', 'evidence'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def validate(event):
    require(isinstance(event, dict), 'event must be an object')
    require(not event.keys() - FIELDS, 'unknown event fields')
    for key in ('id', 'date', 'session', 'unit', 'source', 'next'):
        require(text(event.get(key)), f'{key} is required text')
    from datetime import date
    date.fromisoformat(event['date'])
    for key, value in event.items():
        if key != 'errors':
            require(text(value), f'{key} must be nonempty text')
    if any(k in event for k in ('answer', 'score', 'question')):
        for key in ('question', 'answer', 'score', 'feedback'):
            require(text(event.get(key)), f'attempt requires {key}')
    require(event.get('status', 'doing') in ('todo', 'doing', 'review', 'done'), 'bad unit status')
    if event.get('status') == 'done':
        require(text(event.get('evidence')), 'done requires explain/apply/trap evidence')
    errors = event.get('errors', [])
    require(isinstance(errors, list), 'errors must be an array')
    ids = set()
    for error in errors:
        require(isinstance(error, dict) and not error.keys() - ERROR_FIELDS, 'bad error fields')
        for key, value in error.items():
            require(text(value), f'error {key} must be text')
        require(text(error.get('id')) and error['id'] not in ids, 'missing/duplicate error id')
        ids.add(error['id'])
        require(error.get('status') in ('open', 'review', 'closed'), 'bad error status')
        if error['status'] == 'closed':
            require(text(error.get('evidence')), 'closed requires distinct-review evidence; agent must verify it')


def load(root):
    data = json.loads((root / STORE).read_text())
    require(isinstance(data, list), 'invalid event store')
    ids = set()
    for event in data:
        validate(event)
        require(event['id'] not in ids, 'duplicate stored event id')
        ids.add(event['id'])
    return data


def atomic(path, content):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as out:
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


@contextmanager
def locked(root):
    # Lock the directory, not the replaced data inode. No stale lock files.
    fd = os.open(root, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def attach(root):
    for name in ('tasklog.typ', 'errorlog.typ'):
        require((root / name).is_file(), f'missing {name}; initialize workspace first')
    folder = root / STORE.parent
    folder.mkdir(exist_ok=True)
    if not (root / STORE).exists():
        atomic(root / STORE, '[]\n')
    load(root)
    asset = Path(__file__).resolve().parents[1] / 'assets/learning-log.typ'
    atomic(folder / 'view.typ', asset.read_text())
    for name, mode in (('tasklog.typ', 'task'), ('errorlog.typ', 'error')):
        path = root / name
        old = path.read_bytes().decode('utf-8')
        marker = '// learn-log: managed view\n'
        if marker in old:
            continue
        # Existing content remains byte-for-byte as a suffix: no parser or invented history.
        prefix = (marker + '#import "learning-log/view.typ": learning-log\n'
                  f'#learning-log("{mode}")\n\n'
                  '= Legacy baseline (before event logging)\n'
                  'Historical snapshot; later events above supersede its current-state claims.\n\n')
        atomic(path, prefix + old)


def record(root, event):
    validate(event)
    data = load(root)
    for existing in data:
        if existing['id'] == event['id']:
            require(existing == event, 'event id conflict; append a new correction instead')
            return 'unchanged ' + event['id']
    if 'supersedes' in event:
        require(text(event.get('feedback')), 'correction requires explanatory feedback')
        require(any(e['id'] == event['supersedes'] for e in data), 'supersedes must reference an existing event')
    known = {}
    for previous in data:
        for error in previous.get('errors', []):
            known.setdefault(error['id'], {}).update(error)
    for error in event.get('errors', []):
        merged = {**known.get(error['id'], {}), **error}
        require(text(merged.get('correction')) and text(merged.get('action')),
                'new error requires correction and action (including legacy error adoption)')
    data.append(event)
    atomic(root / STORE, json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    return 'recorded ' + event['id']


def context(root, limit, unit):
    data = load(root)
    units, errors = {}, {}
    for event in data:
        summary = units.setdefault(event['unit'], {})
        for key in ('status', 'score', 'next'):
            if key in event:
                summary[key] = event[key]
                summary[key + '_event'] = event['id']
        for error in event.get('errors', []):
            current = errors.setdefault(error['id'], {})
            if error['status'] != current.get('status'):
                current.pop('evidence', None)
                current.pop('evidence_event', None)
            current.update(error)
            if 'evidence' in error:
                current['evidence_event'] = event['id']
            current.update(unit=event['unit'], event=event['id'])
    recent = [e for e in data if not unit or e['unit'] == unit]
    return {'legacy': 'For pre-adoption evidence, consult learning-log/README.md and learning-log/legacy/ if present; otherwise read legacy sections in tasklog.typ/errorlog.typ. Imported state does not require rereading the whole archive.',
            'units': {k: v for k, v in units.items() if not unit or k == unit},
            'errors': [e for e in errors.values() if e['status'] != 'closed' and (not unit or e['unit'] == unit)],
            'recent': recent[-limit:] if limit else []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Exact study workspace, not its project parent')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('attach', help='Preserve legacy logs; attach shared live Typst view')
    add = sub.add_parser('record', help='Append one event from stdin or --json')
    add.add_argument('--json', help='Event JSON; default stdin')
    ctx = sub.add_parser('context', help='Current units, active errors, recent events')
    ctx.add_argument('--limit', type=int, default=3)
    ctx.add_argument('--unit')
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    try:
        require(root.is_dir(), 'workspace does not exist')
        with locked(root):
            if args.command == 'attach':
                attach(root)
                print('attached; legacy preserved')
            elif args.command == 'record':
                event = json.loads(args.json if args.json is not None else sys.stdin.read())
                print(record(root, event))
            else:
                require(args.limit >= 0, 'limit must be nonnegative')
                print(json.dumps(context(root, args.limit, args.unit), ensure_ascii=False))
        return 0
    except (ValueError, OSError) as exc:
        print(f'learning-log: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
