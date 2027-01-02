import unittest
import numpy as np
from research.econometrics import inputs, weights, estimate, profile, impacts, spatial_se
from research.districts import fit, X, Y


class EconometricsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d, design, a, _, _ = inputs()
        cls.x, cls.y, cls.w = design.values, cls.d[Y].values, weights(a)

    def test_zero_dependence_recovers_ols(self):
        base,e,h = fit(self.d,X,True)
        for kind in ["SEM","SAR"]:
            _,b,u = profile(0,self.x,self.y,self.w,kind)
            np.testing.assert_allclose(b[:3],base.slope)
            np.testing.assert_allclose(e,u,atol=1e-9)
        np.testing.assert_allclose(spatial_se(self.x,e,h,None,0)[:3],base.hc3_se)

    def test_likelihood_and_curvature(self):
        for kind in ["SEM","SAR"]:
            m = estimate(self.x,self.y,self.w,kind)
            t=m["theta"]
            self.assertGreater(m["ll"],profile(0,self.x,self.y,self.w,kind)[0])
            # Independent finite difference check of the profile curvature.
            step=1e-4
            left,right = [profile(t+v,self.x,self.y,self.w,kind)[0] for v in (-step,step)]
            self.assertAlmostEqual((right-left)/(2*step),0,delta=.0001)
            self.assertAlmostEqual(step**2/(2*m["ll"]-left-right),m["cov"][-1,-1],delta=1e-6)

    def test_sar_response(self):
        m=estimate(self.x,self.y,self.w,"SAR")
        np.testing.assert_allclose(m["fitted"],self.x@m["beta"]+m["theta"]*self.w@m["fitted"])
        for j in range(3):
            (direct,indirect,total),se=impacts(m,self.w,"SAR",j)
            self.assertAlmostEqual(direct+indirect,total)
            self.assertAlmostEqual(total,m["beta"][j]/(1-m["theta"]))
            self.assertTrue((se>0).all())

    def test_sem_innovation(self):
        m=estimate(self.x,self.y,self.w,"SEM")
        u=self.y-self.x@m["beta"]
        np.testing.assert_allclose(u-m["theta"]*self.w@u,m["innovation"],atol=1e-9)
        with self.assertRaises(ValueError):
            profile(1,self.x,self.y,self.w,"SAR")
