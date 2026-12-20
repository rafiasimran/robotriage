# Incident-to-training lab | engineering preview

This additive preview extends the existing fault-triage code at GitHub commit
`77534f3c90f3866a25b52e02e822632c41cff4e4`. The original CLI and dashboard are
unchanged. It is not a replacement for a robot controller or the live showcase.

## Start

From a source checkout with Python 3.10+:

```sh
python -m robotriage.training_server
# Open http://127.0.0.1:8765
python -m robotriage.training_server --log path/to/local.log
```

The server binds to loopback, reads no remote data, accepts only bounded JSON
on its two POST endpoints, and rejects unexpected Origin and Host headers. Do
not expose this development HTTP server to the internet. Submitted commands
are recomputed deterministically for each request. Nothing is sent to a robot.

The default catalogue uses the existing simulator (seed 7) to create generic
fault scenarios. Only power/communication events have an abstract link-loss
mapping. The observed device, timestamps, source SHA-256 and inference flags
are retained. Mapping is not exact physics replay or a causal finding.

## Reproducible examples

```sh
python -m robotriage.training run nominal east east east east east
python -m robotriage.training run recording-gap east east east east east
python -m robotriage.training scenarios logs/cell_week.log
python -m robotriage.training qa saved_episode.json
python -m robotriage.training compare baseline.json candidate.json
```

The nominal five-tick scenario reaches its goal with five valid samples.
Recording-gap also reaches the goal, but deliberately loses samples 3 and 4:
3/5 expected records (60%) and a failed structural quality gate. This is
ground-truth-controlled simulation, not a real-world performance estimate.

Comparisons require identical canonical scenario manifests, completed
episodes and exact deterministic replay; edited evidence is rejected.
The SHA-256 ID is a reproducibility identifier, not an authenticated signature.
The current simulator uses discrete 2D movement, not continuous dynamics,
VR, real sensor timing, robot drivers or collision-safety certification.

## Inspection evidence adapter

Install optional image processing dependencies: `pip install -e ".[inspection]"`.
Run `python -m robotriage.inspection path/to/manifest.json`.

The manifest declares an asset checklist and timestamped local image
evidence with SHA-256 hashes, e.g.:

```json
{
  "schema": "robotriage.inspection.v1",
  "required_assets": ["roof-A", "panel-B"],
  "captures": [
    {
      "asset": "roof-A",
      "file": "roof-A.jpg",
      "captured_at": "2026-12-20T09:30:00Z",
      "sha256": "<64 lowercase hex characters calculated from the actual image>"
    }
  ]
}
```

The adapter validates evidence integrity, relative paths, duplicate images,
resolution, grayscale pixel clipping and a Laplacian sharpness proxy.
Thresholds are configurable demonstration defaults, not calibrated defect
criteria. The output measures declared checklist acceptance, not aerial
geographic coverage or proof that an image depicts the named asset. Use it
on authorized civilian inspection data only. No flight control is provided.
The adapter is currently CLI-only.

## Tests

```sh
python -m unittest discover -s tests -p "test_training.py" -v
python -m unittest discover -s tests -p "test_inspection.py" -v
pytest -q
```

Optional browser smoke: install Playwright for Node.js and Chromium, then
run `node tests/browser-smoke.cjs` from the root. Set PYTHON,
PLAYWRIGHT_PATH and CHROME_PATH for custom installed runtimes.

## Next engineering gates

1. Integrate a physics simulator (e.g. Gazebo or MuJoCo) behind the episode
   schema and validate units, time synchronization and recorded replay.
2. Build an adapter for authorized ROS recordings and a supported drone
   log format; compare outputs against independently reviewed fixtures.
3. Add optional XR input only after simulator command and device testing.
4. Pilot the quality thresholds with labelled real datasets; assess false
   rejection, false acceptance and reviewer agreement.
5. Run a controlled operator training experiment before claiming improvement.

No live hardware, certified training, production security, model training
improvement or research novelty is asserted by this preview.

## Physics benchmark and hosted preview

The optional headless MuJoCo adapter uses the open-source MuJoCo 3.3.7 physics engine, with an original two-axis cart model and rigid barrier. It records position and velocity in SI units, contact substeps, travelled distance and a positive mechanical-work proxy. The model deliberately omits drive, battery, gravity and physical robot dynamics validation. It does not estimate electrical energy consumption or flight endurance.

```sh
pip install -r requirements-physics.txt
python -m robotriage.physics east east east east east east
python -m unittest discover -s tests -p test_physics.py -v
```

The hosted grid-training preview uses the same pure-Python episode engine through file-based Vercel WSGI functions in api/. It is synthetic-only, stateless and exposes no robot controls or uploaded logs. Only the pure-Python grid engine runs in the public preview; the headless physics benchmark runs locally or in CI. The Vercel preview packages docs/index.html as index.html, docs/data.json as data.json, and docs/training.html as training.html, together with api/ and the required robotriage modules. Do not replace the current production showcase until its existing deployment source has been recovered in full.

See [THIRD_PARTY.md](THIRD_PARTY.md) for open-source dependencies and research provenance.
