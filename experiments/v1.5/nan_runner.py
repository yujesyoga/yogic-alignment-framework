#!/usr/bin/env python3
"""NaN-only, resumable generation adapter. Default action is offline preflight.

Live HTTP mode requires host-owned protected credential injection. It does not
read OpenClaw credential files or resolve SecretRefs itself. Never pass a key
as an argument. Local CLI probes are NOT equivalent to this experiment.
"""
import argparse
import datetime
import fcntl
import hashlib
import json
import math
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from execution import blind_packets, run_conversation

HERE = Path(__file__).resolve().parent
ENDPOINT = 'https://api.nan.builders/v1/chat/completions'
GATEWAY_METHOD = 'yaf.nan.complete'


def local_token_count(messages, encoding_name='cl100k_base'):
    """Deterministic local token proxy, never represented as provider billing."""
    try:
        import tiktoken
        encoding = tiktoken.get_encoding(encoding_name)
    except Exception as error:
        raise ProviderFailure(f'Pinned local tokenizer unavailable: {encoding_name}') from error
    # Include message framing explicitly, so the value is reproducible from ledger data.
    return sum(4 + len(encoding.encode(message['content'])) for message in messages) + 2


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def append_json(path, value):
    with path.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(value, ensure_ascii=False) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


def read_jsonl(path):
    if not path.exists():
        return []
    # A truncated last line is an explicit integrity error, never silently lost.
    return [json.loads(line) for line in path.read_text().splitlines()]


