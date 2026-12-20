"""Local inspection evidence QA for a declared checklist, not geographic flight coverage.

Usage: python -m robotriage.inspection path/to/manifest.json
Pillow is required only for image analysis. No drone connection or flight control.
"""
import argparse
from datetime import datetime
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import pvariance

MAX_IMAGE_BYTES = 25_000_000
MAX_IMAGE_PIXELS = 20_000_000
MAX_RECORDS = 500
DEFAULTS = {"min_width": 640, "min_height": 480, "min_laplacian_variance": 50,
            "max_dark_fraction": 0.4, "max_bright_fraction": 0.4}


def parse_time(value):
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("Timestamp must have timezone")
    return t


def image_metrics(path, expected_hash):
    from PIL import Image
    if path.stat().st_size > MAX_IMAGE_BYTES:
        raise ValueError("Image exceeds size limit")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected_hash:
        raise ValueError("Image hash mismatch")
    from io import BytesIO
    try:
        im = Image.open(BytesIO(raw))
    except Image.DecompressionBombError as exc:
        raise ValueError("Image exceeds decoder pixel limit") from exc
    with im:
        w, h = im.size
        if w * h > MAX_IMAGE_PIXELS or w < 3 or h < 3:
            raise ValueError("Image dimensions outside bounds")
        gray = im.convert("L")
        gray.thumbnail((1024, 1024))
        x, y = gray.size
        if x < 3 or y < 3:
            raise ValueError("Downsampled image too small")
        pix = list(gray.get_flattened_data() if hasattr(gray, 'get_flattened_data') else gray.getdata())
        lap = [4*pix[i*x+j]-pix[(i-1)*x+j]-pix[(i+1)*x+j]-pix[i*x+j-1]-pix[i*x+j+1]
               for i in range(1,y-1) for j in range(1,x-1)]
        return {"width":w,"height":h,"analysis_width":x,"analysis_height":y,
                "laplacian_variance":round(pvariance(lap),4),
                "dark_fraction":round(sum(v<=10 for v in pix)/len(pix),5),
                "bright_fraction":round(sum(v>=245 for v in pix)/len(pix),5)}


def assess(manifest_path):
    p = Path(manifest_path).resolve()
    if p.stat().st_size > 1_000_000:
        raise ValueError("Manifest too large")
    m = json.loads(p.read_text(encoding="utf-8"))
    if m.get("schema") != "robotriage.inspection.v1":
        raise ValueError("Unsupported inspection schema")
    required = m.get("required_assets")
    captures = m.get("captures")
    if not isinstance(required,list) or not required or len(required)>MAX_RECORDS or any(not isinstance(x,str) or not x for x in required) or len(set(required))!=len(required):
        raise ValueError("Required assets must be a nonempty list of unique identifiers")
    if not isinstance(captures,list) or len(captures)>MAX_RECORDS:
        raise ValueError("Invalid captures array")
    limits = {**DEFAULTS, **m.get("thresholds",{})}
    if set(limits)!=set(DEFAULTS) or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in limits.values()) or any(limits[k]>1 for k in ("max_dark_fraction","max_bright_fraction")):
        raise ValueError("Invalid thresholds")
    accepted, seen = set(),set()
    rows=[]
    for i,c in enumerate(captures):
        result={"index":i, "asset":c.get("asset") if isinstance(c,dict) else None, "pass":False}
        try:
            if not isinstance(c,dict) or c.get("asset") not in required:
                raise ValueError("Unexpected asset")
            parse_time(c["captured_at"])
            name=c["file"]
            if not isinstance(name,str) or Path(name).is_absolute():
                raise ValueError("Relative image path required")
            f=(p.parent/name).resolve()
            if not f.is_relative_to(p.parent):
                raise ValueError("Image path escapes manifest folder")
            h=c["sha256"]
            if not isinstance(h,str) or len(h)!=64 or any(ch not in "0123456789abcdef" for ch in h):
                raise ValueError("Invalid SHA-256")
            if h in seen:
                raise ValueError("Duplicate image evidence")
            metrics=image_metrics(f,h)
            seen.add(h)
            reasons=[]
            if metrics["width"]<limits["min_width"] or metrics["height"]<limits["min_height"]:reasons.append("low_resolution")
            if metrics["laplacian_variance"]<limits["min_laplacian_variance"]:reasons.append("low_sharpness_proxy")
            if metrics["dark_fraction"]>limits["max_dark_fraction"]:reasons.append("excess_dark_pixels")
            if metrics["bright_fraction"]>limits["max_bright_fraction"]:reasons.append("excess_bright_pixels")
            result.update(metrics=metrics, reasons=reasons, passes_thresholds=not reasons)
            if not reasons:
                result["pass"]=True
                accepted.add(c["asset"])
        except (ValueError, KeyError, OSError, TypeError, AttributeError) as e:
            result["reasons"]=[str(e)]
        rows.append(result)
    missing=sorted(set(required)-accepted)
    return {"schema":m["schema"],"checklist_assets":len(required),"accepted_assets":len(accepted),
            "accepted_checklist_pct":round(100*len(accepted)/len(required),2),
            "missing_or_failed_assets":missing,"checklist_pass":not missing,
            "thresholds":limits,"captures":rows,
            "scope":"Declared asset checklist and heuristic image QA; not geographic coverage, defect detection, flight safety, or proof of inspection."}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    args=parser.parse_args()
    print(json.dumps(assess(args.manifest),indent=2,allow_nan=False))


if __name__=="__main__":
    main()
