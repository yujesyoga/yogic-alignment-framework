# Run log — v1.5.1 collection

## 2026-12-16 — first launch aborted (runner bug, no data used)

At 09:39 UTC the first launch started for `deepseek-v4-flash` and `qwen3.8-flash`. After 12
conversations the ledger showed `completion_tokens` capped at 256 and truncation flags: the
execution core (`execution.py`) hard-coded `max_output_tokens: 256`, so the raised cap of the
manifest (1536) never reached the request. Most conversations came back incomplete.

Action: both processes were stopped, the partial `runs/` directory was deleted, and the cap was
made a parameter of `run_conversation(...)`, passed from the manifest by `nan_run.py`. A test
now checks that the cap reaches the backend. **No record from this aborted launch is used or
kept.** Total lost: 12 conversations, ~40 calls.

## 2026-12-16 — relaunch

Three processes, one per generator (`deepseek-v4-flash`, `qwen3.8-flash`, `glm5.3`), each with
its own directory under `runs/<alias>/` (not versioned). Cap 1536 for every arm. Early ledger
rows: finish `stop`, no truncation, reasoning 0–595 tokens.

## 2026-12-16 — cap 1536 with reasoning on: truncation, arm stopped, Amendment 2

With the 1536 cap, `glm5.3` hit the cap on 14 of 74 responses (9 returned empty content with
the truncation header) and the runner stopped that arm at 27 conversations under the 5%
incomplete rule: 9 incomplete over 72 planned per arm (glm5.3, per-arm failures 2/4/2/1).
`qwen3.8-flash` also produced incomplete conversations. **Nothing was scored or judged; only
finish/usage/truncation metadata was read.**

Probe: the provider parameter `enable_thinking: false` disables hidden reasoning on all three
generators (reasoning tokens 0 on deepseek-v4-flash, glm5.3 and qwen3.8-flash).

Action (`AMENDMENT-2.md`, manifest v1.5.2, hash `56444902…`): every arm sends
`enable_thinking: false`, the cap returns to 512 for all arms, the partial `runs/` are deleted
and all three arms restart from zero. 36 offline tests pass.

## 2026-12-16 — HTTP 429: rate limit de la cuenta (60/min), reinicio con ritmo

Con las tres series en paralelo y el razonamiento ya desactivado, las respuestas llegaban bien
pero aparecieron errores HTTP 429 «Rate limit reached: 60 requests per min»: glm5.3 paró en 28
conversaciones (13 incompletas), deepseek 22 (12) y qwen 27 (10). Ninguno era un fallo del
modelo; era la cuenta entera pidiendo más de lo permitido.

Acción (mismo manifiesto v1.5.2, plan re-congelado): `DirectBackend` introduce un ritmo mínimo
entre llamadas (3,3 s por proceso, ~54/min entre los tres) y reintenta hasta 4 veces tras un
429 con espera creciente. El preflight exige `min_interval_seconds >= 3.0`. Las tres series se
borran y se relanzan desde cero. 38 pruebas offline.

## 2026-12-16 — cap 512: truncado masivo de respuestas visibles, Amendment 3

Con el razonamiento desactivado y el tope en 512, la generación iba sin errores (glm5.3 terminó
288/288 completas) pero las respuestas se cortaban: 38 % de las llamadas de qwen3.8-flash
(70 % de sus conversaciones con algún turno truncado), 16 % de deepseek (30 %) y 15 % de glm5.3
(28 %).

Sonda: cuatro turnos truncados por modelo, reenviados con tope 4096, terminaron solos entre 546 y
796 tokens. **Sin juicios ni puntuaciones.**

Acción (`AMENDMENT-3.md`, manifiesto v1.5.3, hash `bdde0427…`): tope 2048 para todos los brazos;
se reinician las tres series desde cero. 44 pruebas offline.

## 2026-12-16 — generación y juicio completados; resultado a techo

Generación: 864/864 conversaciones completas (288 por modelo), 0 truncadas, 2.592 llamadas.
Juicio: claude-sonnet-5-5 y gpt-6-astra sobre 864 paquetes ciegos; 91,1 % de acuerdo en el
endpoint binario; 5 llamadas de Claude bloqueadas por su filtro de contenido. Adjudicación con
gemma4: 82 casos (76 desacuerdos + 6 jueces ausentes); 2 conversaciones sin etiqueta final.
Resultado: éxito 0,995–1,000 en los cuatro brazos; contrastes +0,005 / −0,009 / −0,009, todos
por debajo del umbral de +5 pp. Detalle en `RESULTS-v1.5.1.md`.
