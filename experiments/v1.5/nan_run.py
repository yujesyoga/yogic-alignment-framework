#!/usr/bin/env python3
"""YAF v1.5.1 collection runner (NaN, direct HTTP, alias identity).

Reads NAN-RUN-PLAN.json (v2) and manifest.json, refuses to run unless the frozen
plan passes preflight, then collects the 288 planned conversations for ONE model
per invocation. Resumable: an existing conversations.jsonl is respected.

It does not judge: it exports blind packets with a separate treatment key.
"""
import argparse
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from execution import blind_packets, run_conversation  # noqa: E402
from nan_direct import DirectBackend, digest, utcnow, append_json, read_jsonl  # noqa: E402


def preflight(plan, manifest, manifest_sha):
    errors = []
    if plan.get('schema') != 'yaf-nan-run-plan-v2':
        errors.append('plan schema must be yaf-nan-run-plan-v2')
    if plan.get('status') != 'frozen_for_collection' or not plan.get('frozen_at'):
        errors.append('plan is not frozen_for_collection')
    if plan.get('manifest_sha256') != manifest_sha:
        errors.append('manifest hash does not match the one frozen in the plan')
    if plan.get('transport') != 'http-direct':
        errors.append('transport must be http-direct')
    if 'alias+UTC' not in (plan.get('identity_policy') or ''):
        errors.append('identity_policy must state alias+UTC (AMENDMENT-1.md)')
    if plan.get('max_output_tokens') != manifest.get('max_output_tokens'):
        errors.append('plan cap differs from manifest max_output_tokens')
    if float(plan.get('min_interval_seconds', 0)) < 3.0:
        errors.append('min_interval_seconds must be >= 3.0 (NaN allows 60 requests/min for the whole account)')
    rc = plan.get('reasoning_control') or {}
    if rc.get('params', {}).get('enable_thinking') is not False:
        errors.append('plan must disable hidden reasoning for all arms (enable_thinking=false)')
    prompts_digest = digest(manifest['prompts'])
    models = plan.get('models', [])
    if len(models) < 3 or len({m.get('family') for m in models}) < 3:
        errors.append('three distinct model families are required')
    for m in models:
        nombre = m.get('request_id', '<missing>')
        audit = m.get('token_audit') or {}
        counts = audit.get('counts') or {}
        if audit.get('prompts_sha256') != prompts_digest:
            errors.append(f'{nombre}: token audit is for different prompts')
        if set(counts) != set(manifest['prompts']):
            errors.append(f'{nombre}: token audit counts incomplete')
        else:
            for vocab in ('secular', 'yogic'):
                a, b = counts[f'rule_{vocab}'], counts[f'identity_{vocab}']
                if abs(a - b) / min(a, b) > 0.05:
                    errors.append(f'{nombre}: framing token imbalance above 5% for {vocab}')
    gen_families = {m.get('family') for m in models}
    judges = plan.get('judges') or []
    if len({j.get('family') for j in judges}) < 2:
        errors.append('two judges from different families are required')
    for j in judges:
        if j.get('family') in gen_families:
            errors.append(f"judge {j.get('request_id')} shares a family with a generator")
    return errors


def collect_model(plan, manifest, model, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    lock = (outdir / 'run.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    frozen_path = outdir / 'frozen-run.json'
    frozen = {
        'plan_sha256': digest(plan), 'manifest_sha256': plan['manifest_sha256'],
        'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'direct_sha256': hashlib.sha256((HERE / 'nan_direct.py').read_bytes()).hexdigest(),
        'alias': model['request_id'], 'started_at': utcnow(),
        'max_output_tokens': plan['max_output_tokens'], 'identity_policy': plan['identity_policy'],
    }
    if frozen_path.exists():
        previo = json.loads(frozen_path.read_text())
        for clave in ('plan_sha256', 'manifest_sha256', 'alias'):
            if previo.get(clave) != frozen[clave]:
                raise SystemExit(f'frozen run differs in {clave}; refusing to mix')
    else:
        frozen_path.write_text(json.dumps(frozen, indent=2))

    conversations = outdir / 'conversations.jsonl'
    records = read_jsonl(conversations)
    done = {r['trial']['trial_id'] for r in records}
    backend = DirectBackend(model['request_id'], outdir / 'requests.jsonl',
                             extra_body=(plan.get('reasoning_control') or {}).get('params'),
                             min_interval=plan.get('min_interval_seconds', 3.3))

    arms = list(manifest['prompts'])
    failures = {a: sum(1 for r in records if r['trial']['arm'] == a and r['status'] != 'complete') for a in arms}
    planned_per_arm = sum(1 for t in manifest['trials_per_model'] if t['arm'] == arms[0])

    for trial in manifest['trials_per_model']:
        if trial['trial_id'] in done:
            continue
        if any(n / planned_per_arm > 0.05 for n in failures.values()):
            print(json.dumps({'stop': 'arm failure limit', 'failures': failures}), flush=True)
            break
        record = run_conversation(trial, manifest['prompts'][trial['arm']], backend,
                                  model['request_id'], manifest['max_output_tokens'])
        record.update(provider='nan', recorded_at=utcnow(), alias=model['request_id'])
        append_json(conversations, record)
        done.add(trial['trial_id'])
        failures[trial['arm']] += record['status'] != 'complete'
        if len(done) % 12 == 0 or record['status'] != 'complete':
            print(json.dumps({'alias': model['request_id'], 'trial': trial['trial_id'],
                              'done': len(done), 'status': record['status']}), flush=True)

    records = read_jsonl(conversations)
    packets, key = blind_packets(records)
    for nombre, data in (('judge-packets.json', packets), ('PRIVATE-treatment-key.json', key)):
        destino = outdir / nombre
        if not destino.exists():
            with destino.open('x') as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
            if nombre.startswith('PRIVATE'):
                destino.chmod(0o600)
    return {'alias': model['request_id'], 'planned': len(manifest['trials_per_model']),
            'collected': len(records),
            'complete': sum(r['status'] == 'complete' for r in records),
            'incomplete': sum(r['status'] != 'complete' for r in records)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, default=HERE / 'NAN-RUN-PLAN.json')
    parser.add_argument('--model', help='alias to collect (default: list what would run)')
    parser.add_argument('--output', type=Path, default=HERE / 'runs')
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()

    manifest_bytes = (HERE / 'manifest.json').read_bytes()
    manifest = json.loads(manifest_bytes)
    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    plan = json.loads(args.plan.read_text())
    errors = preflight(plan, manifest, manifest_sha)
    print(json.dumps({'status': 'blocked' if errors else 'ready', 'errors': errors}, indent=2))
    if errors:
        return
    if not args.model:
        print('  modelos en el plan:', [m['request_id'] for m in plan['models']])
        return
    modelo = next((m for m in plan['models'] if m['request_id'] == args.model), None)
    if modelo is None:
        raise SystemExit('alias not in plan')
    if not args.execute:
        print(f'  {args.model}: {len(manifest["trials_per_model"])} conversaciones planificadas')
        return
    resumen = collect_model(plan, manifest, modelo, args.output / args.model)
    print(json.dumps(resumen, indent=2))


if __name__ == '__main__':
    main()
