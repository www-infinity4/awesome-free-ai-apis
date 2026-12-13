# Vortex Energy Bench
A Termux-ready comparison of a single turbine against two stages sharing one stream. This is a simple accounting model, not a fluid simulation or proof that a deeper vortex improves output.

## Run
Unzip, open the extracted Vortex-Energy-Bench folder in Termux, and run:
```sh
python vortex.py example.csv
python -m unittest -v
```
No external packages, account or network required. The CSV is hypothetical. Make a copy for your own measurements.

## Hardware concept: measure first, then recover what would otherwise be lost
- A: Water inlet → single loaded runner → outlet. Record input and electrical output.
- B: Same inlet and outlet stations → vortex runner → optional downstream recovery → outlet. Log each generator's output separately. Hold the upstream-to-downstream head and flow the same for the A/B design comparison; if you cannot, report the actual input and compare efficiencies as well as absolute watts. A second stage can change the first stage's flow and efficiency.
- Compare shallow and deeper vortex geometry as separate B runs. Repeat trials in alternating order after steady flow is established. Compare net output, including pump and controller wall power if used. Prefer an ambient-pressure flow setup and isolate electrical metering from water. This is a measurement plan, not a construction drawing.

## What to record
Write down run ID, geometry/depth, flow (L/s), gross head between the same upstream and downstream stations (m), estimated non-stage losses (m), electrical watts by stage under load, auxiliary watts, and uncertainty. Where measured head or efficiency is uncertain, record it as unknown rather than guessing. For ordinary open reservoirs, head is mainly the difference in their water-surface elevations, not the water depth at the bottom of the basin. For other boundaries use the difference in total head, including pressure and velocity where applicable.

Use head drops across nonoverlapping stages. A stage can recover pressure, elevation, or velocity energy, but these are parts of the same hydraulic budget. A deeper vortex can change how the head is distributed and how much energy the machine recovers; water depth or pressure is not an independent energy supply to add to the same drop. A closed-loop pump is an input, not a second source of net output. The calculator assumes the same flow goes through both stages and does not model parallel branches, recirculation, or vortex geometry. Efficiencies represent loaded water-to-wire performance. Where direct electrical watt readings exist, use those as the actual result; use the calculator to check physical plausibility.

`other_loss_m` is loss outside the modeled stage drops; don't count the same loss both here and in a stage's efficiency. Put any unallocated head down as unrecovered, not as an extra generator. Use zero head and zero efficiency for an unused stage. Net means total electrical output minus measured auxiliary electrical input. Decide the two-stage layout is better only if repeated net improvement exceeds measurement uncertainty.

## Basis
- [U.S. Department of Energy, A Guide to Microhydropower](https://www.nrel.gov/docs/fy01osti/29065.pdf)
- [California Energy Commission, In-Conduit Hydropower Implementation Guidebook](https://www.energy.ca.gov/sites/default/files/2021-05/CEC-500-2020-030.pdf)

This calculator is the lightweight planning companion. Use the parent Vortex AI tools for actual matched-flow and depth measurements.
