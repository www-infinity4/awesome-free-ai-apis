import unittest
from vortex import trial, watts

class TrialTests(unittest.TestCase):
    def test_water_input(self):
        self.assertAlmostEqual(watts(10, 1.2), 117.6798)
    def test_overallocation_rejected(self):
        with self.assertRaisesRegex(ValueError, 'exceed'):
            trial(10, 1.2, .2, 0, [(.7,.6),(.4,.7)])
    def test_aux_can_make_net_negative(self):
        self.assertEqual(trial(0, 1, 0, 3, [(1,.8)])[2], -3)
    def test_chain_fits_budget_and_can_improve_recovery(self):
        _, _, a = trial(10, 1.2, .15, 1, [(1.05,.55)])
        water, b_gross, b = trial(10, 1.2, .20, 2, [(.65,.6),(.35,.65)])
        self.assertLessEqual(b_gross, water)
        self.assertGreater(b,a)
    def test_invalid_efficiency(self):
        with self.assertRaises(ValueError):
            trial(5, 1, 0, 0, [(1,1.1)])
