# Vortex AI · Combined energy experiment

Can a second hydraulic stage and a separate waste-heat generator improve usable electrical output together? This is an unbuilt bench concept. All readings in example.csv are synthetic.

Run `python compare.py` for the example, `python compare.py readings.csv` for a matched experiment and `python test_compare.py` for checks. Python 3.8+ needs no extra packages.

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
