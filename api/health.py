from robotriage.training import make_scenario, run, compare
import json
def app(environ, start_response):
    if environ.get("REQUEST_METHOD") != "GET":
        start_response("405 Method Not Allowed",[("Content-Type","application/json")])
        return [b'{"error":"GET required"}']
    s=make_scenario("nominal")
    a=run(s,["wait"]+["east"]*5)
    b=run(s,["east"]*5)
    gap=run(make_scenario("recording-gap"),["east"]*5)
    c=compare(a,b)
    checks={"nominal_success":b["outcome"]["task_success"],"nominal_coverage":b["quality"]["coverage_pct"],"gap_task_success":gap["outcome"]["task_success"],"gap_coverage":gap["quality"]["coverage_pct"],"gap_quality_pass":gap["quality"]["structural_pass"],"comparison_step_delta":c["delta"]["steps"]}
    ok=checks=={"nominal_success":True,"nominal_coverage":100.0,"gap_task_success":True,"gap_coverage":60.0,"gap_quality_pass":False,"comparison_step_delta":-1}
    data=json.dumps({"ok":ok,"checks":checks,"scope":"synthetic simulation self-test"}).encode()
    start_response("200 OK" if ok else "500 Internal Server Error",[("Content-Type","application/json"),("Cache-Control","no-store"),("Content-Length",str(len(data)))])
    return [data]
