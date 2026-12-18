import unittest
from dataclasses import replace
from parts.whiteboard_marker_rack.design import Rack, build, checks


class RackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=Rack()
        cls.shape=build(cls.p)

    def test_default_geometry(self):
        self.assertEqual(len(list(self.p.centers())),12)
        self.assertTrue(all(checks(self.shape,self.p).values()))
        self.assertAlmostEqual(self.p.width,73.66)
        self.assertAlmostEqual(self.p.opening,21.42)
        self.assertGreater(self.p.shift(self.p.depth),0)
        # Keep the reinforced V3/V4 below ~52% of V1 solid volume.
        self.assertLess(self.shape.Volume(),140000.)

    def test_mikankawa_mounts(self):
        p=self.p
        self.assertAlmostEqual(p.screw_hole,6.6)
        self.assertEqual(p.magnet_diameter,43)
        self.assertGreater(p.magnet_spacing,130)
        self.assertLess(p.print_height,180)
        from parts.whiteboard_marker_rack.design import mounting_checks
        self.assertTrue(all(mounting_checks(self.shape,p).values()))

    def test_measured_dimensions_and_grid_are_independent(self):
        p=replace(self.p,marker_diameter=18.,marker_length=125.,cols=4,rows=3)
        self.assertEqual(len(list(p.centers())),12)
        self.assertAlmostEqual(p.opening,20.)
        self.assertLess(p.depth,self.p.depth)
        self.assertTrue(all(checks(build(p,label='WM01-TRIAL'),p).values()))

    def test_reject_invalid_params(self):
        for kwargs in ({'angle':-15},{'exposed':120},{'web':2},{'side_window_fraction':.99},{'rows':10},{'stud_length':10},{'washer_stack':6},{'mount_offset':5}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                replace(self.p,**kwargs)


if __name__=='__main__': unittest.main()
