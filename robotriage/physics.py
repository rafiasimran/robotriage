"""Headless MuJoCo planar-cart benchmark; no physical hardware or safety claim.

Engine: Google DeepMind MuJoCo (Apache-2.0). Original abstract MJCF model.
The mechanical work proxy is not electrical or battery energy.
"""
from __future__ import annotations
from hashlib import sha256
import json
import math
from .training import digest

SCHEMA = "robotriage.physics.v1"
ENGINE_VERSION = "3.3.7"
DT = 0.01
SUBSTEPS = 50
MAX_COMMANDS = 60
FORCE_N = 4.0
VECTORS = {"east": (1, 0), "west": (-1, 0), "north": (0, 1), "south": (0, -1), "wait": (0, 0)}
# Two translational degrees of freedom, not a wheeled vehicle model.
MODEL = """<mujoco model="robotriage_planar_cart">
  <option timestep="0.01" gravity="0 0 0" integrator="implicitfast"/>
  <worldbody>
    <geom name="barrier" type="box" pos="0.9 0 0.1" size="0.12 0.45 0.16"/>
    <body name="cart" pos="0 0 0.1">
      <joint name="slide_x" type="slide" axis="1 0 0" damping="4" limited="true" range="-2 3"/>
      <joint name="slide_y" type="slide" axis="0 1 0" damping="4" limited="true" range="-2 2"/>
      <geom name="cart_geom" type="box" size="0.18 0.18 0.1" mass="2"/>
    </body>
  </worldbody>
  <actuator>
    <motor name="x_motor" joint="slide_x" ctrllimited="true" ctrlrange="-4 4"/>
    <motor name="y_motor" joint="slide_y" ctrllimited="true" ctrlrange="-4 4"/>
  </actuator>
</mujoco>"""
MODEL_HASH = sha256(MODEL.encode()).hexdigest()


def run_physics(commands: list[str]) -> dict:
    if not isinstance(commands, list) or not 1 <= len(commands) <= MAX_COMMANDS:
        raise ValueError("Supply between 1 and 60 commands")
    if any(not isinstance(x, str) or x not in VECTORS for x in commands):
        raise ValueError("Unsupported physics command")
    import mujoco
    if mujoco.__version__ != ENGINE_VERSION:
        raise RuntimeError(f"Expected MuJoCo {ENGINE_VERSION}; found {mujoco.__version__}")
    model = mujoco.MjModel.from_xml_string(MODEL)
    data = mujoco.MjData(model)
    work = 0.0
    distance = 0.0
    contact_steps = 0
    records = []
    for i, command in enumerate(commands, 1):
        dx, dy = VECTORS[command]
        data.ctrl[:] = [dx * FORCE_N, dy * FORCE_N]
        local_contacts = 0
        for _ in range(SUBSTEPS):
            last = [float(x) for x in data.qpos]
            mujoco.mj_step(model, data)
            if not all(math.isfinite(float(x)) for x in (*data.qpos, *data.qvel)):
                raise RuntimeError("Non-finite physics state")
            distance += math.dist(last, [float(x) for x in data.qpos])
            # Estimated positive mechanical work of applied generalized force.
            power = sum(float(f)*float(v) for f,v in zip(data.qfrc_actuator,data.qvel))
            work += max(0.0,power)*DT
            local_contacts += int(data.ncon > 0)
        contact_steps += local_contacts
        records.append({"sample":i,"t_s":round(float(data.time),6),"command":command,
                        "position_m":[round(float(x),8) for x in data.qpos],
                        "velocity_m_s":[round(float(x),8) for x in data.qvel],
                        "contact_substeps":local_contacts})
    result = {"schema":SCHEMA,"source":"headless_physics_simulation",
              "engine":"MuJoCo","engine_version":mujoco.__version__,"model_sha256":MODEL_HASH,
              "commands":commands[:],"integration_step_s":DT,"substeps_per_command":SUBSTEPS,
              "records":records,"metrics":{"duration_s":round(float(data.time),6),
              "distance_m":round(distance,6),"contact_substeps":contact_steps,
              "positive_mechanical_work_proxy_j":round(work,6)},
              "scope":"Planar two-axis cart; zero gravity, joint damping, rigid barrier. Not a validated vehicle, real energy prediction or safety assessment."}
    result["episode_id"] = digest(result)
    return result


def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("commands",nargs="+",choices=tuple(VECTORS))
    a=p.parse_args()
    print(json.dumps(run_physics(a.commands),indent=2,allow_nan=False))


if __name__=="__main__":
    main()
