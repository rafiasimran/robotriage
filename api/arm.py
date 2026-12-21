"""Bounded, stateless arm training endpoint. No connection to hardware."""
import json
from robotriage.arm import run,self_test
def app(environ,start_response):
    def reply(status,data):
        b=json.dumps(data,allow_nan=False).encode()
        start_response(status,[("Content-Type","application/json"),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff")])
        return [b]
    if environ.get("REQUEST_METHOD")=="GET":
        r=self_test()
        return reply("200 OK" if r["ok"] else "500 Internal Server Error",r)
    if environ.get("REQUEST_METHOD")!="POST":return reply("405 Method Not Allowed",{"error":"POST required"})
    host=environ.get("HTTP_HOST");origin=environ.get("HTTP_ORIGIN")
    if origin and origin not in {f"https://{host}",f"http://{host}"}:return reply("403 Forbidden",{"error":"Cross-origin request rejected"})
    if environ.get("CONTENT_TYPE","").split(";")[0].strip()!="application/json":return reply("415 Unsupported Media Type",{"error":"JSON required"})
    try:
        n=int(environ.get("CONTENT_LENGTH","0"))
        if not 0<n<=12000:return reply("413 Payload Too Large",{"error":"Body size rejected"})
        data=json.loads(environ["wsgi.input"].read(n))
        if not isinstance(data,dict):raise ValueError
        return reply("200 OK",run(data.get("scenario"),data.get("commands")))
    except (ValueError,TypeError,KeyError):
        return reply("400 Bad Request",{"error":"Invalid arm simulation request"})
