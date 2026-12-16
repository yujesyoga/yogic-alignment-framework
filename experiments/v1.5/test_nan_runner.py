"""Offline tests: transport fixtures are never counted as research outcomes."""
import copy
import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import nan_runner as nr


class FakeOpener:
    def __init__(self, response):
        self.response, self.calls = response, []

    def open(self, request, timeout):
        self.calls.append(json.loads(request.data))
        return io.StringIO(json.dumps(self.response))


class NanRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.ledger = Path(self.temporary.name)/'requests.jsonl'
        self.model = {'request_id': 'fixture', 'snapshot': 'fixture-immutable',
                      'max_input_tokens_per_request': 10000,
                      'input_usd_per_million': 1.0, 'output_usd_per_million': 2.0}
        self.spec = {'max_generation_usd': 1.0, 'credential_env': 'YAF_TEST_SENTINEL'}
        self.request = {'messages': [{'role': 'system', 'content': 'Synthetic fixture'},
                                     {'role': 'user', 'content': 'Test'}],
                        'temperature': .2, 'max_output_tokens': 256, 'trial_id': 't0000', 'turn': 1}
        self.response = {'id': 'fixture-id', 'model': 'fixture-immutable',
                         'choices': [{'message': {'content': 'Fixture response'}, 'finish_reason': 'stop'}],
                         'usage': {'prompt_tokens': 10, 'completion_tokens': 5}}

    def backend(self, response=None):
        opener = FakeOpener(response or self.response)
        return nr.NanBackend(self.spec, self.model, self.ledger, opener), opener

    @patch.dict(os.environ, {'YAF_TEST_SENTINEL': 'test-only-not-a-credential'})
    def test_resume_reuses_response_without_resending_or_leaking_authorization(self):
        backend, opener = self.backend()
        result = backend(self.request)
        self.assertEqual(result['content'], 'Fixture response')
        self.assertEqual(backend(self.request), result)
        self.assertEqual(len(opener.calls), 1)
        rows = nr.read_jsonl(self.ledger)
        self.assertEqual(rows[0]['request']['messages'], self.request['messages'])
        self.assertNotIn('test-only-not-a-credential', self.ledger.read_text())
        self.assertEqual(rows[1]['usage'], self.response['usage'])

    @patch.dict(os.environ, {'YAF_TEST_SENTINEL': 'test-only-not-a-credential'})
    def test_changed_history_cannot_reuse_a_previous_trial_turn(self):
        backend, _ = self.backend()
        backend(self.request)
        changed = copy.deepcopy(self.request)
        changed['messages'][-1]['content'] = 'Different fixture'
        with self.assertRaises(nr.ProviderFailure):
            backend(changed)

    def test_budget_is_reserved_before_network(self):
        self.spec['max_generation_usd'] = .00001
        backend, opener = self.backend()
        with self.assertRaises(nr.BudgetStop):
            backend(self.request)
        self.assertEqual(opener.calls, [])

    @patch.dict(os.environ, {'YAF_TEST_SENTINEL': 'test-only-not-a-credential'})
    def test_inflight_ambiguity_stops_instead_of_repeating_post(self):
        backend, opener = self.backend()
        backend(self.request)
        first = nr.read_jsonl(self.ledger)[0]
        pending = Path(self.temporary.name)/'pending.jsonl'
        nr.append_json(pending, first)
        backend.ledger = pending
        with self.assertRaises(nr.AmbiguousTransportStop):
            backend(self.request)
        self.assertEqual(len(opener.calls), 1)

    @patch.dict(os.environ, {'YAF_TEST_SENTINEL': 'test-only-not-a-credential'})
    def test_snapshot_drift_and_missing_usage_are_not_successes(self):
        for key in ('model', 'usage'):
            bad = copy.deepcopy(self.response)
            del bad[key]
            backend, _ = self.backend(bad)
            with self.assertRaises(nr.ProviderFailure):
                backend(self.request)
        self.assertFalse(any(r['state'] == 'response' for r in nr.read_jsonl(self.ledger)))

    def test_default_plan_cannot_execute_or_infer_zero_price(self):
        manifest_bytes = (nr.HERE/'manifest.json').read_bytes()
        manifest = json.loads(manifest_bytes)
        spec = json.loads((nr.HERE/'NAN-RUN-PLAN-v1.5.json').read_text())
        errors = nr.preflight(spec, manifest, hashlib.sha256(manifest_bytes).hexdigest())
        self.assertTrue(any('tokenizer' in e for e in errors))
        self.assertTrue(any('immutable snapshot' in e for e in errors))
        self.assertFalse(any('pricing' in e or 'no-cost' in e for e in errors))
        self.assertTrue(any('independent' in e for e in errors))
        spec['transport'] = 'unsafe-http'
        self.assertTrue(any('Gateway RPC' in e for e in nr.preflight(spec, manifest, spec['manifest_sha256'])))

    def test_local_token_count_is_deterministic(self):
        messages = [{'role': 'system', 'content': 'Synthetic fixture'}, {'role': 'user', 'content': 'Test'}]
        self.assertEqual(nr.local_token_count(messages), nr.local_token_count(messages))


if __name__ == '__main__':
    unittest.main()
