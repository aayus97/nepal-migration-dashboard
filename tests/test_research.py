import unittest
import numpy as np
from dashboard_gold import load_gold
from research.districts import Y, X, LIT, fit, prepare, analyze


class ResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = prepare(load_gold()[0])

    def test_wrong_denominator_rejected(self):
        altered = self.d.copy()
        altered.loc[0, "population_5plus"] = altered.loc[0, "population"]
        with self.assertRaisesRegex(ValueError, "literacy_pct"):
            prepare(altered)

    def test_simple_slope_and_hc3_by_deletion(self):
        d = self.d
        model, residual, leverage = fit(d, [LIT])
        def slope(rows):
            return rows[Y].cov(rows[LIT]) / rows[LIT].var()
        self.assertAlmostEqual(model.slope[LIT], slope(d))
        self.assertAlmostEqual(leverage.sum(), 2)
        self.assertAlmostEqual(residual.sum(), 0)
        changes = [slope(d.drop(i)) - slope(d) for i in d.index]
        self.assertAlmostEqual(np.linalg.norm(changes), model.hc3_se[LIT])

    def test_province_intercepts_equal_within_group_centering(self):
        d = self.d
        centered = d[[Y, *X]] - d.groupby("province")[[Y, *X]].transform("mean")
        coefficients = np.linalg.lstsq(centered[X], centered[Y], rcond=None)[0]
        np.testing.assert_allclose(coefficients, fit(d, X, True)[0].slope)

    def test_omission_checks_and_rank_correlation(self):
        r = analyze(self.d)
        self.assertEqual(r["omissions"].groupby("omit").size().to_dict(), {"district":77,"province":7})
        ranks = self.d[[Y,*X]].rank()
        np.testing.assert_allclose(r["correlations"].spearman, ranks.corr()[Y].loc[X])
