"""V16A CAD geometry gate. A green historical test suite is not evidence for this model."""
import unittest
from experiments.gravity_wheel_g02_v16 import design as gw

class V16GeometryTests(unittest.TestCase):
    def test_static_geometry(self):
        checks = gw.checks()
        failed = [name for name, ok in checks.items() if not ok]
        self.assertFalse(failed, "V16A failed geometry checks: " + ", ".join(failed))

if __name__ == "__main__":
    unittest.main()
