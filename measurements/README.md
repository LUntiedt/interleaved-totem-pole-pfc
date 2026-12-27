# Measurements (team)

`analysis.py` reads `data/` and produces the measured figures and numbers of the main README.

```
pip install -r requirements.txt
python3 analysis.py
```

| File in `data/` | Content |
|---|---|
| `lab1_sfra_plant.csv` | frequency sweep duty → inductor current, per unit, DC input |
| `lab2_dc_current_step.csv` | closed loop, DC input, current step |
| `lab3_interleaving.csv` | both inductor currents at 50 MS/s, AC input |
| `lab3_ac_steady_state.csv` | AC operation, grid voltage and both currents |
| `lab3_reference_step.csv` | current reference 0.5 → 1.5 A peak per leg |
| `lab3_load_step.csv` | load 400 → 250 Ω, bus voltage not controlled |

The oscilloscope files were converted to CSV without filtering. Current channels are the clamp output in volts.

## Current scaling is unconfirmed

If 1 V at the clamp output were 1 A:

| Check | Expected | At 1 A/V | Ratio |
|---|---|---|---|
| Power, 400 Ω load | 262 W (V_bus²/R) | 547 W | 2.1 |
| Power, 250 Ω load | 270 W (V_bus²/R) | 547 W | 2.0 |
| Current, 0.5 A reference | 0.5 A | 0.98 A | 2.0 |
| Current, 1.5 A reference | 1.5 A | 2.93 A | 2.0 |

Losses are neglected and the load values are the nominal ones. Both checks suggest about 0.5 A/V for the AC tests.
The ripple amplitude does not settle it, so the plots stay in volts.

## Other things to know

- **Loop gain:** 2.4 kHz and 62° are the measured plant times the calculated PI (Kp 0.993, Ki 0.0131 at 120 kHz).
- **DC step:** a second gain set (Kp 1.2, Ki 0.012) was also tried, and the capture does not record which one was active.
  The linear model gives 62 µs / 10 % for the first and 48 µs / 12 % for the second. Measured: 93 µs / 8 %.
- **Plant gain:** the sweep gives V_bus/L ≈ 460 kV/H, i.e. about 180 V bus voltage with 390 µH. The bus voltage was
  not logged, so this is not an independent check of the inductance.
- **Reference step:** the lab firmware ramps the reference (20 A/s by default). The capture therefore shows
  the ramp, not the speed of the current loop.
- **Bus voltage:** it drops by about 65 V in the load step because the voltage loop was not running.
