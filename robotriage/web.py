"""Stateless, synthetic-only HTTP adapter for protected preview deployment.

Uses the same Python execution and QA engine as the local lab, without accepting
uploaded logs, external URLs, arbitrary paths, hardware commands or credentials.
"""
from functools import lru_cache
import json
from .training_server import catalogue, MAX_BODY
from .training import run, compare

@lru_cache(maxsize=1)
def get_catalogue():
    return catalogue()

def endpoint(operation):
    def app(environ, start_response):
        def reply(code,data):
            status={200:"200 OK",400:"400 Bad Request",403:"403 Forbidden",405:"405 Method Not Allowed",413:"413 Payload Too Large",415:"415 Unsupported Media Type"}[code]
            body=json.dumps(data,allow_nan=False).encode("utf-8")
            start_response(status,[("Content-Type","application/json; charset=utf-8"),
                                  ("Cache-Control","no-store"),("X-Content-Type-Options","nosniff"),
                                  ("Content-Length",str(len(body)))])
            return [body]
        method=environ.get("REQUEST_METHOD")
        if operation=="scenarios":
            if method!="GET":return reply(405,{"error":"GET required"})
            return reply(200,[s.manifest() for s in get_catalogue().values()])
        if method!="POST":return reply(405,{"error":"POST required"})
        origin=environ.get("HTTP_ORIGIN")
        host=environ.get("HTTP_HOST")
        # HTTPS preview or local HTTP in development, only matching origin.
        if origin and origin not in {f"https://{host}",f"http://{host}"}:
            return reply(403,{"error":"Cross-origin request rejected"})
        if environ.get("CONTENT_TYPE","").split(";")[0].strip()!="application/json":
            return reply(415,{"error":"JSON required"})
        try:
            n=int(environ.get("CONTENT_LENGTH","0"))
            if not 0<n<=MAX_BODY:return reply(413,{"error":"Body size rejected"})
            body=json.loads(environ["wsgi.input"].read(n))
            if not isinstance(body,dict):raise ValueError("JSON object required")
            if operation=="run":
                sid=body.get("scenario_id")
                if not isinstance(sid,str):raise ValueError("Invalid scenario")
                scenario=get_catalogue().get(sid)
                if scenario is None:raise ValueError("Unknown scenario")
                result=run(scenario,body.get("commands"))
            elif operation=="compare":
                # Only accept the synthetic catalogue, not user-created provenance.
                for name in ("baseline","candidate"):
                    ep=body.get(name)
                    if not isinstance(ep,dict):raise ValueError("Invalid episode")
                    m=ep.get("scenario")
                    if not isinstance(m,dict) or not isinstance(m.get("scenario_id"),str) or m["scenario_id"] not in get_catalogue():
                        raise ValueError("Scenario not in demo catalogue")
                result=compare(body["baseline"],body["candidate"])
            else:raise ValueError("Unknown operation")
            return reply(200,result)
        except (ValueError,TypeError,KeyError,AttributeError):
            return reply(400,{"error":"Invalid simulation request"})
    return app
