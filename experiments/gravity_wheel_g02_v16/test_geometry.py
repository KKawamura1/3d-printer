"""V16D CAD geometry gate. A green historical test suite is not evidence for this model."""
import unittest
from experiments.gravity_wheel_g02_v16 import design as gw

class V16GeometryTests(unittest.TestCase):
    def test_static_geometry(self):
        checks = gw.checks()
        failed = [name for name, ok in checks.items() if not ok]
        self.assertFalse(failed, "V16D failed geometry checks: " + ", ".join(failed))

    def test_lightweight_regression(self):
        import cadquery as cq
        import math
        original=gw.rotor_halves(lightweight=False)
        light=gw.rotor_halves()
        self.assertLess(sum(s.Volume() for s in light),
                        .70*sum(s.Volume() for s in original))
        def inertia(parts):
            return sum(cq.Shape.matrixOfInertia(s)[1][1]
                       +s.Volume()*(s.Center().x**2+s.Center().z**2)
                       for s in parts)
        self.assertLess(inertia(light),.65*inertia(original))
        # Preserve material supporting the ball in the gravity plane on
        # both sides of the rotor; compare actual CAD, not just bore inputs.
        for x in (-35.5,35.5):
            band=gw.box(43.,8.,52.,x,0,0)
            for before,after in zip(original,light):
                bv=before.intersect(band).Volume()
                av=after.intersect(band).Volume()
                self.assertAlmostEqual(bv,av,delta=.1)
        # Nominal diagonal wall is not thinner than the standard minimum;
        # side windows remain smaller than the sphere, with bed-face rails.
        self.assertGreaterEqual((gw.HALF_WIDTH+gw.CORNER_FLAT)/math.sqrt(2)
                                -gw.radius_at(20.),1.6)
        self.assertGreaterEqual(gw.CORNER_FLAT-gw.WINDOW_R,2.)
        self.assertLess(2*gw.WINDOW_R,gw.BALL_TRACK.ball_diameter)
        for x,z in gw.HUB_RELIEF_POINTS:
            self.assertGreaterEqual(math.hypot(x,z)-gw.HUB_RELIEF_R-gw.BORE_R,1.6)
            for jx,jz in gw.JOIN:
                self.assertGreaterEqual(math.hypot(x-jx,z-jz)-gw.HUB_RELIEF_R-gw.JOIN_HOLE_R,1.6)

if __name__ == "__main__":
    unittest.main()
