# Vortex AI · Combined energy experiment

Can a second hydraulic stage and a separate waste-heat generator improve usable electrical output together? This is an unbuilt bench concept. All readings in example.csv are synthetic.

Run `python compare.py` for the example, `python compare.py readings.csv` for a matched experiment and `python test_compare.py` for checks. Python 3.8+ needs no extra packages.

## Quick Termux estimate

Use [Vortex Energy Bench](energy_bench/README.md) to compare a single runner
and two stages from assumed efficiencies and shared head. No dependencies
beyond Python. Use the measurement tools below for physical results.

## Hardware layout

```mermaid
flowchart TD
  H[Open header tank] --> F[Flow measurement]
  F --> V[Vortex basin and primary rotor]
  V --> B{Outlet selector}
  B --> R[Secondary rotor]
  B --> D[Bypass]
  R --> W[Open tail tank]
  D --> W
  V --> G[Primary DC generator]
  R --> S[Secondary DC generator]
  T[Independent warm surface] --> E[Thermoelectric module]
  E --> C[Passive cold plate]
  G --> M[Metered loads]
  S --> M
  E --> M
  M --> L[Data logger]
```

Use an open gravity feed, a transparent basin with tangential inlet, and an unrestricted overflow to the catch tank. Compare an outlet insert carrying the small second rotor with a plain bypass insert. Measure the primary again each time. Added resistance can erase the recovered output. A second rotor uses remaining flow energy. Static pressure at the bottom of a deep well alone supplies no sustained power.

Use separate low-voltage generators, individually metered resistive loads, and a thermoelectric generator (TEG) clamped between an existing warm surface and a passive heat sink. Keep electronics dry, guard rotors and use isolated battery-powered instrumentation. No pressure vessel, mains connection or direct paralleling of generator outputs is needed. This layout sums simultaneous electrical loads. A shared converter would need its own measured loss.

## Measurement plan

| CSV field | Instrument and interpretation |
|---|---|
| head_m | Difference between open header and tail water levels in metres, both surfaces nearly stationary |
| flow_l_s | Timed collection in litres divided by seconds, or calibrated flowmeter |
| primary_w, secondary_w, teg_w | Separate DC wattmeters after each converter, average simultaneous voltage times current under load |
| heat_w | Independent heat flow into TEG from a calibrated heat flux sensor integrated over contact area, zero when removed |
| hot_c, cold_c | Contact probes at TEG faces in Celsius |
| aux_w | Controls, logger, active cooling and other operating inputs, counted once |
| pump_w | Zero for gravity feed. For a fully recirculating trial measure total pump electrical input |
| uncertainty_w | Conservative absolute net watt error per run, including meter error, drift and repeatability |

1. Record four configurations in varied order. Use the primary in every run. Enable the outlet rotor for recovery, the TEG for thermal and both for combined. Hold primary load settings fixed. Keep the same independent heat source available even when the TEG is absent.
2. Allow thermal and hydraulic readings to settle. Average synchronized samples over equal intervals. Repeat at least three times per configuration. Record scatter and calibration limits. Exclude intervals with changing stored energy.
3. Enter one representative average per mode using the example header. The software requires equal head and flow and equal active thermal conditions. Use matched setpoints only when deviations fall within documented uncertainty. Otherwise rerun or analyze the differing operating points separately.
4. Count any dedicated heater in auxiliary input. A finite warm reservoir discharges over time. This comparison reports electrical export and does not establish whole-system efficiency. The heat source must be independent of the water budget. Closed-loop pumping and gravity-fed trials are separate experiments.

## Reading the result

Hydraulic input in watts is 9.81 × head_m × flow_l_s. The two water generators share that ceiling. The TEG is bounded by heat input times the Carnot limit using kelvins. These ceilings catch impossible readings but do not predict attainable performance.

Net watts equal the three electrical outputs less auxiliaries and pump input. Interaction equals combined − recovery − thermal + turbine. It measures how much the observed change differs from simply adding the two separate gains. The program sums absolute error bounds. A result inside the bound is unresolved. This is an engineering check, not a statistical significance test.

The example gives 4.70 W baseline and 5.25 W combined. Of the 0.55 W increase, 0.35 W comes from recovery alone and 0.18 W from thermal alone. Shared auxiliary savings account for the remaining 0.02 W, below the 0.20 W interaction error bound. Never add the static compression estimate from vortex_ai.py to these steady watts.

[DOE hydropower handbook](https://www1.eere.energy.gov/water/pdfs/doewater-10107-vol.1-pt1.pdf) · [DOE thermoelectric example](https://www.energy.gov/science/bes/articles/generating-light-darkness)

## Does a deeper vortex recover more power?

Run `python depth.py` for a synthetic example or `python depth.py my_pair.csv`
for your own measurements. Run `python -m unittest discover` here for both suites.
The [Continuity Doctor](https://github.com/www-infinity4/QuantaPhi/tree/main/continuity)
offers the same comparison in the browser.

Use depth.csv as the column template. Enter the shallower run first. Use the
same hydraulic mode, supply type, total head, flow, load setting and water
temperature. Compare steady averages. Alternate shallow and deep runs to
expose drift. Record each pair separately. Estimate a conservative absolute
error in net watts per run including drift and instrument uncertainty.
The two error bounds add. A change inside that bound is unresolved.
A gain identifies a better operating point. It cannot establish compression
as the cause. Repeat with the same geometry where feasible and document
any changes in inlet, outlet, rotor speed or load.

| Reading | Meaning |
|---|---|
| core_depth_m | Vertical drop from the outer free surface to the tip of the air core |
| tap_depth_m | Depth of a submerged pressure tap below the same outer level. Keep radial position fixed and record any change in tap elevation |
| gauge_kpa | Local static pressure relative to atmosphere at that tap. Use a reading independent of the core depth |
| head_m | Total head available between the two nearly still open reservoirs. Do not add basin or core depth |
| primary_w, secondary_w | Simultaneous electrical outputs. Use zero secondary power in turbine-only mode |
| pump_w, aux_w | Entire recirculation pump input, if present, and all other electrical costs |

For fresh water the still-water reference is 9.81 kPa per metre. A rotating
flow can depart from that reference. For a small pressure change p in Pa
from atmospheric pressure, estimated fractional compression is p/K and
elastic energy density is p²/(2K), using K ≈ 2.2 GPa. One J/m³ equals one
mJ/L. Negative gauge pressure indicates expansion relative to the reference.
These estimates describe a parcel of liquid water without entrained air.
They do not represent a continuous power supply. The model accepts depths
0–100 m and gauge readings −90 to 1000 kPa as numerical limits only.

At 1 m total head and 1 L/s, hydraulic input remains 9.81 W for both
example runs. Net output rises from 5.05 to 5.23 W because the secondary
stage gains 0.30 W while the primary loses 0.10 W and overhead rises 0.02 W.
This is a synthetic accounting example. No physical result is claimed.

- [Harvard water bulk modulus demonstration](https://sciencedemonstrations.fas.harvard.edu/presentations/incompressibility-water)
- [Hydraulic design of gravitational vortex turbines](https://www.jstage.jst.go.jp/article/ijfms/18/1/18_58/_article/-char/en)
