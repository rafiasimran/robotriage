"""Generate the exact report corresponding to a validated session digest."""
import json
from robotriage.session_report import build

def app(environ,start_response):
    def error(code,message):
        start_response(code,[("Content-Type","application/json"),("Cache-Control","no-store")])
        return [json.dumps({"error":message}).encode()]
    if environ.get("REQUEST_METHOD")!="POST":return error("405 Method Not Allowed","POST required")
    host=environ.get("HTTP_HOST");origin=environ.get("HTTP_ORIGIN")
    if origin and origin not in {f"https://{host}",f"http://{host}"}:return error("403 Forbidden","Cross-origin request rejected")
    if environ.get("CONTENT_TYPE","").split(";")[0].strip()!="application/json":return error("415 Unsupported Media Type","JSON required")
    try:
        n=int(environ.get("CONTENT_LENGTH","0"))
        if not 0<n<=16000:return error("413 Payload Too Large","Body size rejected")
        d=json.loads(environ["wsgi.input"].read(n))
        if not isinstance(d,dict) or set(d)!={"lab","inputs","expected_id","format"}:raise ValueError
        body,ctype,name=build(d["lab"],d["inputs"],d["expected_id"],d["format"])
    except (ValueError,TypeError,KeyError,AttributeError):
        return error("400 Bad Request","Invalid request or stale evidence; rerun the exercise")
    start_response("200 OK",[("Content-Type",ctype),("Content-Disposition",f'attachment; filename="{name}"'),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff"),("Content-Length",str(len(body)))])
    return [body]
