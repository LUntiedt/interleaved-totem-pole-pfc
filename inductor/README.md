# Inductor design (calculated)

`inductor_design.py` sizes the boost inductor of one leg for two ripple targets and two cores. Every input is listed
at the top of the script. Full output: [`results.md`](results.md).

```
python3 inductor_design.py
```

1. Inductance from the ripple at the line peak, worst-case peak current over the line cycle
2. Turns from saturation: B ≤ 0.8 · B_sat(100 °C) at 1.2 × peak current
3. Air gap, then winding layers that fit on the bobbin
4. Core loss (Steinmetz over the line cycle), copper loss (DC + Dowell), temperature estimate

For 402 µH per leg:

| | E100 (R) | **U46/40/28 (3C95)** |
|---|---|---|
| Turns | 16 | **26 (13 + 13)** |
| Spacer per leg | 0.24 mm | **0.38 mm** |
| B at saturation current | 283 mT | **328 mT** (limit 328 mT) |
| Core + copper loss | 1.30 W | **0.65 W** |

**Built:** U46, 26 turns, tape spacer of about 0.4 mm, about 390 µH on the LCR meter.

**Limits**
- Fringing at the gap is not included, so the real spacer has to be thicker than calculated.
- B_sat and the loss exponents are partly read from datasheet graphs.
- The LCR meter uses a small signal. Saturation, losses and temperature rise were not measured.
