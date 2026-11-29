"""Static regression for print-decomposition candidates (not a slicing gate)."""
import unittest
from experiments.gravity_wheel_g02_v16 import print_split as p

class PrintSplitTests(unittest.TestCase):
    def test_split_preserves_interfaces(self):
        failures=[name for name,ok in p.checks().items() if not ok]
        self.assertFalse(failures,"V16F print split: "+", ".join(failures))

if __name__=="__main__":
    unittest.main()
