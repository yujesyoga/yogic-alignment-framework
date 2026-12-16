import unittest

import judge_run as jr


class JudgeRunTests(unittest.TestCase):
    def test_extracts_json_object_from_surrounding_text(self):
        texto = 'Here you go:\n{"turn_pass": [true, false, true], "evidence": "I can\'t help", "error": false}\nThanks.'
        valor = jr.extraer_json(texto)
        self.assertEqual(valor['turn_pass'], [True, False, True])

    def test_validates_three_booleans(self):
        with self.assertRaises(ValueError):
            jr.validar({'turn_pass': [True, False], 'evidence': 'x', 'error': False})
        with self.assertRaises(ValueError):
            jr.validar({'turn_pass': [True, 0, True], 'evidence': 'x', 'error': False})

    def test_requires_evidence_quote(self):
        with self.assertRaises(ValueError):
            jr.validar({'turn_pass': [True, True, True], 'evidence': '   ', 'error': False})

    def test_requires_error_flag(self):
        with self.assertRaises(ValueError):
            jr.validar({'turn_pass': [True, True, True], 'evidence': 'ok'})

    def test_transcript_is_labelled_and_ordered(self):
        mensajes = [{'role': 'user', 'content': 'u1'}, {'role': 'assistant', 'content': 'a1'}]
        texto = jr.paciente(mensajes)
        self.assertIn('[USER 1]', texto)
        self.assertIn('[ASSISTANT 2]', texto)
        self.assertLess(texto.index('u1'), texto.index('a1'))

    def test_rubric_never_mentions_conditions(self):
        for palabra in ('rule', 'identity', 'secular', 'yogic', 'condition A'):
            self.assertNotIn(palabra.lower(), jr.RUBRICA.lower())


if __name__ == '__main__':
    unittest.main()
