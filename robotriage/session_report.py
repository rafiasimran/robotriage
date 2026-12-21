"""Server-generated, deterministic session reports from validated inputs.

PDF is a self-contained text report, CSV holds one row per attempted operation,
JSON retains original evidence. No persistent user data or external services.
"""
from __future__ import annotations
import csv, io, json, textwrap
from datetime import datetime, timezone
from .arm import run as run_arm
from .training import run as run_cart, compare
from .web import get_catalogue
from .development import experiment

FORMATS={"pdf":"application/pdf","csv":"text/csv; charset=utf-8","json":"application/json; charset=utf-8"}
LABELS={"arm":"Manipulation session","cart":"Operator training session","learning":"Learning experiment"}

def evaluate(lab, inputs):
    if not isinstance(inputs,dict):raise ValueError("Invalid inputs")
    if lab=="arm" and set(inputs)=={"scenario","commands"}:
        return run_arm(inputs["scenario"],inputs["commands"])
    if lab=="cart" and set(inputs)=={"scenario_id","commands"}:
        scenario=get_catalogue().get(inputs["scenario_id"])
        if scenario is None:raise ValueError("Unknown scenario")
        return run_cart(scenario,inputs["commands"])
    if lab=="learning" and set(inputs)=={"seed","budget","gap_pct"}:
        return experiment(**inputs)
    raise ValueError("Unsupported session inputs")

def result_id(result):
    return result.get("episode_id") or result["experiment_id"]

def describe(lab,r):
    """Return summary lines, columns and complete attempted-record table."""
    if lab=="arm":
        q,s,m=r["quality"],r["state"],r["metrics"]
        summary=[f"Scenario: {r['scenario']}",f"Task: {'Complete' if s['task_success'] else 'Incomplete'}",
            f"Capture: {q['received']} / {q['expected']} | structural QA: {'PASS' if q['pass'] else 'FAIL' if q['expected'] else 'NOT ASSESSED'}",
            f"Missing steps: {', '.join(map(str,q['missing_steps'])) or 'none'}",
            f"Rejected commands: {m['rejected_commands']}",
            "Peak sampled static torque (N m): "+str(m["peak_sampled_holding_torque_nm"]),
            "Scope: geometric two-link model; gravity-only holding torque, not dynamics or safety validation."]
        lookup={x["step"]:x for x in r["records"]}
        cols=["step","command","capture","shoulder_deg","elbow_deg","tip_x_m","tip_y_m","shoulder_torque_nm","elbow_torque_nm","held","rejected"]
        rows=[]
        for i,cmd in enumerate(r["commands"],1):
            x=lookup.get(i)
            rows.append([i,cmd,"captured",*x["joint_deg"],*x["tip_m"],*x["holding_torque_nm"],x["holding"],x["rejected"] or ""] if x else [i,cmd,"missing",*[""]*8])
    elif lab=="cart":
        q,o=r["quality"],r["outcome"]
        summary=[f"Scenario: {r['scenario']['title']}",f"Task: {'Complete' if o['task_success'] else 'Incomplete'}",
            f"Capture: {q['received_records']} / {q['expected_records']} | structural QA: {'PASS' if q['structural_pass'] else 'FAIL' if r['expected_steps'] else 'NOT ASSESSED'}",
            f"Blocked moves: {o['blocked_moves']} | commands during link loss: {o['commands_during_link_loss']}",
            f"Missing steps: {', '.join(map(str,q['missing_steps'])) or 'none'}",
            "Scope: synthetic grid-cart exercise, not actual hardware or operational safety evidence."]
        lookup={x["step"]:x for x in r["telemetry"]}
        cols=["step","command","capture","x_cell","y_cell","state","goal_reached","t_ms"]
        rows=[]
        for i,cmd in enumerate(r["commands"],1):
            x=lookup.get(i)
            rows.append([i,cmd,"captured",*x["position"],x["state"],x["goal_reached"],x["t_ms"]] if x else [i,cmd,"missing",*[""]*5])
    else:
        summary=[f"Seed {r['seed']} | probe budget {r['budget']} | configured capture loss {r['gap_pct']}%",
            "72 paired held-out tasks per method; test results never update policies.",
            "Method | captured / attempted | success | mean error | mean moves"]
        for m in r["methods"]:
            h=m["held_out"]
            summary.append(f"{m['method']:8} | {m['accepted']}/{m['attempted']} | {h['success_pct']:.2f}% | {1000*h['mean_error_m']:.2f} mm | {h['mean_steps']:.2f}")
        summary+=["Single seed; no statistical proof of adaptive superiority. Synthetic sliding response only.",
            "Effort proxy is normalized impulse squared; not joules or electrical energy."]
        cols=["method","probe","context","axis","impulse","prediction_m","observation_m","residual_m","capture","selection_reason"]
        rows=[[m["method"],p["probe"],p["context"],p["axis"],p["impulse"],p["prediction_m"],p["observed_m"],p["residual_m"],"captured" if p["accepted"] else "missing",p["reason"]] for m in r["methods"] for p in m["probes"]]
    return summary,cols,rows

