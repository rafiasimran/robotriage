from io import BytesIO
import json
import unittest
from robotriage.web import endpoint

def request(op,method="GET",body=None,origin=None):
    raw=json.dumps(body).encode() if body is not None else b""
    env={"REQUEST_METHOD":method,"HTTP_HOST":"preview.example","CONTENT_LENGTH":str(len(raw)),
         "CONTENT_TYPE":"application/json","wsgi.input":BytesIO(raw)}
    if origin:env["HTTP_ORIGIN"]=origin
    status=[]
    result=endpoint(op)(env,lambda s,h:status.append(s))
    return int(status[0].split()[0]),json.loads(b"".join(result))

class WebTests(unittest.TestCase):
    def test_run_uses_same_engine_and_rejects_unknown(self):
        code,entries=request("scenarios")
        self.assertEqual(code,200)
        s=next(x for x in entries if x["template"]=="recording-gap" and x["origin"] is None)
        code,e=request("run","POST",{"scenario_id":s["scenario_id"],"commands":["east"]*5})
        self.assertEqual(code,200)
        self.assertEqual(e["quality"]["coverage_pct"],60)
        self.assertTrue(e["outcome"]["task_success"])
        self.assertEqual(request("run","POST",{"scenario_id":"unknown","commands":[]})[0],400)

    def test_compare_validates_catalogue_and_origin(self):
        _,entries=request("scenarios")
        s=entries[0]
        _,a=request("run","POST",{"scenario_id":s["scenario_id"],"commands":["wait"]+["east"]*5})
        _,b=request("run","POST",{"scenario_id":s["scenario_id"],"commands":["east"]*5})
        code,c=request("compare","POST",{"baseline":a,"candidate":b})
        self.assertEqual(code,200);self.assertEqual(c["delta"]["steps"],-1)
        self.assertEqual(request("run","POST",{"scenario_id":s["scenario_id"],"commands":[]},"https://other.example")[0],403)

    def test_wrong_method(self):
        self.assertEqual(request("run")[0],405)
