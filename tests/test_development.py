import io,json,unittest
from robotriage.development import experiment, cases, plant
from api.development import app

class DevelopmentTests(unittest.TestCase):
    def test_reproducible(self):
        self.assertEqual(experiment(),experiment())
        self.assertNotEqual(experiment(7)["experiment_id"],experiment(8)["experiment_id"])
    def test_paired_heldout(self):
        r=experiment()
        self.assertEqual(len(cases(7,"test",12)),72)
        self.assertNotEqual(cases(7,"validation",3),cases(7,"test",3))
        self.assertEqual({m["held_out"]["episodes"] for m in r["methods"]},{72})
        self.assertEqual({tuple(m["held_out"]["example"]["target"]) for m in r["methods"]}.__len__(),1)
    def test_budgets_and_curation(self):
        r=experiment(gap_pct=30)
        for m in r["methods"][1:]:
            self.assertEqual(m["attempted"],36)
            self.assertEqual(m["accepted"],sum(p["observed_m"] is not None for p in m["probes"]))
            self.assertEqual(m["accepted"],sum(c["x"]+c["y"] for c in m["coverage"]))
            self.assertTrue(any(p["observed_m"] is None for p in m["probes"]))
    def test_learning(self):
        r=experiment()
        for m in r["methods"][1:]:
            self.assertLess(m["held_out"]["mean_error_m"],r["methods"][0]["held_out"]["mean_error_m"])
            self.assertNotEqual(m["learned_gains"],r["methods"][0]["learned_gains"])
    def test_zero_loss(self):
        self.assertTrue(all(m["accepted"]==m["attempted"] for m in experiment(gap_pct=0)["methods"]))
    def test_signed_response(self):
        self.assertAlmostEqual(plant(0,0,-.5),-plant(0,0,.5))
        self.assertAlmostEqual(plant(0,0,1),4*plant(0,0,.5))
    def test_rejects(self):
        for kwargs in ({"seed":True},{"budget":97},{"seed":-1},{"gap_pct":31},{"budget":12.5}):
            with self.assertRaises(ValueError):experiment(**kwargs)
    def test_api(self):
        def request(payload,origin=None):
            body=json.dumps(payload).encode(); status=[]
            env={"REQUEST_METHOD":"POST","CONTENT_LENGTH":str(len(body)),"CONTENT_TYPE":"application/json","wsgi.input":io.BytesIO(body),"HTTP_HOST":"example"}
            if origin:env["HTTP_ORIGIN"]=origin
            out=json.loads(b"".join(app(env,lambda s,h:status.append(s))))
            return status[0],out
        self.assertEqual(request({"seed":3,"budget":12})[0],"200 OK")
        self.assertEqual(request({"seed":True})[0],"400 Bad Request")
        self.assertEqual(request({"unrecognized":1})[0],"400 Bad Request")
        self.assertEqual(request({}, "https://elsewhere.test")[0],"403 Forbidden")

if __name__=="__main__":unittest.main()
