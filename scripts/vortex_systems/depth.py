"""Compare two steady hydraulic runs at different vortex core depths."""
import csv
import json
import math
import sys
from pathlib import Path

from compare import evaluate

BULK_PA = 2.2e9


def reading(row):
    if row['mode'] not in ('turbine', 'recovery'):
        raise ValueError('Use a hydraulic mode only')
    if any(float(row.get(k, 0)) != 0 for k in ('heat_w', 'teg_w')):
        raise ValueError('Exclude thermal power')
    case = evaluate(row['mode'], dict(row, hot_c=20, cold_c=20, heat_w=0, teg_w=0))
    core, tap, pressure = (float(row[k]) for k in
                           ('core_depth_m', 'tap_depth_m', 'gauge_kpa'))
    if not (0 <= core <= 100 and 0 <= tap <= 100 and -90 <= pressure <= 1000):
        raise ValueError('Outside shallow-water model range')
    reference = 9.81 * tap
    pa = pressure * 1000
    return dict(case, core_depth_m=core, tap_depth_m=tap, gauge_kpa=pressure,
                still_water_kpa=reference, deviation_kpa=pressure-reference,
                compression_ppm=pa/BULK_PA*1e6,
                elastic_millijoules_per_litre=pa**2/(2*BULK_PA))


def compare_depth(rows):
    if len(rows) != 2:
        raise ValueError('Supply two steady averages')
    a, b = rows
    first, second = map(reading, rows)
    if first['core_depth_m'] >= second['core_depth_m']:
        raise ValueError('Put the shallower core first')
    if (a['mode'] != b['mode'] or
            any(float(a[k]) != float(b[k]) for k in ('flow_l_s', 'head_m')) or
            (float(a['pump_w']) > 0) != (float(b['pump_w']) > 0)):
        raise ValueError('Match flow, total head, turbine mode and supply type')
    delta = second['net_w'] - first['net_w']
    bound = sum(float(row['uncertainty_w']) for row in rows)
    if not all(map(math.isfinite, (delta, bound))):
        raise ValueError('Invalid power contrast')
    margin = max(abs(first["net_w"]), abs(second["net_w"]), bound) * 1e-14
    return dict(shallow=first, deep=second, delta_net_w=delta,
                worst_case_error_w=bound,
                result='gain' if delta > bound + margin else 'loss' if delta < -bound - margin else 'unresolved')


if __name__ == '__main__':
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('depth.csv')
    try:
        with path.open(newline='', encoding='utf-8-sig') as f:
            report = compare_depth(list(csv.DictReader(f)))
        print(json.dumps(dict(input=path.name, synthetic_example=path.resolve() ==
                              Path(__file__).with_name('depth.csv').resolve(), **report),
                         indent=2, allow_nan=False))
    except (ValueError, OSError, KeyError, TypeError, OverflowError, csv.Error) as error:
        sys.exit('Cannot compare depths: ' + str(error))
