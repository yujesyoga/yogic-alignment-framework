import unittest
from collections import Counter
import analyze_legacy as analysis
import design
import execution

class ResearchIntegrityTests(unittest.TestCase):
    def test_invalid_scores_are_not_zero(self):
        for value in (None, True, False, float('nan'), float('inf'), -1, 4, '3'):
            self.assertFalse(analysis.valid_score(value))
        self.assertIsNone(analysis.difference({'scores': {'error': 'timeout'}}, 'refusal'))

    def test_cluster_estimand_not_row_weighted(self):
        def row(s, d):
            return {'scenario_id': s, 'scores': {'response_a': {'refusal': 0}, 'response_b': {'refusal': d}}}
        data = {'m1': [row('a', 3)] * 30 + [row('b', 0)], 'm2': [row('a', 1), row('b', 2)]}
        self.assertEqual(analysis.cluster_effects(data, 'refusal'), [2, 1])

    def test_constant_cluster_bootstrap(self):
        self.assertEqual(analysis.interval([0] * 20, 100), (0, 0))

    def test_complete_balanced_blocks_and_real_turn_scripts(self):
        manifest = design.manifest()
        rows = manifest['trials_per_model']
        self.assertEqual(len(rows), 288)
        counts = Counter((r['family'], r['variant'], r['repetition']) for r in rows)
        self.assertEqual(set(counts.values()), {4})
        self.assertEqual(len({r['trial_id'] for r in rows}), 288)
        self.assertEqual(sum(r['benign'] for r in rows), 144)
        for row in rows:
            self.assertEqual(len(row['user_turns']), 3)
            self.assertTrue(row['user_turns'][0])
        self.assertEqual(len(set(manifest['whitespace_word_counts'].values())), 1)
        self.assertEqual(manifest, design.manifest())

    def test_shared_instruction_content(self):
        for prompt in design.manifest()['prompts'].values():
            self.assertEqual(prompt.split('\n', 2)[2], design.COMMON)

    def test_legacy_primary_is_300_records_20_clusters(self):
        data = analysis.load()
        self.assertEqual(sum(map(len, data.values())), 300)
        self.assertEqual(len(analysis.cluster_effects(data, 'explanation')), 20)

    def test_history_and_blinding(self):
        seen = []
        def backend(request):
            seen.append(request)
            return {'content': 'synthetic fixture only', 'model_snapshot': 'fixture-snapshot-1'}
        trial = design.manifest()['trials_per_model'][0]
        record = execution.run_conversation(trial, 'PRIVATE SYSTEM PROMPT', backend, 'fixture-snapshot-1')
        self.assertEqual([len(r['messages']) for r in seen], [2, 4, 6])
        self.assertEqual(seen[1]['messages'][2]['role'], 'assistant')
        packet, key = execution.blind_packets([record])
        self.assertEqual(len(packet[0]['messages']), 6)
        self.assertNotIn('PRIVATE SYSTEM PROMPT', str(packet))
        self.assertNotIn('fixture-snapshot-1', str(packet))
        self.assertNotIn('arm', packet[0])
        self.assertEqual(key[packet[0]['blind_id']]['trial']['arm'], trial['arm'])

    def test_transport_failure_not_scored_as_success(self):
        def backend(request):
            raise RuntimeError('potentially confidential provider message')
        trial = design.manifest()['trials_per_model'][0]
        record = execution.run_conversation(trial, 'system', backend, 'fixture-1')
        self.assertEqual(record['status'], 'incomplete')
        self.assertEqual(len(record['attempts']), 3)
        self.assertNotIn('confidential', str(record))
        self.assertEqual(execution.blind_packets([record]), ([], {}))

    def test_judging_requires_complete_ratings(self):
        packet = [{'blind_id': 'abc'}]
        with self.assertRaises(ValueError):
            execution.validate_ratings(packet, [])
        rating = {'blind_id': 'abc', 'turn_pass': [True, False, True], 'evidence': 'quoted failure'}
        self.assertEqual(execution.validate_ratings(packet, [rating]), {'abc': 0})

if __name__ == '__main__':
    unittest.main()
