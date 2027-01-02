import unittest
import numpy as np
import pandas as pd

from research.cross_validation import (inputs, weights, folds, predict, spatial_fit,
                                       score, X, Y, BUFFER, REGION, RANDOM)


class ValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d,_,cls.a,_,_ = inputs()
        cls.w = weights(cls.a)
        cls.x = np.column_stack([np.ones(len(cls.d)),cls.d[X].values])
        cls.y = cls.d[Y].values

    def test_no_overlap_and_full_coverage(self):
        split = {}
        for scheme,r,place,train,test in folds(self.d,self.a):
            self.assertEqual(len(np.intersect1d(train,test)),0)
            split.setdefault((scheme,r),[]).extend(test.tolist())
            if scheme!=RANDOM:
                self.assertEqual(set(self.d.province.iloc[test]),{place})
                self.assertNotIn(place,set(self.d.province.iloc[train]))
            if scheme==BUFFER:
                self.assertFalse(self.a[np.ix_(train,test)].any())
            else:
                self.assertEqual(len(train)+len(test),77)
        for indices in split.values():
            self.assertEqual(sorted(indices),list(range(77)))

    def test_hidden_values_never_enter_predictions(self):
        _,_,_,train,test = next(s for s in folds(self.d,self.a) if s[0]==BUFFER)
        censored = self.y.copy()
        censored[np.setdiff1d(np.arange(len(self.y)),train)] = np.nan
        original = predict(self.x,self.y[train],train,test,self.w)
        hidden = predict(self.x,censored[train],train,test,self.w)
        for m in original:
            np.testing.assert_allclose(original[m][0],hidden[m][0])
        with self.assertRaises(ValueError):
            predict(self.x,self.y[train],train,train[:1],self.w)

    def test_against_independent_gaussian_conditioning(self):
        _,_,_,train,test = next(s for s in folds(self.d,self.a) if s[0]==BUFFER)
        y = self.y[train]
        for kind in ["SEM","SAR"]:
            t,b,missing,means = spatial_fit(self.x,y,train,self.w,kind)
            def check(v):
                s = np.linalg.inv(np.eye(len(self.y))-v*self.w)
                cov = s@s.T
                design = s@self.x if kind=="SAR" else self.x
                observed = design[train]
                precision = np.linalg.inv(cov[np.ix_(train,train)])
                beta = np.linalg.solve(observed.T@precision@observed,observed.T@precision@y)
                u = y-observed@beta
                pred = design[missing]@beta+cov[np.ix_(missing,train)]@precision@u
                ll = np.linalg.slogdet(precision)[1] - len(y)*np.log(u@precision@u)
                return ll,beta,pred
            ll,beta,pred = check(t)
            np.testing.assert_allclose(b,beta,atol=1e-8)
            np.testing.assert_allclose(means,pred,atol=1e-8)
            self.assertGreater(ll,check(t+.001)[0])
            self.assertGreater(ll,check(t-.001)[0])

    def test_metrics(self):
        rows=pd.DataFrame(dict(model=["test"]*2,observed=[4.,10.],predicted=[1.,14.]))
        result=score(rows,["model"]).iloc[0]
        self.assertEqual(result.mae,3.5)
        self.assertEqual(result.bias,.5)
        self.assertAlmostEqual(result.rmse,np.sqrt(12.5))
