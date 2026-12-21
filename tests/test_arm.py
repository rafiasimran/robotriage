import unittest, math, json, io
from robotriage.arm import *
from api.arm import app
class ArmTests(unittest.TestCase):
 def test_fk(self):
  self.assertAlmostEqual(fk([0,0])[-1][0],0.8)
  self.assertAlmostEqual(fk([90,0])[-1][1],0.8)
 def test_ik(self):
  for point in (PICK,DROP):self.assertLess(math.dist(fk(ik(point))[-1],point),1e-9)
  with self.assertRaises(ValueError):ik((1,1))
 def test_gravity(self):
  self.assertAlmostEqual(torque([90,0],.5)[0],0)
  self.assertGreater(torque([0,0],.5)[0],torque([0,0],0)[0])
 def test_delivery(self):self.assertTrue(self_test()["ok"])
 def test_grip_invalid(self):self.assertEqual(run("nominal",["grip"])["metrics"]["rejected_commands"],1)
 def test_constraint(self):
  self.assertEqual(blocked((160,0),None),"joint_limit")
  self.assertEqual(blocked((-10,0),None),"floor_intersection")
  self.assertEqual(blocked((0,0),[.2,0,.05]),"fixture_intersection")
  e=run("nominal",["shoulder+"]*10)
  self.assertGreater(e["metrics"]["rejected_commands"],0)
  self.assertLessEqual(e["state"]["joint_deg"][0],150)
 def test_gap(self):
  e=run("recording-gap",["pickup","grip","place","release"])
  self.assertEqual([x["step"] for x in e["records"]],[1,3]);self.assertFalse(e["quality"]["pass"])
 def test_determinism(self):self.assertEqual(run("nominal",["pickup","grip"]),run("nominal",["pickup","grip"]))
 def test_bad_payloads(self):
  for s,c in [("bad",[]),("nominal",["fly"]),("nominal",["wait"]*121),("nominal",[{}])]:
   with self.assertRaises(ValueError):run(s,c)
 def test_api(self):
  def call(body,origin=None):
   b=json.dumps(body).encode();status=[]
   env={"REQUEST_METHOD":"POST","HTTP_HOST":"local","CONTENT_TYPE":"application/json","CONTENT_LENGTH":str(len(b)),"wsgi.input":io.BytesIO(b)}
   if origin:env["HTTP_ORIGIN"]=origin
   out=app(env,lambda s,h:status.append(s))
   return status[0],json.loads(out[0])
  self.assertEqual(call({"scenario":"nominal","commands":["pickup"]})[0],"200 OK")
  self.assertEqual(call({"scenario":"fake","commands":[]})[0],"400 Bad Request")
  self.assertEqual(call({"scenario":"nominal","commands":[]},"https://evil.test")[0],"403 Forbidden")
if __name__=="__main__":unittest.main()