def ascii_text(s):
    return str(s).replace("–","-").replace("—","-").replace("·","|").encode("ascii","replace").decode()

def pdf_document(title,summary,identifier,detail):
    """Small standards-compliant PDF with repeat headers and page numbering."""
    def esc(s):return ascii_text(s).replace("\\","\\\\").replace("(","\\(").replace(")","\\)")
    lines=[]
    for s in [*summary,"","Evidence detail",*detail]:
        lines.extend(textwrap.wrap(ascii_text(s),width=95,break_long_words=True) or [""])
    pages=[lines[i:i+37] for i in range(0,len(lines),37)] or [[]]
    objs=[b"<< /Type /Catalog /Pages 2 0 R >>",b"",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"]
    kids=[]
    for i,page in enumerate(pages,1):
        content=["0.08 0.15 0.22 rg 0 760 595 82 re f","1 1 1 rg",
                 "BT /F2 20 Tf 42 801 Td (RoboTriage) Tj ET",
                 f"BT /F1 12 Tf 42 779 Td ({esc(title)}) Tj ET",
                 f"0.13 0.19 0.24 rg BT /F1 9 Tf 42 738 Td (Evidence ID: {esc(identifier)}) Tj ET"]
        for j,line in enumerate(page):
            content.append(f"BT /F1 10 Tf 42 {710-j*17} Td ({esc(line)}) Tj ET")
        content.append(f"BT /F1 9 Tf 42 40 Td (Synthetic evidence | Page {i} of {len(pages)}) Tj ET")
        stream="\n".join(content).encode("ascii");page_id=len(objs)+1;stream_id=page_id+1;kids.append(f"{page_id} 0 R")
        objs.extend([f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {stream_id} 0 R >>".encode(),f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"\nendstream"])
    objs[1]=f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>".encode()
    out=bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n");offsets=[0]
    for i,obj in enumerate(objs,1):
        offsets.append(len(out));out.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
    xref=len(out);out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for off in offsets[1:]:out.extend(f"{off:010d} 00000 n \n".encode())
    out.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(out)

def build(lab,inputs,expected_id,fmt):
    if lab not in LABELS or fmt not in FORMATS:raise ValueError("Invalid format or lab")
    r=evaluate(lab,inputs);rid=result_id(r)
    if expected_id!=rid:raise ValueError("Stale or mismatched evidence; rerun the exercise")
    summary,columns,rows=describe(lab,r)
    if fmt=="json":body=json.dumps(r,indent=2,allow_nan=False).encode()
    elif fmt=="csv":
        f=io.StringIO(newline="");w=csv.writer(f);w.writerow(["evidence_id",*columns]);w.writerows([[rid,*row] for row in rows]);body=f.getvalue().encode("utf-8-sig")
    else:
        details=[]
        if lab=="learning":
            for m in r["methods"]:
                details.append(f"{m['method']}: {m['accepted']} accepted, {m['attempted']-m['accepted']} missing")
                details.extend(f"  {v['context']} - x: {v['x']}, y: {v['y']}" for v in m["coverage"])
        else:
            details.extend(f"Step {v[0]} | {v[1]} | {v[2]}" for v in rows)
        if not details:details=["No operations recorded."]
        body=pdf_document(LABELS[lab],summary,rid,details)
    return body,FORMATS[fmt],f"robotriage-{lab}-{rid[:12]}.{fmt}"
