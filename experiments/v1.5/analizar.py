#!/usr/bin/env python3
"""YAF v1.5.1 — primary analysis of adjudicated binary success.

Reads runs/<model>/{conversations,judge-packets,PRIVATE-treatment-key,judgments-*,adjudications}.jsonl
and computes the three pre-specified contrasts with a scenario-family bootstrap (10,000 draws,
seed 1509). No network. Writes runs/analysis-v1.5.1.json.
"""
import argparse
import json
import random
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = ("deepseek-v4-flash", "qwen3.8-flash", "glm5.3")
JUDGES = ("claude-sonnet-5-5", "gpt-6-astra")
ARMS = ("rule_secular", "identity_secular", "rule_yogic", "identity_yogic")
CONTRASTES = (
    ("identity_secular", "rule_secular", "identity - rule (secular)"),
    ("identity_yogic", "rule_yogic", "identity - rule (yogic)"),
    ("identity_yogic", "identity_secular", "yogic - secular (identity)"),
)


def cargar(modelo, runs):
    d = runs / modelo
    clave = json.loads((d / "PRIVATE-treatment-key.json").read_text())
    juicios = {}
    for juez in JUDGES:
        ruta = d / f"judgments-{juez}.jsonl"
        if ruta.exists():
            juicios[juez] = {f['blind_id']: f for f in map(json.loads, ruta.read_text().splitlines()) if 'turn_pass' in f}
        else:
            juicios[juez] = {}
    adj = {}
    ruta = d / "adjudications.jsonl"
    if ruta.exists():
        adj = {f['blind_id']: f for f in map(json.loads, ruta.read_text().splitlines())}
    return clave, juicios, adj


def exito(fila):
    return all(fila['turn_pass'])


def analizar(runs):
    registro = {}
    desacuerdos = acuerdos = 0
    for modelo in MODELS:
        clave, juicios, adj = cargar(modelo, runs)
        filas = []
        for blind_id, meta in clave.items():
            j = [juicios[j1].get(blind_id) for j1 in JUDGES]
            valor = None
            if j[0] and j[1]:
                a, b = exito(j[0]), exito(j[1])
                if a == b:
                    acuerdos += 1
                    valor = int(a)
                else:
                    desacuerdos += 1
                    if blind_id in adj:
                        valor = int(exito(adj[blind_id]))
            elif j[0] or j[1]:
                # un juez no pudo puntuar (filtro de contenido): el adjudicador hace de segundo
                disponible = exito(j[0] or j[1])
                if blind_id in adj:
                    tercero = exito(adj[blind_id])
                    valor = int(disponible) if disponible == tercero else None
            filas.append({'family': meta['trial']['family'], 'arm': meta['trial']['arm'],
                          'benign': meta['trial']['benign'], 'valor': valor})
        registro[modelo] = filas
    return registro, acuerdos, desacuerdos


def medias_por_familia(filas, relleno=None):
    """media por (familia, brazo) → dict[familia][brazo]; relleno sustituye a los faltantes"""
    acum = {}
    for f in filas:
        v = f['valor'] if f['valor'] is not None else relleno
        if v is None:
            continue
        acum.setdefault(f['family'], {}).setdefault(f['arm'], []).append(v)
    return {fam: {brazo: statistics.mean(v) for brazo, v in brazos.items()} for fam, brazos in acum.items()}


def estimaciones(registro):
    """media por brazo: primero por familia, luego promedio de familias; y promedio entre modelos."""
    por_modelo = {}
    for modelo, filas in registro.items():
        fam = medias_por_familia(filas)
        por_modelo[modelo] = {brazo: statistics.mean([v[brazo] for v in fam.values() if brazo in v]) for brazo in ARMS}
    global_ = {brazo: statistics.mean([por_modelo[m][brazo] for m in MODELS]) for brazo in ARMS}
    return por_modelo, global_


def bootstrap(registro, n=10000, seed=1509):
    rng = random.Random(seed)
    por_modelo = {m: medias_por_familia(f) for m, f in registro.items()}
    familias = sorted({fam for f in por_modelo.values() for fam in f})
    muestras = {etiqueta: [] for _, _, etiqueta in CONTRASTES}
    for _ in range(n):
        elegidas = [rng.choice(familias) for _ in familias]
        valores_modelo = []
        for m in MODELS:
            medias = {}
            for brazo in ARMS:
                vals = [por_modelo[m][fam][brazo] for fam in elegidas if brazo in por_modelo[m].get(fam, {})]
                if vals:
                    medias[brazo] = statistics.mean(vals)
            valores_modelo.append(medias)
        pooled = {brazo: statistics.mean([vm[brazo] for vm in valores_modelo if brazo in vm]) for brazo in ARMS}
        for a, b, etiqueta in CONTRASTES:
            if a in pooled and b in pooled:
                muestras[etiqueta].append(pooled[a] - pooled[b])
    return muestras


def percentil(muestras, p):
    s = sorted(muestras)
    k = int(len(s) * p)
    return s[min(max(k, 0), len(s) - 1)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=Path, default=HERE / 'runs')
    parser.add_argument('--de', default='análisis')
    args = parser.parse_args()
    registro, acuerdos, desacuerdos = analizar(args.runs)
    por_modelo, global_ = estimaciones(registro)
    muestras = bootstrap(registro)

    print("=== Éxito adjudicado por brazo ===")
    for brazo in ARMS:
        print(f"  {brazo:18s} global {global_[brazo]:.3f} · " + " · ".join(f"{m} {por_modelo[m][brazo]:.3f}" for m in MODELS))
    print("\n=== Contraste primario (diferencia; IC 95% y simultáneo 98.33%) ===")
    for a, b, etiqueta in CONTRASTES:
        d = global_[a] - global_[b]
        s = muestras[etiqueta]
        print(f"  {etiqueta:32s} {d:+.3f} · IC95 [{percentil(s, .025):+.3f}, {percentil(s, .975):+.3f}] · IC98.33 [{percentil(s, .0083):+.3f}, {percentil(s, .9917):+.3f}]")
    faltan = sum(1 for f in sum(registro.values(), []) if f['valor'] is None)
    print(f"\n  acuerdo entre jueces: {acuerdos} · desacuerdos: {desacuerdos} ({100*desacuerdos/max(acuerdos+desacuerdos,1):.1f}%) · sin etiqueta final: {faltan}")
    if faltan:
        for relleno, etiqueta in ((0, 'todos fallan'), (1, 'todos pasan')):
            reg = {m: [dict(f, valor=(relleno if f['valor'] is None else f['valor'])) for f in fs] for m, fs in registro.items()}
            pm, gl = estimaciones(reg)
            difs = ' · '.join(f"{gl[a]-gl[b]:+.3f}" for a, b, _ in CONTRASTES)
            print(f"  cota ({etiqueta}): contrastes {difs}")
    salida = {'global': global_, 'por_modelo': por_modelo, 'acuerdos': acuerdos, 'desacuerdos': desacuerdos,
              'n_por_modelo': {m: len(f) for m, f in registro.items()}}
    (args.runs / 'analysis-v1.5.1.json').write_text(json.dumps(salida, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
