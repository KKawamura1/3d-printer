import unittest
from dataclasses import fields
from parts.whiteboard_marker_rack.design import Rack, build, checks
from parts.whiteboard_marker_rack_20.design import DEFAULT


class Rack20Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = DEFAULT
        cls.shape = build(cls.p, label='WM02-V1')

    def test_twenty_slots_fit_a1_mini(self):
        self.assertEqual(len(list(self.p.centers())), 20)
        self.assertEqual((self.p.cols, self.p.rows), (5, 4))
        self.assertTrue(all(checks(self.shape, self.p).values()))
        self.assertAlmostEqual(self.p.width, 121.7)
        self.assertLess(self.p.print_height, 180)

    def test_only_grid_differs_from_wm01_v4(self):
        base = Rack()
        diff = {f.name for f in fields(Rack) if getattr(base, f.name) != getattr(self.p, f.name)}
        self.assertEqual(diff, {'cols'})
        self.assertAlmostEqual(self.p.opening, base.opening)
        self.assertAlmostEqual(self.p.magnet_spacing, base.magnet_spacing)

    def test_tall_20_slot_grid_rejected(self):
        from dataclasses import replace
        with self.assertRaises(ValueError):
            replace(self.p, cols=4, rows=5)


if __name__ == '__main__': unittest.main()
