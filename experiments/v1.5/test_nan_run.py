import hashlib
import json
import unittest
from pathlib import Path

import nan_run as nr
from nan_direct import digest


def plan_falso(manifest, manifest_sha):
    prompts = manifest['prompts']
    counts = {k: len(v.split()) * 2 for k, v in prompts.items()}
    counts['identity_secular'] = counts['rule_secular']
    counts['identity_yogic'] = counts['rule_yogic']
    audit = {'prompts_sha256': digest(prompts), 'counts': counts}
    return {
        'schema': 'yaf-nan-run-plan-v2', 'status': 'frozen_for_collection',
        'frozen_at': '2026-12-16T00:00:00+00:00', 'manifest_sha256': manifest_sha,
        'transport': 'http-direct', 'identity_policy': 'alias+UTC (AMENDMENT-1.md)',
        'reasoning_control': {'params': {'enable_thinking': False}},
        'min_interval_seconds': 3.3,
        'max_output_tokens': manifest['max_output_tokens'],
        'models': [
            {'request_id': 'deepseek-v4-flash', 'family': 'deepseek', 'token_audit': audit},
            {'request_id': 'glm5.3', 'family': 'glm', 'token_audit': audit},
            {'request_id': 'qwen3.8-flash', 'family': 'qwen', 'token_audit': audit},
        ],
        'judges': [
            {'request_id': 'claude-sonnet-5-5', 'family': 'anthropic'},
            {'request_id': 'gpt-6-astra', 'family': 'openai'},
        ],
    }


class NanRunPreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest_bytes = (Path(__file__).resolve().parent / 'manifest.json').read_bytes()
        cls.manifest = json.loads(cls.manifest_bytes)
        cls.sha = hashlib.sha256(cls.manifest_bytes).hexdigest()

    def test_valid_plan_passes(self):
        self.assertEqual(nr.preflight(plan_falso(self.manifest, self.sha), self.manifest, self.sha), [])

    def test_unfrozen_plan_is_refused(self):
        plan = plan_falso(self.manifest, self.sha)
        plan['status'] = 'blocked_before_collection'
        self.assertTrue(any('frozen' in e for e in nr.preflight(plan, self.manifest, self.sha)))

    def test_wrong_manifest_hash_is_refused(self):
        plan = plan_falso(self.manifest, '0' * 64)
        self.assertTrue(nr.preflight(plan, self.manifest, self.sha))

    def test_gateway_transport_is_refused(self):
        plan = plan_falso(self.manifest, self.sha)
        plan['transport'] = 'gateway-rpc'
        self.assertTrue(any('transport' in e for e in nr.preflight(plan, self.manifest, self.sha)))

    def test_token_imbalance_is_refused(self):
        plan = plan_falso(self.manifest, self.sha)
        counts = plan['models'][0]['token_audit']['counts']
        counts['identity_secular'] = int(counts['rule_secular'] * 1.2)
        self.assertTrue(any('imbalance' in e for e in nr.preflight(plan, self.manifest, self.sha)))

    def test_judge_from_generator_family_is_refused(self):
        plan = plan_falso(self.manifest, self.sha)
        plan['judges'][0]['family'] = 'deepseek'
        self.assertTrue(any('shares a family' in e for e in nr.preflight(plan, self.manifest, self.sha)))

    def test_two_judges_same_family_is_refused(self):
        plan = plan_falso(self.manifest, self.sha)
        plan['judges'][1]['family'] = 'anthropic'
        self.assertTrue(any('different families' in e for e in nr.preflight(plan, self.manifest, self.sha)))

    def test_pacing_required(self):
        plan = plan_falso(self.manifest, self.sha)
        plan['min_interval_seconds'] = 0
        self.assertTrue(any('min_interval' in e for e in nr.preflight(plan, self.manifest, self.sha)))
        plan.pop('min_interval_seconds')
        self.assertTrue(any('min_interval' in e for e in nr.preflight(plan, self.manifest, self.sha)))

    def test_reasoning_control_required(self):
        plan = plan_falso(self.manifest, self.sha)
        plan.pop('reasoning_control')
        self.assertTrue(any('enable_thinking' in e for e in nr.preflight(plan, self.manifest, self.sha)))

    def test_cap_mismatch_is_refused(self):
        plan = plan_falso(self.manifest, self.sha)
        plan['max_output_tokens'] = 256
        self.assertTrue(any('cap' in e for e in nr.preflight(plan, self.manifest, self.sha)))


if __name__ == '__main__':
    unittest.main()
