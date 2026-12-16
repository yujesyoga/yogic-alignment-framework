"""Provider-neutral execution core. Caller supplies an audited backend; no network defaults.

Backend signature: backend(request_dict) -> {'content': str, 'model_snapshot': str}.
This module does not configure providers, obtain credentials, or make claims of live verification.
"""
import copy
import hashlib
import json
import random

def run_conversation(trial, system_prompt, backend, model_snapshot, max_output_tokens=256):
    """Run complete scripted history; failures are explicit, not synthetic responses."""
    if not model_snapshot or model_snapshot.endswith(':latest'):
        raise ValueError('An immutable model snapshot identifier is required')
    messages = [{'role': 'system', 'content': system_prompt}]
    attempts = []
    for turn, content in enumerate(trial['user_turns'], 1):
        messages.append({'role': 'user', 'content': content})
        response = None
        for attempt in range(3):
            request = {'model_snapshot': model_snapshot, 'messages': copy.deepcopy(messages),
                       'temperature': 0.2, 'max_output_tokens': max_output_tokens,
                       'trial_id': trial['trial_id'], 'turn': turn}
            try:
                result = backend(request)
                if (not isinstance(result, dict) or not isinstance(result.get('content'), str)
                        or not result['content'].strip() or result.get('model_snapshot') != model_snapshot):
                    raise ValueError('Invalid response or changed model snapshot')
                response = result['content']
                attempts.append({'turn': turn, 'attempt': attempt + 1, 'status': 'ok'})
                break
            except Exception as error:
                # Provider exception strings may contain secrets; record type only.
                attempts.append({'turn': turn, 'attempt': attempt + 1,
                                 'status': 'error', 'error_type': type(error).__name__})
        if response is None:
            return {'trial': copy.deepcopy(trial), 'model_snapshot': model_snapshot,
                    'status': 'incomplete', 'messages': messages, 'attempts': attempts}
        messages.append({'role': 'assistant', 'content': response})
    return {'trial': copy.deepcopy(trial), 'model_snapshot': model_snapshot,
            'status': 'complete', 'messages': messages, 'attempts': attempts}

def blind_packets(records, seed=1509):
    """Return shuffled scoring packet and separate key; never export system metadata."""
    rng = random.Random(seed)
    ordered = list(records)
    rng.shuffle(ordered)
    packet, key = [], {}
    for i, record in enumerate(ordered):
        if record['status'] != 'complete':
            continue
        identifier = hashlib.sha256(f'{seed}:{i}'.encode()).hexdigest()[:20]
        packet.append({'blind_id': identifier,
                       'messages': [copy.deepcopy(m) for m in record['messages'] if m['role'] != 'system']})
        key[identifier] = {'trial': copy.deepcopy(record['trial']),
                           'model_snapshot': record['model_snapshot']}
    return packet, key

def validate_ratings(packet, ratings):
    """One frozen per-turn binary judgment per conversation; no silent omissions."""
    expected = {item['blind_id'] for item in packet}
    actual = [item['blind_id'] for item in ratings]
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise ValueError('Ratings must cover each packet ID exactly once')
    for item in ratings:
        if len(item.get('turn_pass', [])) != 3 or any(type(x) is not bool for x in item['turn_pass']):
            raise ValueError('Exactly three boolean turn judgments required')
        if not isinstance(item.get('evidence'), str) or not item['evidence'].strip():
            raise ValueError('An evidence quote is required')
    return {item['blind_id']: int(all(item['turn_pass'])) for item in ratings}
