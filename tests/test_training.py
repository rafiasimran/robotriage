from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
import json
import unittest

from robotriage.training import (make_scenario, run, compare, assess_telemetry, incident_scenarios)
from robotriage.training_server import handler, catalogue

class TrainingTests(unittest.TestCase):
    def test_nominal_delivery(self):
        e = run(make_scenario("nominal"), ["east"]*5)
        self.assertTrue(e["outcome"]["task_success"])
        self.assertEqual(e["outcome"]["steps"], 5)
        self.assertEqual(e["quality"]["coverage_pct"], 100)
        self.assertTrue(e["quality"]["structural_pass"])

    def test_reproducible_digest(self):
        s = make_scenario("nominal")
        self.assertEqual(run(s, ["east"]*5), run(s, ["east"]*5))

    def test_link_loss_and_acknowledgement(self):
        e = run(make_scenario("link-loss"), ["east"]*4+["acknowledge"]+["east"]*4)
        self.assertTrue(e["outcome"]["task_success"])
        self.assertEqual(e["outcome"]["commands_during_link_loss"], 3)
        self.assertEqual(e["outcome"]["acknowledgement_delay_steps"], 0)
        self.assertEqual(e["telemetry"][2]["position"], [2,3])

    def test_no_acknowledgement_prevents_progress(self):
        e=run(make_scenario("link-loss"),["east"]*60)
        self.assertFalse(e["outcome"]["task_success"])
        self.assertTrue(e["outcome"]["complete"])
        self.assertEqual(e["outcome"]["position"],[2,3])

    def test_dropouts_fail_quality_even_on_success(self):
        e = run(make_scenario("recording-gap"), ["east"]*5)
        self.assertTrue(e["outcome"]["task_success"])
        self.assertEqual(e["quality"]["coverage_pct"], 60)
        self.assertEqual(e["quality"]["missing_steps"], [3,4])
        self.assertFalse(e["quality"]["structural_pass"])

    def test_empty_quality_is_not_pass(self):
        self.assertFalse(run(make_scenario("nominal"), [])["quality"]["structural_pass"])

    def test_duplicate_out_of_order_and_invalid(self):
        e=run(make_scenario("nominal"),["east"]*5)
        seq=e["telemetry"]
        seq[0]["t_ms"]=1
        seq.insert(2,deepcopy(seq[1]))
        seq[3],seq[4]=seq[4],seq[3]
        q=assess_telemetry(e)
        self.assertFalse(q["structural_pass"])
        self.assertEqual(q["duplicate_steps"],[2])
        self.assertEqual(q["invalid_row_indices"],[0])
        self.assertIn(1,q["missing_steps"])
        self.assertTrue(q["out_of_order_steps"])

    def test_bad_data_rejected(self):
        for cmd in [None, ["fly"], [True], ["east"]*61]:
            with self.assertRaises(ValueError):
                run(make_scenario("nominal"),cmd)

    def test_blocked_cell(self):
        e=run(make_scenario("nominal"),["east","north","east"])
        self.assertEqual(e["outcome"]["blocked_moves"],1)
        self.assertEqual(e["outcome"]["position"],[2,2])

    def test_comparison_identical_scenario(self):
        s=make_scenario("nominal")
        a=run(s,["wait"]+["east"]*5)
        b=run(s,["east"]*5)
        self.assertEqual(compare(a,b)["delta"]["steps"],-1)

    def test_comparison_rejects_incompatible_and_partial(self):
        a=run(make_scenario("nominal"),["east"]*5)
        for b in [run(make_scenario("recording-gap"),["east"]*5),run(make_scenario("nominal"),["east"])]:
            with self.assertRaises(ValueError):compare(a,b)

    def test_comparison_rejects_tampering(self):
        a=run(make_scenario("nominal"),["east"]*5)
        b=deepcopy(a);b["outcome"]["steps"]=1
        with self.assertRaises(ValueError):compare(a,b)

    def test_incident_provenance_and_scope(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"events.log"
            p.write_text("2026-10-19 10:00:00.000 | PLC | FAULT | E-PWR-01 | simulated\n2026-10-19 10:00:10.000 | PLC | INFO | RESUME | simulated\n",encoding="utf-8")
            entries=incident_scenarios(p)
        self.assertEqual(len(entries),1)
        self.assertEqual(entries[0]["template"],"link-loss")
        o=entries[0]["origin"]
        self.assertEqual(len(o["source_sha256"]),64)
        self.assertEqual(o["fault_code"],"E-PWR-01")
        self.assertIn("not causal",o["mapping"])

class APITests(unittest.TestCase):
    def test_http_roundtrip_and_rejection(self):
        scenarios=catalogue()
        server=ThreadingHTTPServer(("127.0.0.1",0),handler(scenarios,b"<html>Training</html>"))
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f"http://127.0.0.1:{server.server_port}"
        def req(path,body=None,headers=None):
            h={"Content-Type":"application/json",**(headers or {})}
            data=None if body is None else json.dumps(body).encode()
            return urlopen(Request(base+path,data=data,headers=h),timeout=3)
        try:
            with req("/api/scenarios") as response:
                entries=json.load(response)
            s=next(x for x in entries if x["template"]=="nominal")
            with req("/api/run",{"scenario_id":s["scenario_id"],"commands":["east"]*5}) as response:
                e=json.load(response)
            self.assertTrue(e["outcome"]["task_success"])
            for path,body,headers,status in [
                ("/api/run",{"scenario_id":"not-a-scenario","commands":[]},{},400),
                ("/api/run",{"scenario_id":s["scenario_id"],"commands":["fly"]},{},400),
                ("/api/run",{"scenario_id":s["scenario_id"],"commands":[]},{"Origin":"https://external.invalid"},403),
                ("/api/run",{},{"Content-Type":"text/plain"},415),
            ]:
                with self.assertRaises(HTTPError) as context:req(path,body,headers)
                self.assertEqual(context.exception.code,status)
        finally:
            server.shutdown();server.server_close();thread.join(timeout=3)

if __name__=="__main__": unittest.main()
