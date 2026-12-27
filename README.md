# 2 kW interleaved totem-pole PFC: from inductor design to a closed current loop

<img src="images/inductor.jpg" align="right" width="270" alt="Hand-wound boost inductor on a U46 core with 3D-printed bobbins, held together by a cable tie">

A bridgeless power-factor-correction stage with two interleaved legs. We designed and wound the two boost
inductors, measured the plant on the running converter, designed the current controller on that measurement and
closed the loop, first with DC and then with AC input.

Student project, one lab week at EnergyVille (KU Leuven), December 2026, team of four.

**Designed for** 230 V AC → 400 V DC, 2 kW, 120 kHz.<br>
**Tested at** about 90 V AC and roughly 260 W output. The voltage loop was not commissioned.

## Results

| | Value | How we know |
|---|---|---|
| Inductance per leg | 402 µH target, 26 turns on U46/40/28 (3C95) | calculated |
| | ≈ 390 µH, both inductors | LCR meter, noted by hand |
| Current loop | 2.4 kHz crossover, 62° phase margin | calculated from the measured plant |
| DC current step | 93 µs rise time, 8 % overshoot | measured |
| AC operation | sinusoidal current, 9° phase shift to the voltage (cos φ ≈ 0.99) | measured at 91 V rms |
| Interleaving | ripple of the two legs shifted by 180° | simulated and measured |

## 1. Inductor

20 % current ripple at the line peak gives 402 µH per leg. We compared two cores. The small U46 is enough: its
flux density at the saturation current is right at the limit of 0.8 · B_sat (328 mT), it needs only one winding layer
per bobbin, and the calculated loss is about 0.65 W.

The air gap was stacked tape. Tape is soft, so the inductance moved by about 100 µH depending on how hard the core
was pressed. A cable tie fixed the clamping force and with it the inductance.

→ [`inductor/`](inductor)

## 2. Plant and current controller

![Bode plot of the measured plant and the calculated loop gain](images/current_loop_bode.png)

A frequency sweep on the running converter shows what the controller has to deal with: an integrator (the inductor)
plus about 28 µs of delay from sampling, computation and PWM. The PI was tuned on this curve. The loop gain is
the measured plant multiplied by the controller. We have no sweep of the closed loop.

![Measured DC current step](images/dc_current_step.png)

The step is well damped. A linear model built from the sweep predicts a faster rise (62 µs, 10 % overshoot), so the
model gets the damping about right but not the speed.

## 3. AC operation

![Measured grid voltage and inductor currents](images/ac_current.png)

Both legs share the current equally. The kinks are at the zero crossings, where the slow leg changes over.

| | |
|---|---|
| ![Simulated ripple](images/interleaving_simulated.png) | ![Measured ripple](images/interleaving_measured.png) |

Simulation at full voltage, measurement at reduced voltage, so compare the 180° shift and not the amplitudes.

**Open point: current scaling.** The plots show the clamp output in volts. Reading 1 V as 1 A gives twice as much
input power as output power, and twice the current we asked for. Both point to about 0.5 A/V, but we did not verify it
in the lab. Details in [`measurements/`](measurements).

## 4. Firmware pre-study

Before the lab week the plan was a different, single-leg converter. For that one there is a separate control firmware
for a TI F280049C. **It passes a test on the PC but never ran on hardware, and it is not the firmware behind the
measurements above.** Those were made with firmware provided by the course, in which we set the calibration and the
controller gains.

→ [`firmware-prestudy/`](firmware-prestudy)

## Who did what

| | |
|---|---|
| **Laurenz Untiedt** | inductor design script, winding of one of the two inductors, firmware pre-study, evaluation and plots in this repository |
| **Team of four** | second inductor, air gap and inductance measurement, calibration, plant measurement, controller tuning, lab tests, PLECS runs |
| **Provided by the course** | converter board, lab firmware, PLECS base model, cores, litz wire and bobbins, design method |

The code in this repository was written with AI assistance. Course material, datasheets, the lab firmware and the
PLECS model are not included.
