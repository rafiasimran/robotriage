"""CPU-only active learning experiment for a simplified planar sliding object.

Original implementation inspired by developmental exploration and data curation.
No hardware, camera, contact engine, neural policy or quantum execution.
"""
from __future__ import annotations
import math, random, statistics
from .training import digest

CONTEXTS=("light/smooth","light/rough","medium/smooth","medium/rough","heavy/smooth","heavy/rough")
AXES=("x","y")
# Coefficients in m per unit squared normalized impulse; hidden from learner.
GAIN=((.39,.29),(.16,.13),(.25,.32),(.095,.12),(.15,.19),(.055,.075))
PRIOR=.20
METHODS=("random","balanced","adaptive")
TOL=.025
MAX_STEPS=10

def rng(seed,*parts):
    return random.Random(":".join(map(str,(seed,*parts))))

def plant(c,axis,impulse,variation=1.,noise=0.):
    # Illustrative sliding-distance law; impulse^2/(2*m^2*mu*g) collapsed into gain.
    return GAIN[c][axis]*variation*math.copysign(impulse*impulse,impulse)+noise

def estimate(bank,c,a):
    rows=bank[c][a]
    # Ridge estimate using a weak nominal prior.
    return max(.025,(.05*PRIOR+sum(x*y for x,y in rows))/(.05+sum(x*x for x,y in rows)))

def rollout(bank,case):
    c,variation,target=case
    pos=[0.,0.]; trace=[pos[:]]; work=0.
    for _ in range(MAX_STEPS):
        error=[target[i]-pos[i] for i in range(2)]
        if math.hypot(*error)<=TOL:break
        a=max(range(2),key=lambda i:abs(error[i]))
        magnitude=min(1.,math.sqrt(abs(error[a])/estimate(bank,c,a)))
        u=math.copysign(magnitude,error[a])
        pos[a]+=plant(c,a,u,variation)
        work+=u*u
        trace.append([round(x,5) for x in pos])
    distance=math.dist(pos,target)
    return {"success":distance<=TOL,"error_m":round(distance,6),"steps":len(trace)-1,
            "effort_proxy":round(work,6),"trace":trace,"target":list(target),"context":CONTEXTS[c]}

def cases(seed,split,count):
    # Independent validation and held-out streams; same cases for all methods.
    r=rng(seed,split)
    return [(c,r.uniform(.83,1.17),(r.choice((-1,1))*r.uniform(.08,.27),r.choice((-1,1))*r.uniform(.08,.27)))
            for c in range(len(CONTEXTS)) for _ in range(count)]

def evaluate(bank,examples):
    outcomes=[rollout(bank,x) for x in examples]
    return {"episodes":len(outcomes),"successes":sum(x["success"] for x in outcomes),
            "success_pct":round(100*statistics.mean(x["success"] for x in outcomes),2),
            "mean_error_m":round(statistics.mean(x["error_m"] for x in outcomes),6),
            "mean_steps":round(statistics.mean(x["steps"] for x in outcomes),3),
            "mean_effort_proxy":round(statistics.mean(x["effort_proxy"] for x in outcomes),4),
            "example":outcomes[0]}

def experiment(seed=7,budget=36,gap_pct=10):
    if type(seed) is not int or not 0<=seed<=99999 or type(budget) is not int or not 12<=budget<=96 or type(gap_pct) is not int or not 0<=gap_pct<=30:
        raise ValueError("Seed 0–99999, budget 12–96, capture loss 0–30")
    validation=cases(seed,"validation",3); test=cases(seed,"test",12)
    result=[]
    for method in ("prior",)+METHODS:
        bank=[[[] for _ in AXES] for _ in CONTEXTS]; attempts=[[0]*2 for _ in CONTEXTS]; log=[]
        checkpoints=[{"probes":0,**{k:v for k,v in evaluate(bank,validation).items() if k!="example"}}]
        for step in range(0 if method=="prior" else budget):
            r=rng(seed,"selection",step)
            pairs=[(c,a) for c in range(len(CONTEXTS)) for a in range(2)]
            if method=="random":c,a=r.choice(pairs);reason="uniform random"
            elif method=="balanced":c,a=pairs[step%len(pairs)];reason="round-robin coverage"
            else:
                errors=[statistics.mean(rollout(bank,x)["error_m"] for x in validation if x[0]==c) for c in range(len(CONTEXTS))]
                def score(pair):
                    c,a=pair
                    # A bounded uncertainty proxy + validation residual; no test access.
                    info=1/math.sqrt(.05+sum(x*x for x,y in bank[c][a]))
                    return info+min(errors[c]/TOL,5.)*.6
                c,a=max(pairs,key=lambda p:(score(p),-attempts[p[0]][p[1]],-p[0],-p[1]))
                reason="uncertainty + validation error"
            i=attempts[c][a];attempts[c][a]+=1
            # Per-context occurrence seeds common across collection strategies.
            probe=rng(seed,"probe",c,a,i)
            u=probe.uniform(.55,1.)*probe.choice((-1,1))
            x=math.copysign(u*u,u);pred=estimate(bank,c,a)*x
            y=plant(c,a,u,probe.uniform(.90,1.10),probe.gauss(0,.003))
            missing=probe.random()<gap_pct/100
            if not missing:bank[c][a].append((x,y))
            log.append({"probe":step+1,"context":CONTEXTS[c],"axis":AXES[a],"impulse":round(u,6),
                        "prediction_m":round(pred,6),"observed_m":None if missing else round(y,6),
                        "residual_m":None if missing else round(abs(y-pred),6),"accepted":not missing,"reason":reason})
            if (step+1)%6==0 or step+1==budget:
                checkpoints.append({"probes":step+1,**{k:v for k,v in evaluate(bank,validation).items() if k!="example"}})
        result.append({"method":method,"attempted":len(log),"accepted":sum(x["accepted"] for x in log),
                       "coverage":[{"context":CONTEXTS[c],"x":len(bank[c][0]),"y":len(bank[c][1])} for c in range(len(CONTEXTS))],
                       "learned_gains":[[round(estimate(bank,c,a),6) for a in range(2)] for c in range(len(CONTEXTS))],
                       "validation_curve":checkpoints,"held_out":evaluate(bank,test),"probes":log})
    data={"schema":"robotriage.development.v1","seed":seed,"budget":budget,"gap_pct":gap_pct,
          "model":"simplified planar sliding response; normalized impulse; no contact solver",
          "protocol":{"contexts":list(CONTEXTS),"validation_episodes":len(validation),"test_episodes":len(test),
                      "tolerance_m":TOL,"max_steps":MAX_STEPS,"held_out_policy":"frozen; no updates from test outcomes",
                      "effort_proxy":"sum squared normalized impulses; not electrical energy"},
          "methods":result}
    data["experiment_id"]=digest(data)
    return data
