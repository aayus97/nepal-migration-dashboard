import unittest
from itertools import permutations
import numpy as np
from dashboard_gold import load_gold
from nepal_geo_data import get_geojson
from research.districts import prepare, Y
from research.spatial import graph, weights, moran, boundaries, holm, analyze


class SpatialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = prepare(load_gold()[0])
        cls.rings = boundaries(cls.d, get_geojson())
        cls.a, cls.q = graph(cls.rings)

    def test_geography(self):
        self.assertEqual(self.a.sum(), 378)
        np.testing.assert_array_equal(self.a, self.q)
        np.testing.assert_allclose(weights(self.a).sum(1), 1)
        idx = self.d.index[self.d.district_code==51][0]
        self.assertEqual(set(self.d.district_code[self.a[idx]>0]), {49,50,52,54,55,56})
        wrong = self.d.copy()
        wrong.loc[0,'province_code'] = -1
        with self.assertRaises(ValueError):
            boundaries(wrong, get_geojson())

    def test_corner_contact(self):
        def square(x,y):
            return [[(x,y),(x+1,y),(x+1,y+1),(x,y+1),(x,y)]]
        a,q = graph([square(0,0),square(1,0),square(1,1)])
        self.assertEqual(a[0,2],0)
        self.assertEqual(q[0,2],1)
        with self.assertRaises(ValueError):
            weights(np.zeros((3,3)))

    def test_formula_and_exact_permutation_mean(self):
        w = weights(np.array([[0,1,0],[1,0,1],[0,1,0]]))
        self.assertAlmostEqual(moran([1,3,1],w),-1)
        self.assertAlmostEqual(moran(list(permutations([1,2,4])),w).mean(),-.5)
        with self.assertRaises(ValueError):
            moran([2,2,2],w)
        np.testing.assert_allclose(holm(np.array([.01,.04,.003])),[.02,.04,.009])

    def test_local_mean_equals_global_and_scatter_slope(self):
        t,_,g,_ = analyze(self.d,self.rings,draws=99,local_draws=99)
        slope = np.polyfit(t.z,t.lag_z,1)[0]
        self.assertAlmostEqual(t.local_i.mean(),g.moran_i[0])
        self.assertAlmostEqual(slope,g.moran_i[0])
        self.assertAlmostEqual(moran(self.d[Y]+10,weights(self.a)),slope)
        self.assertTrue(t.p_holm.ge(t.p_local).all())
