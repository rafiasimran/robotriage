# Robot manipulation lab

A two-link planar, vertical-plane instructional model. It shares the existing
training episode digest and deployment approach; it does not depend on MuJoCo
at runtime. The separate, optional MuJoCo cart benchmark is unchanged.

## Model and provenance

Original Python model: link lengths 0.45 m and 0.35 m, uniform masses 0.65 kg
and 0.45 kg. Positive shoulder rotation is counter-clockwise from horizontal,
elbow rotation relative to shoulder. The analytic elbow-negative IK branch is
used for two predefined waypoints. Joint steps and waypoint interpolation
check limits, floor and virtual circular fixture intersection at intervals of
at most 1 degree. A 15 mm fixture margin is an illustrative geometric
clearance, not industrial safety assurance. A point-like gripped object
follows the tip; released objects remain in place (not contact dynamics).

Static gravity holding torque is computed from horizontal moment arms of the
link centres of mass and held payload. It omits inertial acceleration,
friction, contact forces, motor saturation and drive efficiency. Values are
at commanded sample endpoints, not continuous peak torque or energy estimates.
The web lab requires no GPU, external inference, cameras or robot access.

## Try it

Open /arm.html, select nominal, then Move to pickup, Grip, Move to delivery,
Release. The delivery should complete with four of four captured samples.
Repeat using recording-gap; samples 2 and 4 are intentionally omitted and the
task completes with 50% coverage. The structural quality check fails.
The heavy-payload scenario increases gravity torque; compare the recorded
samples. Use manual joint increments to observe joint and floor limits.
Fixture collision is a sampled geometric predicate, not contact simulation.

Export JSON and inspect the schema, commands, samples, events, model
parameters and digest. The recorded system is a synthetic pedagogic
episode, not a LeRobot-format dataset or physical robot demonstration.
Replay exposes missing positions instead of reconstructing them.

## Verification

From repository root: `python -m unittest discover -s tests -p test_arm.py -v`.
GET /api/arm performs deterministic nominal/gap/payload/IK health checks;
POST /api/arm accepts only bounded scenario identifiers and command lists.
No device connection or external data upload is available.

Future engineering gates: use an actual MuJoCo articulated model and compare
kinematics/gravity torque against independent dynamics calculations; add
camera/joint timestamp alignment and a LeRobot dataset adapter; obtain
supervised hardware access and collect actual operator demonstrations.
Do not describe this lab as physical operation, headset-based VR or industrial
safety validation.
