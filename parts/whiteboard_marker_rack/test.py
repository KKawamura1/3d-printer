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
        self.assertAlmostEqual(self.p.width,75.4)
        self.assertGreater(self.p.shift(self.p.depth),0)
        # V1 STL volume ~269024 mm3. V2 must stay below 45% of that.
        self.assertLess(self.shape.Volume(),120000.)

    def test_measured_dimensions_and_grid_are_independent(self):
        p=replace(self.p,marker_diameter=18.,marker_length=125.,cols=4,rows=3)
        self.assertEqual(len(list(p.centers())),12)
        self.assertAlmostEqual(p.opening,20.)
        self.assertLess(p.depth,self.p.depth)
        self.assertTrue(all(checks(build(p,label='WM01-TRIAL'),p).values()))

    def test_reject_invalid_params(self):
        for kwargs in ({'angle':-15},{'exposed':120},{'web':2},{'side_window_fraction':.99},{'rows':10}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                replace(self.p,**kwargs)


if __name__=='__main__': unittest.main()
