"""Numerical sanity checks, not physical acceptance tests."""
from dataclasses import replace
import unittest
from experiments.gravity_wheel_g02_v16.dynamics import Parameters,simulate

class DynamicsTests(unittest.TestCase):
    def test_reference_case(self):
        r=simulate()
        self.assertTrue(r["reached_180"])
        self.assertGreater(r["final_omega_rad_s"],1.)
    def test_heavy_rotor_stalls_at_moderate_friction(self):
        p=replace(Parameters(),rotor_mass_g=77.,rotor_inertia_kg_m2=.077*.0315**2,axle_mu=.2)
        self.assertFalse(simulate(p)["reached_180"])
        self.assertTrue(160<simulate(p)["angle_deg"]<170)
    def test_time_step_sensitivity(self):
        p=replace(Parameters(),ball_mass_g=3.5,axle_mu=.2)
        a,b=simulate(p),simulate(replace(p,dt=p.dt/2))
        self.assertLess(abs(a["angle_deg"]-b["angle_deg"]),.5)
    def test_large_friction_stalls_initially(self):
        self.assertLess(simulate(replace(Parameters(),axle_mu=5.))["angle_deg"],5.01)
    def test_losses_nonnegative(self):
        r=simulate()
        self.assertGreaterEqual(r["axle_loss_mJ"],0)
        self.assertGreaterEqual(r["guard_loss_mJ"],0)

if __name__=="__main__":
    unittest.main()
