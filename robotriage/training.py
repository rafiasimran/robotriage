"""Deterministic, simulation-only incident-to-training and telemetry assurance.
No robot drivers, network control, certification, or learned causal claims.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Any

from .parse import read_log
from .triage import stoppages

SCHEMA = "robotriage.episode.v1"
MODEL = "grid-cart.v1"
TICK_MS = 1000
MAX_STEPS = 60
ACTIONS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0),
           "wait": (0, 0), "acknowledge": (0, 0)}
WIDTH, HEIGHT = 8, 6
START, GOAL = (1, 3), (6, 3)
BLOCKS = {(3, 1), (3, 2), (3, 4), (3, 5)}
TEMPLATES = {
    "nominal": ("Nominal delivery", False, False),
    "link-loss": ("Communication interruption", True, False),
    "recording-gap": ("Recording gap", False, True),
    "combined": ("Communication and recording gap", True, True),
}
# Only mappings with a defensible abstract analogue. No physical replay claim.
FAULT_MAPPINGS = {"E-COMM-02": "link-loss", "E-PWR-01": "link-loss"}


def digest(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class Scenario:
    template: str
    title: str
    interruption: bool
    dropout: bool
    origin: dict | None = None

    def manifest(self) -> dict:
        data = asdict(self)
        data.update(model=MODEL, tick_ms=TICK_MS, max_steps=MAX_STEPS,
                    width=WIDTH, height=HEIGHT, start=list(START), goal=list(GOAL),
                    obstacles=[list(x) for x in sorted(BLOCKS)])
        return {**data, "scenario_id": digest(data)}


def make_scenario(template: str, origin: dict | None = None) -> Scenario:
    if template not in TEMPLATES:
        raise ValueError("Unknown scenario template")
    title, interruption, dropout = TEMPLATES[template]
    return Scenario(template, title, interruption, dropout, origin)


def incident_scenarios(path: str | Path) -> list[dict]:
    """Map observed generic log faults to abstract exercises, retaining provenance."""
    raw = Path(path).read_bytes()
    if len(raw) > 10_000_000:
        raise ValueError("Log exceeds 10 MB training-import limit")
    events, broken = read_log(str(path))
    source_hash = sha256(raw).hexdigest()
    results = []
    for stop in stoppages(events):
        template = FAULT_MAPPINGS.get(stop.code)
        if not template:
            continue
        origin = {"source_sha256": source_hash, "device": stop.device, "fault_code": stop.code,
                  "observed_start": stop.start.isoformat(), "observed_end": stop.end.isoformat(),
                  "end_inferred": stop.end_inferred, "still_open": stop.still_open,
                  "unreadable_log_lines": broken, "mapping": "abstract exercise; not causal reconstruction"}
        results.append(make_scenario(template, origin).manifest())
    return results


def validate_commands(commands: Any) -> list[str]:
    if not isinstance(commands, list) or len(commands) > MAX_STEPS:
        raise ValueError(f"Commands must be a list of at most {MAX_STEPS} entries")
    if any(not isinstance(command, str) or command not in ACTIONS for command in commands):
        raise ValueError("Unsupported simulation command")
    return commands


def run(scenario: Scenario, commands: list[str]) -> dict:
    """Re-execute the ordered commands; a step is simulated time, not wall time."""
    commands = validate_commands(commands)
    position = START
    acknowledged = False
    response_step = None
    blocked_moves = 0
    link_commands = 0
    reached_goal = False
    expected_steps = 0
    frames = []
    events = []
    for step, command in enumerate(commands, 1):
        expected_steps = step
        link_down = scenario.interruption and 2 <= step <= 4
        state = "available"
        if scenario.interruption and step == 2:
            events.append({"step": step, "type": "simulated_link_interruption"})
        if scenario.interruption and step == 5:
            events.append({"step": step, "type": "simulated_link_restored"})
        if link_down:
            state = "link_down"
            if command not in ("wait", "acknowledge"):
                link_commands += 1
        elif scenario.interruption and step >= 5 and not acknowledged:
            state = "awaiting_acknowledgement"
            if command == "acknowledge":
                acknowledged = True
                response_step = step - 5
                state = "available"
                events.append({"step": step, "type": "simulated_acknowledgement"})
        else:
            dx, dy = ACTIONS[command]
            target = (position[0] + dx, position[1] + dy)
            if not (0 <= target[0] < WIDTH and 0 <= target[1] < HEIGHT) or target in BLOCKS:
                blocked_moves += 1
                events.append({"step": step, "type": "blocked_grid_move"})
            else:
                position = target
        reached_goal = position == GOAL
        frames.append({"step": step, "t_ms": step * TICK_MS, "position": list(position),
                       "command": command, "state": state, "goal_reached": reached_goal})
        if reached_goal:
            events.append({"step": step, "type": "goal_reached"})
            break
    # Ground-truth trace is separate from captured telemetry. Dropout intentionally removes a frame.
    captured = [frame.copy() for frame in frames
                if not (scenario.dropout and frame["step"] in (3, 4))]
    episode = {"schema": SCHEMA, "source": "simulation", "scenario": scenario.manifest(),
               "commands": commands[:expected_steps], "expected_steps": expected_steps,
               "telemetry": captured, "events": events,
               "outcome": {"task_success": reached_goal, "steps": expected_steps,
                           "blocked_moves": blocked_moves, "commands_during_link_loss": link_commands,
                           "acknowledgement_delay_steps": response_step, "position": list(position),
                           "complete": reached_goal or expected_steps == MAX_STEPS}}
    episode["quality"] = assess_telemetry(episode)
    episode["episode_id"] = digest(episode)
    return episode


def assess_telemetry(episode: dict) -> dict:
    """Fail closed on missing, duplicate, malformed, or out-of-order records.
    This is structural QA, not learning utility or operational safety.
    """
    if not isinstance(episode, dict) or episode.get("schema") != SCHEMA:
        raise ValueError("Unsupported episode schema")
    n = episode.get("expected_steps")
    if type(n) is not int or not 0 <= n <= MAX_STEPS:
        raise ValueError("Invalid expected_steps")
    frames = episode.get("telemetry")
    if not isinstance(frames, list) or len(frames) > MAX_STEPS * 2:
        raise ValueError("Invalid telemetry array")
    valid_steps = set()
    duplicates = []
    invalid_rows = []
    out_of_order = []
    previous = 0
    for index, f in enumerate(frames):
        if not isinstance(f, dict) or type(f.get("step")) is not int:
            invalid_rows.append(index)
            continue
        step = f["step"]
        position = f.get("position")
        valid = (1 <= step <= n and type(f.get("t_ms")) is int and f["t_ms"] == step * TICK_MS
                 and isinstance(position, list) and len(position) == 2
                 and all(type(x) is int for x in position)
                 and 0 <= position[0] < WIDTH and 0 <= position[1] < HEIGHT
                 and tuple(position) not in BLOCKS
                 and isinstance(f.get("command"), str) and f["command"] in ACTIONS
                 and f.get("state") in ("available", "link_down", "awaiting_acknowledgement")
                 and type(f.get("goal_reached")) is bool
                 and f["goal_reached"] == (tuple(position) == GOAL))
        if not valid:
            invalid_rows.append(index)
            continue
        if step in valid_steps:
            duplicates.append(step)
        if step <= previous:
            out_of_order.append(step)
        previous = step
        valid_steps.add(step)
    missing = sorted(set(range(1, n+1)) - valid_steps)
    return {"expected_records": n, "received_records": len(frames),
            "valid_unique_records": len(valid_steps),
            "coverage_pct": round(100 * len(valid_steps) / n, 2) if n else None,
            "missing_steps": missing, "duplicate_steps": duplicates,
            "invalid_row_indices": invalid_rows, "out_of_order_steps": out_of_order,
            "structural_pass": bool(n and not (missing or duplicates or invalid_rows or out_of_order)),
            "scope": "structural telemetry QA only; no claim of dataset fitness or safe operation"}


def compare(a: dict, b: dict) -> dict:
    """Recompute both sessions from commands; never compare incompatible scenarios."""
    def verified(ep):
        if not isinstance(ep, dict) or ep.get("schema") != SCHEMA:
            raise ValueError("Invalid episode")
        m = ep.get("scenario", {})
        canonical = make_scenario(m.get("template"), m.get("origin"))
        if canonical.manifest() != m:
            raise ValueError("Scenario manifest mismatch")
        replay = run(canonical, ep.get("commands"))
        if replay != ep:
            raise ValueError("Episode does not match deterministic replay")
        if not replay["outcome"]["complete"]:
            raise ValueError("Only completed sessions can be compared")
        return replay
    a, b = verified(a), verified(b)
    if a["scenario"]["scenario_id"] != b["scenario"]["scenario_id"]:
        raise ValueError("Scenario mismatch: compare identical templates and provenance")
    ao, bo = a["outcome"], b["outcome"]
    metrics = ("steps", "blocked_moves", "commands_during_link_loss")
    return {"scenario_id": a["scenario"]["scenario_id"],
            "baseline_id": a["episode_id"], "candidate_id": b["episode_id"],
            "before": ao, "after": bo,
            "delta": {m: bo[m] - ao[m] for m in metrics},
            "task_regressed": ao["task_success"] and not bo["task_success"],
            "quality_before": a["quality"]["structural_pass"],
            "quality_after": b["quality"]["structural_pass"],
            "scope": "simulation comparison; not a physical system release decision"}

def main():
    """Command line access to the simulation and QA engine."""
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    sim = sub.add_parser("run", help="Run an abstract synthetic scenario")
    sim.add_argument("template", choices=TEMPLATES)
    sim.add_argument("commands", nargs="*", choices=tuple(ACTIONS))
    qa = sub.add_parser("qa", help="Validate a recorded episode's structural telemetry")
    qa.add_argument("episode")
    imp = sub.add_parser("scenarios", help="List incident-derived training exercises from an alarm log")
    imp.add_argument("log")
    diff = sub.add_parser("compare", help="Compare two completed, verified simulation episodes")
    diff.add_argument("baseline")
    diff.add_argument("candidate")
    a = parser.parse_args()
    def load(p):
        path = Path(p)
        if path.stat().st_size > 1_000_000:
            raise ValueError("Episode exceeds 1 MB limit")
        return json.loads(path.read_text(encoding="utf-8"))
    if a.operation == "run":
        result = run(make_scenario(a.template), a.commands)
    elif a.operation == "qa":
        result = assess_telemetry(load(a.episode))
    elif a.operation == "scenarios":
        result = incident_scenarios(a.log)
    else:
        result = compare(load(a.baseline), load(a.candidate))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
