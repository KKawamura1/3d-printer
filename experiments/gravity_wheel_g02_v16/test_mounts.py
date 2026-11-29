"""Fixed assembly prototype checks, independent of the proven rotor geometry."""
import unittest
from experiments.gravity_wheel_g02_v16 import mounts

class MountTests(unittest.TestCase):
    def test_fixed_structure(self):
        results=mounts.checks()
        failures=[name for name,ok in results.items() if not ok]
        self.assertFalse(failures,"V16E fixture checks failed: "+", ".join(failures))

if __name__=="__main__":
    unittest.main()
