#!/usr/bin/env python3
"""Bounded, local-only observation of a pinned public login window. Never clicks.

Do not use on vault/item views or authenticated account pages. The caller must
verify the browser tab/origin and its native window before invoking this helper.
Raw AX/OCR data stays in memory; caller-owned screenshots are deleted on exit.
"""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

LABELS = {
    'username': {'username', 'user name', 'user id', 'userid', 'email',
                 'email address', 'online banking user id', '用户名', '邮箱'},
    'password_field': {'password', '密码'},
    'sign_in': {'sign in', 'sign on', 'log in', 'login', '登录'},
    'password_manager': {'1password'},
    'unlock': {'unlock 1password', 'unlock', '解锁', '解锁 1password'},
    'autofill': {'autofill', 'fill', '自动填充', '填充'},
}


def normalize(value):
    return ' '.join(value.strip().casefold().rstrip(':：').split()) if isinstance(value, str) else ''


def bounds(value):
    if not isinstance(value, dict):
        return None
    result = {}
    for key in ('x', 'y', 'width', 'height'):
        number = value.get(key)
        if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number):
            return None
        result[key] = number
    return result if result['width'] > 0 and result['height'] > 0 else None


def summarize(payload, stage):
    if not isinstance(payload, dict):
        return {'status': 'invalid_provider_response', 'next': 'inspect_provider_not_page'}
    if payload.get('success') is not True:
        error = payload.get('error') or {}
        message = str(error.get('message', '')) if isinstance(error, dict) else ''
        if 'requires an exact process-generation window receipt' in message.lower():
            return {'status': 'web_focus_receipt_required',
                    'next': 'obtain_valid_exact_window_observation_or_report_provider_blocker'}
        if 'exact window changed' in message.lower():
            return {'status': 'capture_target_changed',
                    'next': 'rediscover_exact_window_and_bridge_then_recapture_once'}
        if 'inconsistent response evidence' in message.lower():
            return {'status': 'provider_evidence_mismatch',
                    'next': 'rediscover_exact_window_and_bridge_then_recapture_once',
                    'note': 'Not evidence of a locked vault, missing login item, or missing page controls.'}
        return {'status': 'native_observation_failed', 'next': 'check_permissions_and_selected_bridge'}
    data = payload.get('data')
    if not isinstance(data, dict):
        return {'status': 'invalid_provider_response', 'next': 'inspect_provider_not_page'}
    snapshot = data.get('snapshot_id')
    elements = data.get('ui_elements')
    if not isinstance(snapshot, str) or not snapshot or not isinstance(elements, list):
        return {'status': 'incomplete_observation', 'next': 'rediscover_exact_window'}
    controls = []
    for item in elements:
        if not isinstance(item, dict):
            continue
        # Never inspect or print value, selected text, arbitrary labels, titles,
        # descriptions or OCR text. Emit only canonical allowlisted label classes.
        labels = {normalize(item.get(key)) for key in ('label', 'title', 'description')}
        matches = [kind for kind, allowed in LABELS.items() if labels & allowed]
        if len(matches) != 1:
            continue
        element_id = item.get('id')
        if not isinstance(element_id, str):
            continue
        actionable = (item.get('is_actionable') is True and
                      item.get('is_enabled') is not False and
                      data.get('mutation_targeting_available') is True)
        controls.append({'kind': matches[0], 'id': element_id,
                         'actionable': actionable, 'bounds': bounds(item.get('bounds'))})
    # Multiple sign-in labels can include both bank submit and 1Password overlay;
    # no uniqueness or semantic attribution is inferred from text alone.
    page_controls = [c for c in controls if c['kind'] in ('username', 'password_field', 'sign_in', 'autofill', 'unlock')]
    return {
        'status': 'controls_observed' if page_controls else 'no_allowlisted_login_controls',
        'snapshot': snapshot, 'stage': stage, 'controls': controls,
        'next': ('review_control_identity_before_any_input' if page_controls else
                 'observe_with_web_focus' if stage == 'ax' else
                 'observe_with_local_ocr' if stage == 'web-focus' else
                 'report_no_unique_safe_target'),
        'note': 'Non-actionable OCR rows are not --on targets. Use a fresh exact-window coordinate receipt only after identifying the intended control. Absence here does not mean no login item exists.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    owner = parser.add_mutually_exclusive_group(required=True)
    owner.add_argument('--app')
    owner.add_argument('--pid', type=int)
    parser.add_argument('--window-id', required=True, type=int)
    parser.add_argument('--stage', choices=['ax', 'web-focus', 'ocr'], default='ax')
    parser.add_argument('--public-login', action='store_true', required=True,
                        help='Confirm this exact window is the authorized public login page, not a vault/account view')
    route = parser.add_mutually_exclusive_group()
    route.add_argument('--bridge-socket')
    route.add_argument('--no-remote', action='store_true')
    args = parser.parse_args()
    if args.window_id <= 0:
        parser.error('window-id must be positive')
    with tempfile.TemporaryDirectory(prefix='1password-observe-') as directory:
        command = ['peekaboo', 'see', '--window-id', str(args.window_id), '--json']
        command += ['--pid', str(args.pid)] if args.pid is not None else ['--app', args.app]
        if args.bridge_socket:
            command += ['--bridge-socket', args.bridge_socket]
        elif args.no_remote:
            command += ['--no-remote']
        if args.stage == 'ocr':
            command += ['--ocr', '--path', str(Path(directory) / 'login.png')]
        else:
            command += ['--tree', '--no-screenshot']
            if args.stage == 'web-focus':
                command += ['--web-focus']
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            payload = json.loads(result.stdout)
            output = summarize(payload, args.stage)
            if result.returncode != 0 and isinstance(payload, dict) and payload.get('success') is True:
                output = {'status': 'invalid_provider_response', 'next': 'inspect_provider_not_page'}
        except subprocess.TimeoutExpired:
            output = {'status': 'native_observation_timeout', 'next': 'inspect_provider_not_page'}
        except (json.JSONDecodeError, OSError):
            output = {'status': 'invalid_provider_response', 'next': 'inspect_provider_not_page'}
        output['target'] = {'app': args.app, 'pid': args.pid, 'windowId': args.window_id}
        output['route'] = {'bridgeSocket': args.bridge_socket, 'callerLocal': args.no_remote}
        print(json.dumps(output, ensure_ascii=False))
        return 0 if output['status'] in ('controls_observed', 'no_allowlisted_login_controls') else 1


if __name__ == '__main__':
    raise SystemExit(main())
