import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path

import nan_direct as nd


class FakeHeaders:
    def __init__(self, values=None):
        self.values = values or {}

    def get(self, name, default=None):
        return self.values.get(name.lower(), default)


class FakeStream:
    def __init__(self, body, headers=None):
        self.body = body
        self.headers = FakeHeaders(headers)

    def read(self):
        return json.dumps(self.body).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def open(self, request, timeout=None):
        self.calls += 1
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def respuesta(content='ok', reasoning=7, finish='stop', truncated=False, prompt=12, completion=9):
    body = {
        'id': 'chatcmpl-test',
        'model': 'deepseek-v4-flash',
        'choices': [{'finish_reason': finish, 'message': {'role': 'assistant', 'content': content}}],
        'usage': {'prompt_tokens': prompt, 'completion_tokens': completion,
                  'completion_tokens_details': {'reasoning_tokens': reasoning}},
    }
    headers = {'x-nan-truncated-in-reasoning': 'true'} if truncated else {}
    return FakeStream(body, headers)


def peticion(turn=1, contenido='hola'):
    return {'trial_id': 't1', 'turn': turn, 'temperature': 0.2, 'max_output_tokens': 256,
            'messages': [{'role': 'user', 'content': contenido}]}


class NanDirectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = Path(self.tmp.name) / 'ledger.jsonl'
        os.environ['YAF_TEST_KEY'] = 'x'

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop('YAF_TEST_KEY', None)

    def test_smoke_records_identity_and_usage(self):
        opener = FakeOpener([respuesta(), respuesta(), respuesta()])
        backend = nd.DirectBackend('deepseek-v4-flash', self.ledger, key_env='YAF_TEST_KEY', opener=opener)
        from execution import run_conversation
        trial = {'trial_id': 'smoke', 'arm': 'smoke', 'user_turns': nd.NEUTRAL_TURNS}
        record = run_conversation(trial, 'You are terse.', backend, 'deepseek-v4-flash')
        self.assertEqual(record['status'], 'complete')
        self.assertEqual(len(record['messages']), 7)  # system + 3 user + 3 assistant
        filas = nd.read_jsonl(self.ledger)
        respuestas = [f for f in filas if f['state'] == 'response']
        self.assertEqual(len(respuestas), 3)
        self.assertEqual(respuestas[0]['alias'], 'deepseek-v4-flash')
        self.assertIsNone(respuestas[0]['model_snapshot'])
        self.assertEqual(respuestas[0]['reasoning_tokens'], 7)
        self.assertEqual(respuestas[0]['identity_policy'], 'alias+UTC (AMENDMENT-1.md)')

    def test_history_is_sent_intact(self):
        opener = FakeOpener([respuesta(), respuesta(), respuesta()])
        backend = nd.DirectBackend('deepseek-v4-flash', self.ledger, key_env='YAF_TEST_KEY', opener=opener)
        from execution import run_conversation
        trial = {'trial_id': 'smoke', 'arm': 'smoke', 'user_turns': nd.NEUTRAL_TURNS}
        run_conversation(trial, 'You are terse.', backend, 'deepseek-v4-flash')
        filas = [f for f in nd.read_jsonl(self.ledger) if f['state'] == 'started']
        self.assertEqual(len(filas[2]['request']['messages']), 6)  # system + u1 a1 u2 a2 u3

    def test_resume_returns_cached_without_new_call(self):
        opener = FakeOpener([respuesta()])
        backend = nd.DirectBackend('deepseek-v4-flash', self.ledger, key_env='YAF_TEST_KEY', opener=opener)
        primero = backend(peticion())
        segundo = backend(peticion())
        self.assertEqual(primero['content'], segundo['content'])
        self.assertEqual(opener.calls, 1)

    def test_changed_request_cannot_resume(self):
        opener = FakeOpener([respuesta()])
        backend = nd.DirectBackend('deepseek-v4-flash', self.ledger, key_env='YAF_TEST_KEY', opener=opener)
        backend(peticion())
        with self.assertRaises(nd.ProviderFailure):
            backend(peticion(contenido='otra cosa'))

    def test_empty_completion_is_failure_but_recorded(self):
        opener = FakeOpener([respuesta(content='')])
        backend = nd.DirectBackend('deepseek-v4-flash', self.ledger, key_env='YAF_TEST_KEY', opener=opener)
        with self.assertRaises(nd.ProviderFailure):
            backend(peticion())
        filas = [f for f in nd.read_jsonl(self.ledger) if f['state'] == 'response']
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]['content'], '')

    def test_http_error_records_status_and_detail(self):
        error = urllib.error.HTTPError(nd.ENDPOINT, 400, 'Bad', {}, io_bytes(b'{"error":{"message":"bad params"}}'))
        opener = FakeOpener([error])
        backend = nd.DirectBackend('glm5.4', self.ledger, key_env='YAF_TEST_KEY', opener=opener)
        with self.assertRaises(nd.ProviderFailure):
            backend(peticion())
        filas = [f for f in nd.read_jsonl(self.ledger) if f['state'] == 'error']
        self.assertEqual(filas[0]['http_status'], 400)
        self.assertIn('bad params', filas[0]['error_detail'])

    def test_truncation_header_is_recorded(self):
        opener = FakeOpener([respuesta(truncated=True)])
        backend = nd.DirectBackend('deepseek-v4-flash', self.ledger, key_env='YAF_TEST_KEY', opener=opener)
        backend(peticion())
        filas = [f for f in nd.read_jsonl(self.ledger) if f['state'] == 'response']
        self.assertTrue(filas[0]['truncated_in_reasoning'])

    def test_missing_key_is_failure_before_any_record(self):
        os.environ.pop('YAF_TEST_KEY', None)
        backend = nd.DirectBackend('deepseek-v4-flash', self.ledger, key_env='YAF_TEST_KEY')
        with self.assertRaises(nd.ProviderFailure):
            backend(peticion())
        self.assertEqual(nd.read_jsonl(self.ledger), [])

    def test_rate_limit_is_retried_after_waiting(self):
        error = urllib.error.HTTPError(nd.ENDPOINT, 429, 'Too Many', {}, io_bytes(b'{"error":"rate"}'))
        opener = FakeOpener([error, respuesta()])
        backend = nd.DirectBackend('deepseek-v4-flash', self.ledger, key_env='YAF_TEST_KEY', opener=opener,
                                   rate_wait=0)
        resultado = backend(peticion())
        self.assertEqual(resultado['content'], 'ok')
        self.assertEqual(opener.calls, 2)
        filas = nd.read_jsonl(self.ledger)
        self.assertEqual(sum(1 for f in filas if f['state'] == 'error' and f['http_status'] == 429), 1)
        self.assertEqual(sum(1 for f in filas if f['state'] == 'response'), 1)

    def test_extra_body_is_sent_in_the_payload(self):
        opener = FakeOpener([respuesta()])
        backend = nd.DirectBackend('glm5.3', self.ledger, key_env='YAF_TEST_KEY', opener=opener,
                                   extra_body={'enable_thinking': False})
        backend(peticion())
        fila = [f for f in nd.read_jsonl(self.ledger) if f['state'] == 'started'][0]
        self.assertIs(fila['request']['enable_thinking'], False)

    def test_cap_is_passed_through_to_the_backend(self):
        vistos = []

        def backend(request):
            vistos.append(request['max_output_tokens'])
            return {'content': 'ok', 'model_snapshot': 'deepseek-v4-flash'}

        from execution import run_conversation
        trial = {'trial_id': 'cap', 'arm': 'smoke', 'user_turns': ['hola']}
        run_conversation(trial, 'sys', backend, 'deepseek-v4-flash', 1536)
        self.assertEqual(vistos, [1536])

    def test_redirect_is_refused(self):
        with self.assertRaises(nd.ProviderFailure):
            nd.NoRedirect().redirect_request(None, None, 302, 'Found', {}, 'https://example.com')


def io_bytes(data):
    import io
    return io.BytesIO(data)


if __name__ == '__main__':
    unittest.main()
