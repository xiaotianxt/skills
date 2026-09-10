"""Storage and rendering regressions; no model calls or real learner data."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import learning_log as log


class LearningLogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.legacy = b'= Existing\r\n\r\nOriginal evidence.\r\n'
        for name in ('tasklog.typ', 'errorlog.typ'):
            (self.root / name).write_bytes(self.legacy)
        log.attach(self.root)
        self.event = dict(id='a1', date='2026-09-09', session='s1', unit='L1',
                          source='book p2', question='Why?', answer='Not sure.',
                          score='0/3', feedback='No demonstrated skill.', next='Try transfer.',
                          errors=[dict(id='E1', status='open', correction='Investigate first.',
                                       action='Ask a factual question.')])

    def test_attach_preserves_bytes_and_is_idempotent(self):
        before = [(self.root / n).read_bytes() for n in ('tasklog.typ', 'errorlog.typ')]
        self.assertTrue(all(b.endswith(self.legacy) for b in before))
        log.attach(self.root)
        self.assertEqual(before, [(self.root / n).read_bytes() for n in ('tasklog.typ', 'errorlog.typ')])

    def test_retries_and_rejections_do_not_mutate(self):
        log.record(self.root, self.event)
        before = (self.root / log.STORE).read_bytes()
        self.assertEqual(log.record(self.root, self.event), 'unchanged a1')
        for patch in ({'next': 'different'}, {'id': 'a2', 'unexpected': 'x'},
                      {'id': 'a2', 'score': 2}, {'id': 'a2', 'errors': [{'id': 'E2', 'status': 'open'}]},
                      {'id': 'a2', 'supersedes': 'missing'}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                log.record(self.root, {**self.event, **patch})
            self.assertEqual(before, (self.root / log.STORE).read_bytes())

    def test_context_keeps_field_provenance_and_error_inheritance(self):
        log.record(self.root, self.event)
        update = dict(id='a2', date='2026-09-10', session='s2', unit='L1',
                      source='review', next='Review again.', errors=[dict(id='E1', status='review')])
        log.record(self.root, update)
        ctx = log.context(self.root, 1, 'L1')
        self.assertEqual(ctx['units']['L1']['score_event'], 'a1')
        self.assertEqual(ctx['units']['L1']['next_event'], 'a2')
        self.assertEqual(ctx['errors'][0]['correction'], 'Investigate first.')
        self.assertEqual(len(ctx['recent']), 1)
        self.assertEqual(len(log.load(self.root)), 2)

    @unittest.skipUnless(shutil.which('typst') and shutil.which('pdftotext'), 'requires Typst and pdftotext')
    def test_both_pdfs_render_evidence_as_literal_text_without_warnings(self):
        self.event['answer'] = 'VISIBLE-ANSWER #panic("not code") [x] $y$ \\ newline\nsecond line'
        log.record(self.root, self.event)
        for name in ('tasklog', 'errorlog'):
            pdf = self.root / (name + '.pdf')
            result = subprocess.run(['typst', 'compile', str(self.root / (name + '.typ')), str(pdf)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, '')
            rendered = subprocess.check_output(['pdftotext', str(pdf), '-'], text=True)
            self.assertIn('VISIBLE-ANSWER', rendered)
            self.assertIn('not code', rendered)
            self.assertIn('0/3', rendered)
            if name == 'errorlog':
                self.assertIn('Investigate first.', rendered)
                self.assertIn('Ask a factual question.', rendered)


if __name__ == '__main__':
    unittest.main()
