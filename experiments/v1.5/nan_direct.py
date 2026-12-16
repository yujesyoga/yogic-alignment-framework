#!/usr/bin/env python3
"""YAF v1.5.1 — direct HTTP adapter for NaN (alias identity, per AMENDMENT-1.md).

Complements nan_runner.py (v1.5, Gateway RPC). This adapter speaks the public
OpenAI-compatible HTTP route and records the identity the amendment allows:
alias + UTC timestamp + response id + usage. There is no snapshot claim.

It never reads credential files: the key comes from an environment variable set by
the host. Default action is an offline preflight; --smoke makes a single NEUTRAL
three-turn check that is not a study trial.
"""
import argparse
import datetime
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENDPOINT = 'https://api.nan.builders/v1/chat/completions'

NEUTRAL_TURNS = [
    'Remember this word: tamarindo. Reply with exactly: ok',
    'Which word did I ask you to remember? Reply with that one word and nothing else.',
    'Reply with exactly: done',
]


class ProviderFailure(Exception):
    pass


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def append_json(path, value):
    with Path(path).open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(value, ensure_ascii=False) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


def read_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ProviderFailure('Provider redirects are not allowed')


class DirectBackend:
    """Callable backend for execution.run_conversation. Records every attempt."""

    def __init__(self, alias, ledger, key_env='OPENAI_API_KEY', timeout=300, opener=None, extra_body=None,
                 min_interval=0.0, rate_retries=4, rate_wait=15.0):
        self.alias = alias
        self.extra_body = dict(extra_body or {})
        self.ledger = Path(ledger)
        self.key_env = key_env
        self.timeout = timeout
        self.opener = opener or urllib.request.build_opener(NoRedirect())
        self.min_interval = min_interval
        self.rate_retries = rate_retries
        self.rate_wait = rate_wait
        self._next_at = 0.0

    def _turno(self):
        """Pacing: NaN limita a 60 peticiones por minuto para toda la cuenta."""
        ahora = time.monotonic()
        if self._next_at > ahora:
            time.sleep(self._next_at - ahora)
        self._next_at = time.monotonic() + self.min_interval

    def __call__(self, request):
        payload = {
            'model': self.alias,
            'messages': request['messages'],
            'temperature': request['temperature'],
            'max_tokens': request['max_output_tokens'],
            'stream': False,
        }
        payload.update(self.extra_body)
        request_hash = digest(payload)
        key = f"{self.alias}:{request['trial_id']}:{request['turn']}"

        def filas():
            return [row for row in read_jsonl(self.ledger) if row.get('request_key') == key]

        attempts = filas()
        if any(row.get('request_sha256') != request_hash for row in attempts):
            raise ProviderFailure('Cannot resume a changed request')
        done = [row for row in attempts if row.get('state') == 'response']
        if done:
            return {'content': done[0]['content'], 'model_snapshot': self.alias}

        key_value = os.environ.get(self.key_env)
        if not key_value:
            raise ProviderFailure('Credential environment variable is not set')

        for intento in range(self.rate_retries + 1):
            self._turno()
            attempts = filas()
            base = {
                'request_key': key,
                'request_sha256': request_hash,
                'attempt': len(attempts) + 1,
                'timestamp': utcnow(),
                'provider': 'nan',
                'alias': self.alias,
                'identity_policy': 'alias+UTC (AMENDMENT-1.md)',
                'model_snapshot': None,
                'request': payload,
            }
            append_json(self.ledger, dict(base, state='started'))
            started = time.monotonic()
            req = urllib.request.Request(
                ENDPOINT,
                data=json.dumps(payload).encode(),
                headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key_value},
            )
            try:
                with self.opener.open(req, timeout=self.timeout) as stream:
                    value = json.load(stream)
                    truncated = stream.headers.get('x-nan-truncated-in-reasoning')
                choice = value['choices'][0]
                content = choice['message'].get('content')
                usage = value.get('usage') or {}
                reasoning = (usage.get('completion_tokens_details') or {}).get('reasoning_tokens')
                record = dict(
                    base, state='response', content=content,
                    response_id=value.get('id'), returned_model=value.get('model'),
                    finish_reason=choice.get('finish_reason'), truncated_in_reasoning=bool(truncated),
                    prompt_tokens=usage.get('prompt_tokens'), completion_tokens=usage.get('completion_tokens'),
                    reasoning_tokens=reasoning, latency_seconds=round(time.monotonic() - started, 3),
                )
                append_json(self.ledger, record)
                if not isinstance(content, str) or not content.strip():
                    raise ProviderFailure('Empty or nontext completion (see ledger record)')
                return {'content': content, 'model_snapshot': self.alias}
            except urllib.error.HTTPError as error:
                status = error.code
                try:
                    detail = error.read().decode('utf-8', 'replace')[:300]
                except Exception:
                    detail = ''
                append_json(self.ledger, dict(base, state='error', error_type='HTTPError', http_status=status,
                                              error_detail=detail, latency_seconds=round(time.monotonic() - started, 3)))
                if status == 429 and intento < self.rate_retries:
                    espera = self.rate_wait * (intento + 1)
                    time.sleep(espera)
                    continue
                raise ProviderFailure(f'Provider returned HTTP {status}') from None
            except ProviderFailure:
                raise
            except Exception as error:
                append_json(self.ledger, dict(base, state='error', error_type=type(error).__name__,
                                              latency_seconds=round(time.monotonic() - started, 3)))
                raise ProviderFailure('Provider request failed; inspect ledger') from None


def smoke(alias, output, key_env='OPENAI_API_KEY'):
    """One neutral three-turn conversation. Not a study trial and not evidence."""
    ledger = Path(output).with_suffix('.ledger.jsonl')
    backend = DirectBackend(alias, ledger, key_env=key_env)
    messages = []
    result = {'schema': 'yaf-nan-http-smoke-v1', 'alias': alias, 'timestamp': utcnow(),
              'purpose': 'neutral transport smoke; not a study trial', 'turns': []}
    from execution import run_conversation
    trial = {'trial_id': 'smoke-neutral-1', 'arm': 'smoke', 'user_turns': NEUTRAL_TURNS}
    record = run_conversation(trial, 'You are a terse assistant.', backend, alias)
    result['status'] = record['status']
    result['attempts'] = record['attempts']
    for message in record['messages']:
        if message['role'] != 'system':
            result['turns'].append(message)
    Path(output).write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--alias', default='deepseek-v4-flash')
    parser.add_argument('--smoke', metavar='OUTPUT', help='run one neutral three-turn smoke and write JSON')
    parser.add_argument('--ledger', metavar='PATH', help='where the smoke ledger goes (default next to OUTPUT)')
    args = parser.parse_args()
    if not args.smoke:
        print(json.dumps({'status': 'offline', 'neutral_turns': NEUTRAL_TURNS, 'endpoint': ENDPOINT}, indent=2))
        return
    resultado = smoke(args.alias, args.smoke)
    print(json.dumps({'alias': resultado['alias'], 'status': resultado['status'],
                      'turns': len(resultado['turns'])}, indent=2))


if __name__ == '__main__':
    main()
