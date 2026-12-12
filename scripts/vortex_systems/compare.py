"""Compare matched steady runs. Python 3.8+, no external dependencies."""
import csv
import json
import math
import sys
from pathlib import Path

MODES = ('turbine', 'recovery', 'thermal', 'combined')
FIELDS = ('head_m', 'flow_l_s', 'primary_w', 'secondary_w', 'heat_w',
          'hot_c', 'cold_c', 'teg_w', 'aux_w', 'pump_w', 'uncertainty_w')


def evaluate(mode, row):
    if mode not in MODES:
        raise ValueError('Unknown mode')
    x = {key: float(row[key]) for key in FIELDS}
    if not all(math.isfinite(v) and (v >= 0 if k not in ('hot_c', 'cold_c')
                                    else v > -273.15) for k, v in x.items()):
        raise ValueError('Invalid reading')
    hydro = 9.81 * x['head_m'] * x['flow_l_s']
    water_out = x['primary_w'] + x['secondary_w']
    if not 0 < hydro < math.inf or water_out > hydro:
        raise ValueError('Check flow, total head and water power balance')
    if mode in ('thermal', 'turbine') and x['secondary_w']:
        raise ValueError('Unexpected secondary output')
    if mode in ('recovery', 'turbine') and (x['teg_w'] or x['heat_w']):
        raise ValueError('Unexpected thermal branch')
    limit = x['heat_w'] * max(0, 1 - (x['cold_c'] + 273.15)/(x['hot_c'] + 273.15))
    if x['teg_w'] > limit:
        raise ValueError('Thermal output exceeds reversible limit')
    if x['pump_w'] and x['pump_w'] < hydro:
        raise ValueError('Closed-loop pump input below hydraulic power')
    net = water_out + x['teg_w'] - x['aux_w'] - x['pump_w']
    if not math.isfinite(net):
        raise ValueError('Invalid net power')
    return dict(hydraulic_w=hydro, water_electric_w=water_out,
                water_unconverted_w=hydro-water_out, net_w=net)


def compare(rows):
    cases = {}
    for row in rows:
        mode = row['mode']
        if mode in cases:
            raise ValueError('Use one steady average per mode')
        cases[mode] = evaluate(mode, row)
    if set(cases) != set(MODES):
        raise ValueError('All four modes required')
    by = {r['mode']: r for r in rows}
    for field in ('head_m', 'flow_l_s'):
        if len({float(r[field]) for r in rows}) != 1:
            raise ValueError('Use matched head and flow')
    if len({float(r['pump_w']) > 0 for r in rows}) != 1:
        raise ValueError('Do not mix pumped and gravity operation')
    for field in ('heat_w', 'hot_c', 'cold_c'):
        if float(by['thermal'][field]) != float(by['combined'][field]):
            raise ValueError('Match thermal conditions')
    b, r, t, c = [cases[m]['net_w'] for m in MODES]
    u = {m: float(by[m]['uncertainty_w']) for m in MODES}
    def contrast(delta, bound):
        if not all(map(math.isfinite, (delta, bound))):
            raise ValueError('Invalid contrast')
        return dict(watts=delta, worst_case_error_w=bound,
                    result='gain' if delta > bound else 'loss' if delta < -bound else 'unresolved')
    return dict(cases=cases,
                recovery_vs_turbine=contrast(r-b, u['recovery']+u['turbine']),
                thermal_vs_turbine=contrast(t-b, u['thermal']+u['turbine']),
                combined_vs_turbine=contrast(c-b, u['combined']+u['turbine']),
                interaction=contrast(c-r-t+b, sum(u.values())))


if __name__ == '__main__':
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('example.csv')
    try:
        with path.open(newline='', encoding='utf-8-sig') as f:
            result = compare(list(csv.DictReader(f)))
        print(json.dumps(dict(input=path.name, **result), indent=2, allow_nan=False))
    except (ValueError, OSError, KeyError, TypeError, OverflowError) as error:
        sys.exit('Cannot compare: ' + str(error))