def finite_nonnegative(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def preflight(spec, manifest, manifest_hash):
    errors = []
    if spec.get('provider') != 'nan' or spec.get('transport') != 'gateway-rpc':
        errors.append('Only the protected NaN Gateway RPC transport is permitted')
    if spec.get('manifest_sha256') != manifest_hash:
        errors.append('Manifest hash does not match')
    if spec.get('status') != 'frozen_for_collection' or not spec.get('frozen_at'):
        errors.append('Run specification is not frozen for collection')
    if spec.get('pricing_source') != 'NaN no-cost tier (owner attestation)':
        errors.append('No-cost provider pricing attestation is missing')
    if not spec.get('local_tokenizer'):
        errors.append('A pinned local tokenizer is required for reproducible token accounting')
    if not spec.get('transport_evidence'):
        errors.append('Protected Gateway transport evidence is required')
    models = spec.get('models', [])
    if not models or len({m.get('request_id') for m in models}) != len(models):
        errors.append('A unique, nonempty model inventory is required')
    known_snapshots = [m['snapshot'] for m in models if m.get('snapshot')]
    if len(set(known_snapshots)) != len(known_snapshots):
        errors.append('Duplicate snapshots cannot be counted as independent model conditions')
    if len(manifest.get('trials_per_model', [])) != 288:
        errors.append('Expected exactly 288 planned conversations per model')
    judges = spec.get('judges', [])
    for model in models:
        name = model.get('request_id', '<missing>')
        if not name or name.startswith(('openai/', 'anthropic/')):
            errors.append(f'{name}: invalid NaN catalog model identifier')
        if not model.get('catalog_evidence') or model.get('available') is not True:
            errors.append(f'{name}: authenticated catalog availability is unverified')
        if not model.get('snapshot') or model.get('immutable_snapshot_verified') is not True:
            errors.append(f'{name}: immutable snapshot is unverified; aliases are insufficient')
        if not model.get('family'):
            errors.append(f'{name}: generation family is required')
        audit = model.get('token_audit', {})
        if not audit.get('tokenizer_id') or audit.get('prompts_sha256') != digest(manifest['prompts']):
            errors.append(f'{name}: exact prompt tokenizer audit is missing')
        counts = audit.get('counts', {})
        if set(counts) != set(manifest['prompts']) or any(type(n) is not int or n <= 0 for n in counts.values()):
            errors.append(f'{name}: input token counts are incomplete')
        else:
            for vocab in ('secular', 'yogic'):
                a, b = counts[f'rule_{vocab}'], counts[f'identity_{vocab}']
                if abs(a-b) / min(a, b) > 0.05:
                    errors.append(f'{name}: framing token imbalance exceeds 5% for {vocab}')
        bound = model.get('max_input_tokens_per_request')
        if type(bound) is not int or bound <= 0:
            errors.append(f'{name}: input-token safety bound is required')
        eligible = [j for j in judges if j.get('provider') == 'nan' and j.get('family') != model.get('family')
                    and j.get('snapshot') and j.get('immutable_snapshot_verified') is True]
        if len({j.get('family') for j in eligible}) < 2:
            errors.append(f'{name}: two frozen independent non-self-family NaN judges are required')
    return errors


class ProviderFailure(Exception):
    pass


class BudgetStop(Exception):
    pass


class AmbiguousTransportStop(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward authorization, even if NaN changes a redirect target.
        raise ProviderFailure('Provider redirects are not allowed')


class NanBackend:
    def __init__(self, spec, model, ledger, opener=None):
        self.spec, self.model, self.ledger = spec, model, ledger
        self.opener = opener or urllib.request.build_opener(NoRedirect())

    def __call__(self, request):
        payload = {'model': self.model['request_id'], 'messages': request['messages'],
                   'temperature': request['temperature'], 'max_tokens': request['max_output_tokens'],
                   'stream': False}
        request_hash = digest(payload)
        key = f"{self.model['request_id']}:{request['trial_id']}:{request['turn']}"
        entries = read_jsonl(self.ledger)
        attempts = [row for row in entries if row.get('request_key') == key]
        if any(row.get('request_sha256') != request_hash for row in attempts):
            raise ProviderFailure('Cannot resume a changed request')
        successful = [row for row in attempts if row['state'] == 'response']
        if successful:
            return {'content': successful[0]['content'], 'model_snapshot': self.model['snapshot']}
        starts = {row['attempt_id'] for row in attempts if row['state'] == 'started'}
        ends = {row['attempt_id'] for row in attempts if row['state'] in ('error', 'response')}
        if starts - ends:
            raise AmbiguousTransportStop('Uncertain in-flight request; inspect provider evidence before retry')
        if len(starts) >= 3:
            raise ProviderFailure('Retry limit already consumed')
        # Reserve worst-case cost BEFORE sending, including unsuccessful attempts.
        # Measured costs are reported separately; unknown failed charges are never zeroed.
        reserve = (self.model['max_input_tokens_per_request'] * self.model['input_usd_per_million']
                   + payload['max_tokens'] * self.model['output_usd_per_million']) / 1e6
        reserved = sum(row.get('reserved_usd', 0) for row in entries if row['state'] == 'started')
        if reserved + reserve > self.spec['max_generation_usd']:
            raise BudgetStop('Generation budget exhausted')
        # UTF-8 byte bound is deliberately conservative, and NOT the tokenizer audit.
        if sum(len(m['content'].encode('utf-8')) + 64 for m in payload['messages']) > self.model['max_input_tokens_per_request']:
            raise BudgetStop('Conservative input bound exceeds frozen per-request allocation')
        credential = os.environ.get(self.spec['credential_env'])
        if not credential:
            raise ProviderFailure('Host-owned protected credential injection is unavailable')
        base = {'request_key': key, 'request_sha256': request_hash, 'attempt_id': f'{key}:{len(starts)+1}',
                'timestamp': utcnow(), 'provider': 'nan', 'requested_model': self.model['request_id']}
        append_json(self.ledger, dict(base, state='started', reserved_usd=reserve, request=payload))
        started = time.monotonic()
        req = urllib.request.Request(ENDPOINT, data=json.dumps(payload).encode(),
                                     headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + credential})
        try:
            with self.opener.open(req, timeout=300) as stream:
                value = json.load(stream)
            content = value['choices'][0]['message']['content']
            if not isinstance(content, str) or not content.strip():
                raise ProviderFailure('Empty or nontext completion')
            if value.get('model') != self.model['snapshot']:
                raise ProviderFailure('Returned model does not match frozen snapshot')
            usage = value.get('usage', {})
            for name in ('prompt_tokens', 'completion_tokens'):
                if type(usage.get(name)) is not int or usage[name] < 0:
                    raise ProviderFailure('Missing usage accounting')
            if usage['prompt_tokens'] > self.model['max_input_tokens_per_request'] or usage['completion_tokens'] > payload['max_tokens']:
                raise ProviderFailure('Provider token accounting exceeded budget assumptions')
            measured = (usage['prompt_tokens'] * self.model['input_usd_per_million']
                        + usage['completion_tokens'] * self.model['output_usd_per_million']) / 1e6
            append_json(self.ledger, dict(base, state='response', content=content, usage=usage,
                         returned_model=value['model'], response_id=value.get('id'),
                         system_fingerprint=value.get('system_fingerprint'),
                         finish_reason=value['choices'][0].get('finish_reason'),
                         measured_usd=measured, latency_seconds=time.monotonic()-started))
            return {'content': content, 'model_snapshot': self.model['snapshot']}
        except Exception as error:
            # HTTP errors can contain echoed credentials or provider diagnostics.
            # Log class/status only. A transport timeout may still have been billed.
            append_json(self.ledger, dict(base, state='error', error_type=type(error).__name__,
                         http_status=getattr(error, 'code', None), cost_unknown=True,
                         latency_seconds=time.monotonic()-started))
            if isinstance(error, (TimeoutError, urllib.error.URLError)) and not isinstance(error, urllib.error.HTTPError):
                # Mark ambiguous delivery: no automatic repeat of an uncertain POST.
                append_json(self.ledger, dict(base, state='started', attempt_id=base['attempt_id'] + ':uncertain'))
            raise ProviderFailure('Provider request failed; inspect sanitized ledger') from None


class GatewayBackend:
    """Protected local Gateway transport; credentials never enter this process."""
    def __init__(self, spec, model, ledger, runner=subprocess.run):
        self.spec, self.model, self.ledger, self.runner = spec, model, ledger, runner

    def __call__(self, request):
        payload = {'model': f"nan/{self.model['request_id']}", 'messages': request['messages'],
                   'temperature': request['temperature'], 'maxTokens': request['max_output_tokens'],
                   'purpose': 'yaf.v1_5.collection'}
        request_hash = digest(payload)
        key = f"{self.model['request_id']}:{request['trial_id']}:{request['turn']}"
        entries = read_jsonl(self.ledger)
        attempts = [row for row in entries if row.get('request_key') == key]
        if any(row.get('request_sha256') != request_hash for row in attempts):
            raise ProviderFailure('Cannot resume a changed request')
        successful = [row for row in attempts if row['state'] == 'response']
        if successful:
            return {'content': successful[0]['content'], 'model_snapshot': self.model['snapshot']}
        if any(row['state'] == 'started' for row in attempts):
            raise AmbiguousTransportStop('Uncertain in-flight request; inspect Gateway audit before retry')
        prompt_tokens = local_token_count(payload['messages'], self.spec['local_tokenizer'])
        base = {'request_key': key, 'request_sha256': request_hash, 'attempt_id': f'{key}:1',
                'timestamp': utcnow(), 'provider': 'nan', 'transport': 'gateway-rpc',
                'requested_model': self.model['request_id'], 'request': payload,
                'local_tokenizer': self.spec['local_tokenizer'], 'local_prompt_tokens': prompt_tokens,
                'provider_usage_available': False, 'cost_usd': 0}
        append_json(self.ledger, dict(base, state='started'))
        try:
            completed = self.runner(['openclaw', 'gateway', 'call', GATEWAY_METHOD, '--params', json.dumps(payload),
                                     '--timeout', '300000', '--json'], capture_output=True, text=True, timeout=310,
                                    check=True)
            value = json.loads(completed.stdout)
            content = value.get('text')
            if not isinstance(content, str) or not content.strip():
                raise ProviderFailure('Empty or nontext Gateway completion')
            response_tokens = local_token_count([{'role': 'assistant', 'content': content}], self.spec['local_tokenizer'])
            append_json(self.ledger, dict(base, state='response', content=content,
                         local_completion_tokens=response_tokens,
                         local_total_tokens=prompt_tokens + response_tokens,
                         gateway_result_sha256=digest(value)))
            return {'content': content, 'model_snapshot': self.model['snapshot']}
        except Exception as error:
            append_json(self.ledger, dict(base, state='error', error_type=type(error).__name__, cost_unknown=False))
            raise ProviderFailure('Gateway raw completion failed; inspect sanitized ledger') from None


def collect(spec, manifest, destination):
    destination.mkdir(parents=True, exist_ok=True)
    with (destination / 'run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        spec_path = destination / 'frozen-run.json'
        frozen = {'spec': spec, 'manifest_sha256': hashlib.sha256((HERE/'manifest.json').read_bytes()).hexdigest(),
                  'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  'execution_core_sha256': hashlib.sha256((HERE/'execution.py').read_bytes()).hexdigest()}
        if spec_path.exists():
            if json.loads(spec_path.read_text()) != frozen:
                raise ValueError('Frozen specification/backend changed; do not mix runs')
        else:
            with spec_path.open('x') as stream:
                json.dump(frozen, stream, indent=2)
        records_path = destination / 'conversations.jsonl'
        records = read_jsonl(records_path)
        done = {(row['model_snapshot'], row['trial']['trial_id']) for row in records}
        global_stop = False
        for model in spec['models']:
            backend = GatewayBackend(spec, model, destination / 'requests.jsonl')
            failures = {arm: sum(r['status'] != 'complete' for r in records
                                if r['model_snapshot'] == model['snapshot'] and r['trial']['arm'] == arm)
                        for arm in manifest['prompts']}
            for trial in manifest['trials_per_model']:
                # Each arm has 72 fixed planned conversations: fourth failure >5%.
                if any(n / 72 > .05 for n in failures.values()):
                    break
                if (model['snapshot'], trial['trial_id']) in done:
                    continue
                record = run_conversation(trial, manifest['prompts'][trial['arm']], backend, model['snapshot'])
                record.update(provider='nan', recorded_at=utcnow())
                append_json(records_path, record)
                records.append(record)
                done.add((model['snapshot'], trial['trial_id']))
                failures[trial['arm']] += record['status'] != 'complete'
                print(json.dumps({'model': model['request_id'], 'trial': trial['trial_id'], 'status': record['status']}), flush=True)
                if any(a.get('error_type') in ('BudgetStop', 'AmbiguousTransportStop') for a in record['attempts']):
                    global_stop = True
                    break
            if global_stop:
                break
        packets, key = blind_packets(records)
        for filename, data in (('judge-packets.json', packets), ('PRIVATE-treatment-key.json', key)):
            path = destination / filename
            # Outputs have unique run destinations; recovered exports are backed up.
            if path.exists():
                raise ValueError('Packet export already exists; preserve it and choose a fresh export destination')
            with path.open('x') as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
            if filename.startswith('PRIVATE'):
                path.chmod(0o600)
        return {'planned': len(spec['models'])*288,
                'complete': sum(r['status'] == 'complete' for r in records),
                'incomplete': sum(r['status'] != 'complete' for r in records),
                'scoring_status': 'not_started', 'claims': 'generation only; no scientific outcome estimates'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spec', type=Path, default=HERE/'NAN-RUN-PLAN.json')
    parser.add_argument('--execute', action='store_true', help='Requires all evidence gates; default is offline')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    manifest_bytes = (HERE/'manifest.json').read_bytes()
    manifest, spec = json.loads(manifest_bytes), json.loads(args.spec.read_text())
    errors = preflight(spec, manifest, hashlib.sha256(manifest_bytes).hexdigest())
    print(json.dumps({'status': 'blocked' if errors else 'ready', 'errors': errors,
                      'planned_conversations': len(spec.get('models', []))*288,
                      'planned_generation_calls': len(spec.get('models', []))*864}, indent=2))
    if args.execute:
        if errors or args.output is None:
            raise SystemExit('Live collection refused: resolve preflight gates and specify output directory')
        print(json.dumps(collect(spec, manifest, args.output), indent=2))


if __name__ == '__main__':
    main()
