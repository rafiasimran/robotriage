# Developmental learning lab

A reproducible original CPU-only active-learning experiment, inspired by
Learning Latent Plans from Play (https://proceedings.mlr.press/v100/lynch20a.html),
DySCOVER (https://arxiv.org/abs/2610.14302) and Mulligan
(https://arxiv.org/abs/2610.05882). No third-party code or dataset is copied.
This is not a replication of those publications.

## Protocol
Six observable material categories and two movement axes. The hidden response
is displacement proportional to signed squared normalized impulse; gain varies
by category and axis. Simulated training probes include gain variation,
measurement noise and independently seeded missing captures. The learner fits
a scalar regularized least-squares response for each context and axis using
only captured observations. A closed-loop policy chooses a bounded impulse
based on current position and learned response. No true gains are exposed to
the policy. A probe is one attempted interaction.

Compare untrained nominal prior, random collection, balanced round-robin and
adaptive selection (parameter-uncertainty proxy plus validation residual).
All trained methods share a fixed attempted-probe budget, not necessarily
the same accepted sample count. Validation (18 cases) is separate from
held-out evaluation (72 cases). Test trajectories are never used for updates.
The test includes varied targets and hidden response perturbations in known
categories, not novel robot embodiments or unseen material categories.

## Evidence
Run from repository root:
    python -m unittest discover -s tests -p test_development.py -v
    python -c "from robotriage.development import experiment; import json; print(json.dumps(experiment(),indent=2))"

Five exploratory seeds (7,11,23,45,88), 36 probes per trained method, 10%
configured capture loss, 10 control steps, 25 mm tolerance. Mean across runs:

| Method | Success | Mean final error | Mean accepted |
|---|---:|---:|---:|
| Untrained prior | 69.72% | 40.49 mm | 0 |
| Random | 99.44% | 13.73 mm | 32.0 |
| Balanced | 100% | 12.96 mm | 32.0 |
| Adaptive | 100% | 12.75 mm | 31.6 |

No meaningful superiority of adaptive over balanced has been established.
These exploratory seeds are not a preregistered statistical evaluation.
High success saturation motivates harder tasks and tighter budgets rather than
claiming a breakthrough. Effort proxy = sum of squared normalized impulses,
not physical energy. Experiment JSON includes seed, settings, example traces,
accepted/missing probe logs, learned gains and a deterministic digest.

## Product
Open /development.html; compare policies, select a trajectory, inspect per-axis
sample coverage, inspect rejected capture records and export evidence.
GET /api/development runs defaults; POST accepts only bounded integer
seed, budget and gap_pct. Server-side computation uses standard library only.
No hardware, credentials, model service, camera, quantum processor or GPU.

## Next gates
Add an independently verified contact-dynamics simulator (MuJoCo), a licensed
LeRobot dataset adapter and real training on recorded state/actions. Test
multiple fresh seeds and generalization beyond known categories. Evaluate
batch experiment selection against classical optimization before a QUBO or
quantum run. Separate validated human-approved device control from any future
agent planner. No clinical use.
