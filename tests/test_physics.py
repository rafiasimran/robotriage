import unittest
from importlib.util import find_spec

from robotriage.physics import run_physics, MODEL_HASH

@unittest.skipUnless(find_spec('mujoco'), 'Optional physics dependency not installed')
class PhysicsTests(unittest.TestCase):
    def test_stationary_cart(self):
        e=run_physics(["wait"]*4)
        self.assertEqual(e["metrics"]["duration_s"],2)
        self.assertEqual(e["metrics"]["distance_m"],0)
        self.assertEqual(e["metrics"]["positive_mechanical_work_proxy_j"],0)
        self.assertEqual(e["model_sha256"],MODEL_HASH)

    def test_motion_contact_and_work(self):
        e=run_physics(["east"]*8)
        self.assertGreater(e["metrics"]["distance_m"],0.1)
        self.assertGreater(e["metrics"]["contact_substeps"],0)
        self.assertGreater(e["metrics"]["positive_mechanical_work_proxy_j"],0)
        self.assertLess(e["records"][-1]["position_m"][0],0.9)

    def test_reproducibility_and_schema(self):
        cmd=["north","east","east","wait"]
        a=run_physics(cmd);b=run_physics(cmd)
        self.assertEqual(a,b)
        self.assertEqual([r["t_s"] for r in a["records"]],[0.5,1,1.5,2])

    def test_bad_command_rejected(self):
        with self.assertRaises(ValueError):run_physics(["fly"])

if __name__=="__main__":unittest.main()
