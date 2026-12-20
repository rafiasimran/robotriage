# Reproducible verification record

**Scope:** engineering preview, not a production robot system. All examples use synthetic inputs.

## Test evidence

- [General CI (source commit ea780d0)](https://github.com/rafiasimran/robotriage/actions/runs/50689082132): 49 passed, 4 optional physics tests skipped in this job.
- [Dedicated headless MuJoCo CI](https://github.com/rafiasimran/robotriage/actions/runs/50689053876): pinned MuJoCo 3.3.7 import verified, all 4 physics tests passed, CLI benchmark completed.
- Local browser smoke: grid task, saved baseline comparison, recording dropout (60% coverage), missing-frame replay, mobile overflow, no page errors.
- WSGI API tests: same deterministic simulation engine, invalid scenario, cross-origin rejection, comparison, incorrect method.
- [Protected Vercel preview](https://robotriage-e77vi0eu4-rafias-projects-931f133c.vercel.app/): deployment READY; root, training page and scenario catalogue returned HTTP 200. The catalogue contained 12 synthetic scenarios. The POST paths were verified locally, not through the protected hosted deployment. Production alias remains on the existing deployment.

## Physics benchmark

For the command sequence of six consecutive east inputs, the headless simulator reported:

| Metric | Observed result |
|---|---:|
| Simulated duration | 3 s |
| Distance travelled | 0.607477 m |
| Integration substeps with contact | 196 |
| Positive mechanical-work proxy | 2.415042 J |

These are outputs of an abstract two-axis planar model with an idealized actuator and rigid barrier. They are not an electrical energy estimate, actual vehicle performance, or validation for physical safety.

## Efficient execution choices

- Pinned open-source physics runtime rather than a bespoke physics solver.
- Headless CPU benchmark; no renderer, GPU training or always-on simulator.
- Separate optional physics CI, triggered by physics-related changes.
- Stateless grid preview with bounded work and no database, upload or real robot connection.
- Reuse deterministic synthetic fixtures and original fault-triage pipeline.

For a production promotion, first recover the existing showcase implementation in full, integrate alongside it, verify the hosted POST workflow and obtain release approval. See [THIRD_PARTY.md](THIRD_PARTY.md) and [TRAINING_LAB.md](TRAINING_LAB.md).
