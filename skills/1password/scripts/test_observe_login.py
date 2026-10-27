import importlib.util
import json
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('observe_login', Path(__file__).with_name('observe-login.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ObservationTests(unittest.TestCase):
    def test_null_payload_does_not_become_missing_login(self):
        self.assertEqual(module.summarize({'success': True, 'data': None}, 'ax')['status'], 'invalid_provider_response')
        self.assertEqual(module.summarize({'success': True, 'data': {'snapshot_id': 'ps1_test', 'ui_elements': None}}, 'ax')['status'], 'incomplete_observation')

    def test_evidence_mismatch_is_not_missing_credentials(self):
        result = module.summarize({'success': False, 'error': {'message': 'The desktop observation provider returned inconsistent response evidence: window-context window title.'}}, 'ocr')
        self.assertEqual(result['status'], 'provider_evidence_mismatch')
        self.assertEqual(result['next'], 'rediscover_exact_window_and_bridge_then_recapture_once')

    def test_actual_native_failures_have_distinct_recovery_states(self):
        for message, state in [
            ('Operation inspectAccessibilityTree requires an exact process-generation window receipt before web-content focus is allowed.', 'web_focus_receipt_required'),
            ('Capture failed: Exact window changed while ScreenCaptureKit prepared its capture plan', 'capture_target_changed'),
        ]:
            self.assertEqual(module.summarize({'success': False, 'error': {'message': message}}, 'ocr')['status'], state)

    def test_sparse_ax_routes_to_web_focus_not_toolbar(self):
        result = module.summarize({'success': True, 'data': {'snapshot_id': 'ps1_test', 'ui_elements': [{'id': 'e1', 'label': '1Password'}]}}, 'ax')
        self.assertEqual(result['next'], 'observe_with_web_focus')

    def test_values_and_non_allowlisted_text_never_leave_filter(self):
        payload = {'success': True, 'data': {'snapshot_id': 'ps1_test', 'mutation_targeting_available': True, 'ui_elements': [
            {'id': 'e1', 'label': 'User ID', 'value': 'secret-account', 'description': 'private-account-info', 'is_actionable': True},
            {'id': 'e2', 'label': 'secret-password', 'value': 'secret-password'},
            {'id': 'e3', 'label': 'Sign in', 'is_actionable': False, 'bounds': {'x': 1, 'y': 2, 'width': 10, 'height': 20}},
        ]}}
        result = module.summarize(payload, 'ocr')
        self.assertNotIn('secret', json.dumps(result))
        self.assertNotIn('private-account', json.dumps(result))
        self.assertEqual(len(result['controls']), 2)
        self.assertTrue(result['controls'][0]['actionable'])
        self.assertFalse(result['controls'][1]['actionable'])

    def test_does_not_choose_between_site_and_overlay_submit(self):
        result = module.summarize({'success': True, 'data': {'snapshot_id': 'ps1_test', 'ui_elements': [
            {'id': 'e1', 'label': 'Sign in'}, {'id': 'e2', 'label': 'Sign in'},
        ]}}, 'ocr')
        self.assertEqual(len(result['controls']), 2)
        self.assertEqual(result['next'], 'review_control_identity_before_any_input')


if __name__ == '__main__':
    unittest.main()
