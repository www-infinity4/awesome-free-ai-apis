import csv
import unittest
from pathlib import Path
from compare import compare


class Checks(unittest.TestCase):
    def setUp(self):
        with Path(__file__).with_name('example.csv').open() as f:
            self.rows = list(csv.DictReader(f))

    def test_reference(self):
        report = compare(self.rows)
        self.assertAlmostEqual(report['combined_vs_turbine']['watts'], .55)
        self.assertEqual(report['interaction']['result'], 'unresolved')

    def test_drag(self):
        self.rows[3]['primary_w'] = 3
        self.assertEqual(compare(self.rows)['combined_vs_turbine']['result'], 'loss')

    def test_pump(self):
        for row in self.rows:
            row['pump_w'] = 18
        self.assertAlmostEqual(compare(self.rows)['cases']['combined']['net_w'], -12.75)

    def test_bad_inputs(self):
        for field, value in [('hot_c',20), ('flow_l_s',2), ('secondary_w',7),
                             ('teg_w',2), ('primary_w','nan'), ('uncertainty_w',-1),
                             ('pump_w',3), ('heat_w',31)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                rows = [r.copy() for r in self.rows]
                rows[3][field] = value
                compare(rows)

    def test_missing(self):
        with self.assertRaises(ValueError):
            compare(self.rows[:-1])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            compare(self.rows + self.rows[:1])


if __name__ == '__main__':
    unittest.main()
