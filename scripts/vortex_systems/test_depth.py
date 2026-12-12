import csv
import unittest
from pathlib import Path
from depth import compare_depth


class DepthTests(unittest.TestCase):
    def setUp(self):
        with Path(__file__).with_name('depth.csv').open() as f:
            self.rows = list(csv.DictReader(f))

    def test_matched(self):
        r = compare_depth(self.rows)
        self.assertAlmostEqual(r['delta_net_w'], .18)
        self.assertEqual(r['result'], 'gain')
        self.assertEqual(r['deep']['hydraulic_w'], r['shallow']['hydraulic_w'])

    def test_pressure_cannot_create_power(self):
        self.rows[1].update(gauge_kpa=9.81, tap_depth_m=1, secondary_w=.9)
        r = compare_depth(self.rows)
        self.assertEqual(r['result'], 'unresolved')
        self.assertAlmostEqual(r['deep']['elastic_millijoules_per_litre'], .02187184, places=6)
        self.assertAlmostEqual(r['deep']['deviation_kpa'], 0)
        self.rows[1]['gauge_kpa'] = -1
        self.assertEqual(r['delta_net_w'], compare_depth(self.rows)['delta_net_w'])

    def test_parasitic_loss(self):
        self.rows[1]['aux_w'] = 1
        self.assertEqual(compare_depth(self.rows)['result'], 'loss')

    def test_reject(self):
        for k, v in [('head_m', 2), ('flow_l_s', 2), ('core_depth_m', .1),
                     ('pump_w', 15), ('primary_w', 10), ('heat_w', 3),
                     ('tap_depth_m', -1), ('gauge_kpa', 'nan')]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                compare_depth([self.rows[0], dict(self.rows[1], **{k: v})])
