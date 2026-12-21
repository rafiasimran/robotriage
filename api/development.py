"""Read-only bounded experimental benchmark, no credentials or device access."""
import json
from robotriage.development import experiment

def app(environ,start_response):
    def reply(status,data):
        body=json.dumps(data,allow_nan=False).encode()
        start_response(status,[("Content-Type","application/json"),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff")])
        return [body]
    method=environ.get("REQUEST_METHOD")
    if method=="GET":return reply("200 OK",experiment())
    if method!="POST":return reply("405 Method Not Allowed",{"error":"GET or POST required"})
    host=environ.get("HTTP_HOST");origin=environ.get("HTTP_ORIGIN")
    if origin and origin not in {f"https://{host}",f"http://{host}"}:return reply("403 Forbidden",{"error":"Cross-origin request rejected"})
    if environ.get("CONTENT_TYPE","").split(";")[0].strip()!="application/json":return reply("415 Unsupported Media Type",{"error":"JSON required"})
    try:
        n=int(environ.get("CONTENT_LENGTH","0"))
        if not 0<n<=2048:return reply("413 Payload Too Large",{"error":"Body size rejected"})
        data=json.loads(environ["wsgi.input"].read(n))
        if not isinstance(data,dict) or set(data)-{"seed","budget","gap_pct"}:raise ValueError
        return reply("200 OK",experiment(**data))
    except (ValueError,TypeError):return reply("400 Bad Request",{"error":"Invalid experiment parameters"})
