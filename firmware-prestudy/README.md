# Firmware pre-study (PC-tested only)

Control firmware for **one** leg of a totem-pole PFC on a TI F280049C, written for the converter originally planned
(TI reference design TIDA-01604: 2.2 kW, 100 kHz, 126 µH). The project then moved to the two-leg converter, so this
code **never ran on hardware** and is unrelated to the lab measurements in this repository.

| File | Content |
|---|---|
| `src/control.c` | current PI with duty feed-forward, voltage PI with 100 Hz notch, soft start after each zero crossing |
| `src/hw.c` | PWM with dead time, ADC timing, over-current and over-voltage trips in hardware (CMPSS) |
| `src/main.c` | 100 kHz interrupt and state machine: idle, precharge, relay, run, fault |
| `src/config.h` | all parameters with their source |
| `test/test_control.c` | runs `control.c` against an averaged model of the power stage |

```
make test
```

Simulated result at 230 V and 2.2 kW with both loops closed: 399.5 V bus, power factor 0.999, no trip. The model has
no switching ripple and no losses.

Building for the controller also needs TI's driverlib and device files, which are not included. Pin polarities and
dead time were taken from documents or assumed, not checked on a scope.
