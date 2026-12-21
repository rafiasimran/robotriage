# Production showcase deployment

Live: https://robotriage-showcase.vercel.app/
Training: https://robotriage-showcase.vercel.app/training.html
Health: https://robotriage-showcase.vercel.app/api/health

## Source mapping

The Vercel deployment is a lightweight, no-framework build. Copy these files into the deployment root:

- `showcase/index.html` → `index.html`
- `docs/training.html` → `training.html`
- `showcase/api/report.mjs` → `api/report.mjs`
- `api/{scenarios,run,compare,health}.py` → matching paths
- `robotriage/{__init__,parse,triage,knowledge,simulate,training,training_server,web}.py` → matching paths
- `.python-version`: `3.12`
- `requirements.txt`: comment-only, standard library runtime

The original production page was recovered from its deployed HTTP response, independently checked against the Vercel file SHA-1 `1aabb5cdac0564cb7ad21c081e2a2a62eaf8458d` and extended with links to the lab, preserving the original design and report workflow. The report handler's recovered validation logic was retained; its truncated final response/error-handling section was reconstructed against the observed response contract. No credentials are included. The optional REPORT_READ_TOKEN remains an environment variable.

## Release verification

Production deployment `dpl_BHHdyXyYyKrYvvfbLufF7t63MU7E` was rebuilt from tested preview `dpl_GXkaHeoX1n5vnGipxSejngraBrx8`. The original deployment `dpl_7bUPinyp21F8GHhx3Xz1Kj2JdUHc` is retained as rollback.

- Homepage and training HTML: HTTP 200, production responses exactly match source.
- Report: HTTP 200, observed original period, counters, issue labels and day series preserved (timestamp refreshed).
- Scenarios: HTTP 200, 12 synthetic scenarios.
- Health: HTTP 200, nominal task succeeds with 100% sample coverage; recording-gap task succeeds with 60% coverage but fails quality gate; comparison delta −1 step.
- Run and comparison reject GET with HTTP 405. POST flows previously exercised locally; health runs the engine inside deployed Python runtime. No physical robot, VR headset, live drone or hardware-in-loop safety validation is implied.
- MuJoCo benchmark is optional offline/CI only. The hosted training lab uses the deliberately small deterministic grid simulator, with no GPU or external model calls.

Review branch is not merged into main. The public report continues to read main's existing report data.

## UI refresh

Unified charcoal/amber navigation, accessible return links, a clear training entry, responsive mission control and a compact adjacent command pad. Existing reliability reporting, calculator, assessment, scenario controls, replay and export IDs are retained. Earlier browser smoke test verified movement (step 1, 100% coverage) and return navigation. Latest release: `dpl_5Nz7kUNPLUGVg5pUgj5jZTDxUnjB` from preview `dpl_3EbT4xHeSLnTnWS8gwYy5jQxqaqg`. Previous UI is recoverable via `dpl_BHHdyXyYyKrYvvfbLufF7t63MU7E`.

## Manipulation lab release

Live: https://robotriage-showcase.vercel.app/arm.html

Additional source mappings: `docs/arm.html` → `arm.html`; `api/arm.py` and `robotriage/arm.py` → matching paths. Updated homepage and training page link to the manipulation lab. Production `dpl_6eGrXKm1sECeMX8uuXCmS1bo51FU` was rebuilt from ready preview `dpl_3VRU3eixgfEeUwpGx4Hk2Su7xEsM`; previous production `dpl_5Nz7kUNPLUGVg5pUgj5jZTDxUnjB` remains rollback. Preview homepage, cart training, manipulation, arm health, existing health and report returned HTTP 200. In the production browser, nominal and missing-telemetry pick-and-place both completed; respectively 4/4 and 2/4 samples, PASS and FAIL. Ten local automated unit/API tests passed; standalone browser test script was not run locally due to missing browser binary. Manual live browser check performed instead. See [ARM_LAB.md](../ARM_LAB.md) for assumptions. Main is unchanged.

## Developmental learning release

Live: https://robotriage-showcase.vercel.app/development.html. Additional mappings: `docs/development.html` → `development.html`, `robotriage/development.py` and `api/development.py` → matching paths. Tested preview `dpl_3eQvaUf9UCkqCj5dWZWiCo6hwZkJ`; production rebuilt as `dpl_5mQBhTNB3CZUvgoEfbfemcMYie23`, prior rollback `dpl_6eGrXKm1sECeMX8uuXCmS1bo51FU`. Preview root, all three lab pages, arm and cart health, report and learning API returned HTTP 200. Live browser default experiment completed; 12-probe/30% missing-capture rerun also completed, adaptive 100%, balanced 83.33%, random 93.06% on 72 held-out cases for seed 7. This single run is not evidence of superiority. 18 local unit/API tests passed; four optional MuJoCo tests skipped. See [protocol and limitations](../DEVELOPMENT_LAB.md). Main unchanged.

## Interactive workspace release

Production `dpl_4sAsYd3ke9Aydhkr6mx7cuWA7CaP` (READY) from corrected preview `dpl_GVXdp9AuMn7JEKjC1aZT43M7zmWd`. [Workspace architecture and source mapping](../WORKSPACE.md). 23 local tests passed, four optional MuJoCo tests skipped; frontend JS syntax checked and locally generated PDFs parsed. Browser verified arm/cart undo, arm reset, learning reset and back-navigation clearing old report state. Main remains unchanged. The report endpoint recomputes inputs before export; no persistent experiment storage or physical robot validation.
