"""Deterministic two-link vertical-plane mechanics trainer, no hardware drivers.

Rigid massless-pin kinematic joints; uniform link masses, gravity static holding
torque only. Joint commands interpolate geometrically; no motor/current,
contact dynamics, or physical safety validation.
"""
from __future__ import annotations
import math
from .training import digest

L1,L2=0.45,0.35
M1,M2=0.65,0.45
G=9.81
QMIN=(-20,-145)
QMAX=(150,145)
HOME=(85,-70)
PICK=(0.54,0.27)
DROP=(0.18,0.65)
TOL=0.035
MAX_COMMANDS=120
SCENARIOS={
    "nominal":{"payload_kg":0.15,"missing_steps":[],"obstacle":None},
    "recording-gap":{"payload_kg":0.15,"missing_steps":[2,4],"obstacle":None},
    "heavy-payload":{"payload_kg":0.5,"missing_steps":[],"obstacle":None},
    "fixture":{"payload_kg":0.15,"missing_steps":[],"obstacle":[0.40,0.12,0.06]},
}
COMMANDS=("shoulder+","shoulder-","elbow+","elbow-","pickup","place","home","grip","release","wait")

def fk(q):
    a,b=map(math.radians,q)
    elbow=(L1*math.cos(a),L1*math.sin(a))
    return ((0.0,0.0),elbow,(elbow[0]+L2*math.cos(a+b),elbow[1]+L2*math.sin(a+b)))

def ik(point):
    x,y=point
    c=(x*x+y*y-L1*L1-L2*L2)/(2*L1*L2)
    if not -1<=c<=1:raise ValueError("Target unreachable")
    b=-math.acos(c)
    a=math.atan2(y,x)-math.atan2(L2*math.sin(b),L1+L2*math.cos(b))
    return (math.degrees(a),math.degrees(b))

def torque(q,payload):
    a,b=map(math.radians,q)
    # Gravity holding torque about horizontal axes, positive CCW in the model.
    t1=G*((M1*L1/2+(M2+payload)*L1)*math.cos(a)+(M2*L2/2+payload*L2)*math.cos(a+b))
    t2=G*(M2*L2/2+payload*L2)*math.cos(a+b)
    return [round(t1,5),round(t2,5)]

def segment_distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
    return math.dist(p,(a[0]+t*dx,a[1]+t*dy))

def blocked(q,obstacle):
    if any(x<lo or x>hi for x,lo,hi in zip(q,QMIN,QMAX)):return "joint_limit"
    points=fk(q)
    if any(p[1]<-1e-9 for p in points):return "floor_intersection"
    if obstacle and any(segment_distance(obstacle[:2],a,b)<=obstacle[2]+0.015 for a,b in zip(points,points[1:])):
        return "fixture_intersection"
    return None

def vector(v):return [round(x,6) for x in v]

def run(scenario,commands):
    if not isinstance(scenario,str) or scenario not in SCENARIOS:raise ValueError("Unknown scenario")
    if not isinstance(commands,list) or len(commands)>MAX_COMMANDS or any(not isinstance(x,str) or x not in COMMANDS for x in commands):
        raise ValueError("Invalid commands")
    s=SCENARIOS[scenario];q=HOME;held=False;obj=PICK;records=[];events=[];rejected=0;complete=False;peak=[0.,0.]
    for step,cmd in enumerate(commands,1):
        if complete:raise ValueError("Task already completed")
        target=q
        if cmd=="pickup":target=ik(PICK)
        elif cmd=="place":target=ik(DROP)
        elif cmd=="home":target=HOME
        elif cmd in ("shoulder+","shoulder-","elbow+","elbow-"):
            i=0 if cmd.startswith("shoulder") else 1
            target=list(q);target[i]+= 10 if cmd.endswith("+") else -10
        error=None
        if cmd not in ("grip","release","wait"):
            delta=max(abs(a-b) for a,b in zip(q,target))
            n=max(1,math.ceil(delta/1.0))
            for k in range(1,n+1):
                pose=tuple(a+(b-a)*k/n for a,b in zip(q,target))
                error=blocked(pose,s["obstacle"])
                if error:break
            if not error:q=tuple(target)
        elif cmd=="grip":
            if held:error="already_holding"
            elif math.dist(fk(q)[-1],obj)>TOL:error="object_out_of_reach"
            else:held=True;events.append({"step":step,"type":"object_picked"})
        elif cmd=="release":
            if not held:error="no_object_held"
            else:
                obj=fk(q)[-1];held=False
                complete=math.dist(obj,DROP)<=TOL
                events.append({"step":step,"type":"object_delivered" if complete else "object_released"})
        if error:
            rejected+=1;events.append({"step":step,"type":error,"command":cmd})
        if held:obj=fk(q)[-1]
        tor=torque(q,s["payload_kg"] if held else 0)
        peak=[max(x,abs(y)) for x,y in zip(peak,tor)]
        row={"step":step,"command":cmd,"joint_deg":vector(q),"tip_m":vector(fk(q)[-1]),"holding_torque_nm":tor,"object_m":vector(obj),"holding":held,"task_success":complete,"rejected":error}
        if step not in s["missing_steps"]:records.append(row)
        else:events.append({"step":step,"type":"capture_missing"})
    received=len(records);expected=len(commands)
    coverage=round(100*received/expected,2) if expected else None
    result={"schema":"robotriage.arm.v1","source":"synthetic_kinematic_simulation","scenario":scenario,
      "model":{"link_m":[L1,L2],"link_mass_kg":[M1,M2],"joint_limits_deg":[list(QMIN),list(QMAX)],"payload_kg":s["payload_kg"],"gravity_m_s2":G,"pickup_m":list(PICK),"drop_m":list(DROP),"tolerance_m":TOL,"obstacle":s["obstacle"]},
      "commands":commands[:],"state":{"joint_deg":vector(q),"points_m":[vector(p) for p in fk(q)],"object_m":vector(obj),"holding":held,"task_success":complete,"holding_torque_nm":torque(q,s["payload_kg"] if held else 0)},
      "quality":{"expected":expected,"received":received,"coverage_pct":coverage,"missing_steps":[i for i in range(1,expected+1) if i in s["missing_steps"]],"pass":expected>0 and received==expected},
      "metrics":{"rejected_commands":rejected,"peak_sampled_holding_torque_nm":peak},"records":records,"events":events,
      "limitations":"Geometric planar arm; sampled quasi-static gravity torque; no motor dynamics, physical collision certification, camera or hardware."}
    result["episode_id"]=digest(result)
    return result

def self_test():
    cmds=["pickup","grip","place","release"]
    a=run("nominal",cmds);b=run("recording-gap",cmds);h=run("heavy-payload",cmds)
    checks={"nominal_success":a["state"]["task_success"],"nominal_coverage":a["quality"]["coverage_pct"],
      "gap_success":b["state"]["task_success"],"gap_coverage":b["quality"]["coverage_pct"],"gap_quality_pass":b["quality"]["pass"],
      "heavy_payload_increases_peak":max(h["metrics"]["peak_sampled_holding_torque_nm"])>max(a["metrics"]["peak_sampled_holding_torque_nm"]),
      "ik_round_trip":math.dist(fk(ik(PICK))[-1],PICK)<1e-9}
    return {"ok":checks=={"nominal_success":True,"nominal_coverage":100.0,"gap_success":True,"gap_coverage":50.0,"gap_quality_pass":False,"heavy_payload_increases_peak":True,"ik_round_trip":True},"checks":checks,"scope":"synthetic mechanics self-test"}
