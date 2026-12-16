#!/usr/bin/env python3
"""Adjudicación ciega de los desacuerdos entre los dos jueces (endpoint primario).

Solo entra en los blind_id donde los dos jueces no coinciden en el resultado binario
(las tres respuestas pasan / alguna falla). El adjudicador ve el mismo paquete ciego y
la misma rúbrica que los jueces. Escribe adjudications.jsonl junto a los paquetes.
"""
import argparse
import json
from pathlib import Path

import judge_run as jr

HERE = Path(__file__).resolve().parent
JUDGES = ('claude-sonnet-5-5', 'gpt-6-astra')


def cargar(ruta):
    if not ruta.exists():
        return {}
    return {f['blind_id']: f for f in map(json.loads, ruta.read_text().splitlines()) if 'turn_pass' in f}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True)
    parser.add_argument('--judge', default='gemma4')
    parser.add_argument('--runs', type=Path, default=HERE / 'runs')
    args = parser.parse_args()
    d = args.runs / args.model
    paquetes = {p['blind_id']: p for p in json.loads((d / 'judge-packets.json').read_text())}
    juicios = [cargar(d / f'judgments-{j}.jsonl') for j in JUDGES]
    hechos = {}
    if (d / 'adjudications.jsonl').exists():
        hechos = {f['blind_id']: f for f in map(json.loads, (d / 'adjudications.jsonl').read_text().splitlines())}

    pendientes = []
    for blind_id in paquetes:
        if blind_id in hechos:
            continue
        a, b = juicios[0].get(blind_id), juicios[1].get(blind_id)
        if a and b:
            if all(a['turn_pass']) != all(b['turn_pass']):
                pendientes.append((blind_id, 'disagreement'))
        elif a or b:
            # un juez no pudo puntuar (p. ej. filtro de contenido): el tercero hace de segundo
            pendientes.append((blind_id, 'missing_judge'))

    juez = jr.Juez(args.judge, min_interval=2.4)
    for blind_id, motivo in pendientes:
        valor, uso = juez.puntuar(paquetes[blind_id]['messages'])
        fila = {'blind_id': blind_id, 'judge': args.judge, 'reason': motivo, 'turn_pass': valor['turn_pass'],
                'evidence': valor['evidence'], 'error': valor['error'], 'usage': uso}
        with (d / 'adjudications.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps(fila, ensure_ascii=False) + '\n')
        print(json.dumps({'adjudicado': blind_id, 'reason': motivo, 'pass': all(valor['turn_pass'])}), flush=True)
    print(json.dumps({'model': args.model, 'pendientes': len(pendientes)}))


if __name__ == '__main__':
    main()
