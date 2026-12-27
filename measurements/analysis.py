"""Evaluate the lab data in data/ and draw the figures of the README.

Run:  python3 analysis.py        (numpy, matplotlib)
Out:  ../images/*.png and a summary on the console

data/ holds the oscilloscope captures converted to CSV and the plant columns
of the SFRA export. Clamp channels are in volts at the scope: the A/V scaling
of the current clamps was not confirmed, see README.md in this folder.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "images"

F_ISR = 120e3               # current controller rate = switching frequency [Hz]
F_GRID = 50.0
I_FULL_SCALE = 30.303       # per-unit base of the current in the lab firmware [A]
L_MEASURED = 390e-6         # LCR meter reading [H]
PI_SETS = [(0.993455, 0.01309), (1.2, 0.012)]   # (Kp, Ki) tried in the lab
LOADS = (400.0, 250.0)      # load resistor before / after the load step [ohm]

BLUE, ORANGE, INK, GREY, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": GREY,
    "xtick.color": GREY, "ytick.color": GREY, "text.color": INK,
    "axes.grid": True, "grid.color": GRID, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titlelocation": "left",
    "axes.titlesize": 11, "axes.titleweight": "bold", "savefig.dpi": 160,
    "figure.constrained_layout.use": True,
})


def load(name):
    return np.genfromtxt(HERE / "data" / name, delimiter=",", names=True)


def moving_average(x, n):
    return np.convolve(x, np.ones(n) / n, mode="same")


def fundamental(t_s, x):
    """Complex 50 Hz phasor (peak value) over whole grid periods."""
    return 2 * np.mean((x - x.mean()) * np.exp(-2j * np.pi * F_GRID * t_s))


# ---------------------------------------------------------------------------
# Lab 1: measured plant duty -> iL. Loop gain = measured plant x PI (calculated)
# ---------------------------------------------------------------------------
def pi_controller(f, kp, ki):
    """Series-form digital PI of the lab firmware: u = Kp (e + Ki sum e)."""
    z = np.exp(2j * np.pi * f / F_ISR)
    return kp * (1 + ki / (1 - 1 / z))


def margins(f, loop):
    mag = 20 * np.log10(np.abs(loop))
    phase = np.degrees(np.unwrap(np.angle(loop)))
    phase -= 360 * np.ceil(phase[len(f) // 2] / 360)      # branch in (-360, 0]
    k = np.where((mag[:-1] >= 0) & (mag[1:] < 0))[0][0]
    w = mag[k] / (mag[k] - mag[k + 1])
    fc = f[k] * (f[k + 1] / f[k]) ** w
    return fc, 180 + phase[k] + w * (phase[k + 1] - phase[k]), mag, phase


def lab1():
    d = load("lab1_sfra_plant.csv")
    f = d["freq_Hz"]
    # More duty means less current in this firmware (duty = synchronous FET),
    # so the plant is negative. The sign is removed here.
    plant = -10 ** (d["plant_mag_dB"] / 20) * np.exp(1j * np.radians(d["plant_phase_deg"]))
    for kp, ki in PI_SETS:
        fc, pm, _, _ = margins(f, plant * pi_controller(f, kp, ki))
        print(f"Lab 1  Kp {kp}, Ki {ki}: f_c = {fc:.0f} Hz, PM = {pm:.0f} deg (calculated from measured plant)")

    fc, pm, mag, phase = margins(f, plant * pi_controller(f, *PI_SETS[0]))
    _, _, pmag, pphase = margins(f, plant)

    band = (f > 800) & (f < 2500)
    k_int = np.mean(np.abs(plant[band]) * 2 * np.pi * f[band])       # iL_pu/duty = k_int / s
    print(f"Lab 1  V_bus/L = {k_int * I_FULL_SCALE / 1e3:.0f} kV/H -> V_bus = "
          f"{k_int * I_FULL_SCALE * L_MEASURED:.0f} V with L = 390 uH (V_bus was not logged)")
    band = (f > 1500) & (f < 6000)
    delay = -np.sum(f[band] * (pphase[band] + 90)) / np.sum(f[band] ** 2) / 360
    print(f"Lab 1  loop delay from the phase: {delay * 1e6:.0f} us")

    fig, (a, b) = plt.subplots(2, 1, figsize=(6.6, 5.2), sharex=True)
    for ax, p, l in ((a, pmag, mag), (b, pphase, phase)):
        ax.semilogx(f, p, color=BLUE, lw=2, label="plant duty → $i_L$ (measured)")
        ax.semilogx(f, l, color=ORANGE, lw=2, label="loop gain = plant × PI (calculated)")
        ax.axvline(fc, color=GREY, lw=1, ls=":")
    a.axhline(0, color=GREY, lw=1)
    a.set_ylabel("magnitude (dB)")
    a.set_title("Current loop: measured plant, controller designed on it")
    a.annotate(f"$f_c$ ≈ {fc / 1e3:.1f} kHz", (fc, 0), (6, 8), textcoords="offset points")
    a.legend(frameon=False, loc="lower left")
    b.axhline(-180, color=GREY, lw=1)
    b.annotate("", (fc, -180), (fc, -180 + pm), arrowprops=dict(arrowstyle="<->", color=INK))
    b.annotate(f"phase margin ≈ {pm:.0f}°", (fc, -172), (-8, 0), textcoords="offset points", ha="right")
    b.set_yticks([0, -90, -180, -270])
    b.set_ylabel("phase (deg)")
    b.set_xlabel("frequency (Hz)")
    b.set_xlim(f[0], f[-1])
    fig.savefig(OUT / "current_loop_bode.png")
    return k_int, delay


# ---------------------------------------------------------------------------
# Lab 2: DC current step, closed loop
# ---------------------------------------------------------------------------
def rise_and_overshoot(t, y):
    """10-90 % rise time and overshoot of a normalised step (0 -> 1)."""
    return t[np.argmax(y >= 0.9)] - t[np.argmax(y >= 0.1)], y.max() - 1


def predicted_step(k_int, delay, kp, ki, sub=20):
    """Integrator + delay from Lab 1 with the PI, linear, no saturation."""
    ts = 1 / F_ISR
    dt = ts / sub
    n_delay = round((delay - ts / 2) / dt)      # the hold already adds ts/2
    u_hist, x, integ, y = [0.0] * (n_delay + 1), 0.0, 0.0, []
    for _ in range(150):
        e = 1 - x
        integ += kp * ki * e
        for _ in range(sub):
            u_hist.append(kp * e + integ)
            x += k_int * dt * u_hist[-1 - n_delay]
            y.append(x)
    return np.arange(len(y)) * dt, np.array(y)


def lab2(k_int, delay):
    d = load("lab2_dc_current_step.csv")
    t, v = d["time_us"], d["clamp_iL_V"]
    n = round(1e6 / F_ISR / (t[1] - t[0]))                 # samples per switching period
    avg = np.convolve(v, np.ones(n) / n, mode="valid")
    t_avg = t[n // 2:n // 2 + len(avg)]
    lo, hi = avg[:2500].mean(), avg[-1500:].mean()
    tr, os = rise_and_overshoot(t_avg, (avg - lo) / (hi - lo))
    print(f"Lab 2  measured: step {hi - lo:.2f} V at the clamp, rise time {tr:.0f} us, overshoot {os:.0%}")
    for kp, ki in PI_SETS:
        ts, y = predicted_step(k_int, delay, kp, ki)
        a, b = rise_and_overshoot(ts, y)
        print(f"Lab 2  linear model, Kp {kp}: rise time {a * 1e6:.0f} us, overshoot {b:.0%}")

    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    ax.plot(t, v - lo, color=BLUE, lw=0.6, alpha=0.45, label="raw, with 120 kHz ripple")
    ax.plot(t_avg, avg - lo, color=ORANGE, lw=2, label="average over one switching period")
    ax.set_title(f"DC current step: {tr:.0f} µs rise time, {os:.0%} overshoot (measured)")
    ax.set_xlabel("time (µs)")
    ax.set_ylabel("change of $i_L$, clamp output (V)")
    ax.set_xlim(0, 650)
    ax.legend(frameon=False, loc="lower right")
    fig.savefig(OUT / "dc_current_step.png")


# ---------------------------------------------------------------------------
# Lab 3: AC current loop
# ---------------------------------------------------------------------------
def lab3_ac():
    d = load("lab3_ac_steady_state.csv")
    t = d["time_ms"] * 1e-3
    n = int(round(0.16 / (t[1] - t[0])))                   # 8 grid periods
    t = t[:n]
    v, i1, i2 = (d[c][:n] - d[c][:n].mean() for c in ("vac_V", "clamp_iL1_V", "clamp_iL2_V"))
    pv, p1, p2 = (fundamental(t, x) for x in (v, i1, i2))
    phi = np.degrees(np.angle((p1 + p2) / pv))
    print(f"Lab 3  V_ac = {abs(pv) / np.sqrt(2):.0f} V rms, clamp fundamentals {abs(p1):.2f} / {abs(p2):.2f} V peak, "
          f"phase {phi:.1f} deg, cos(phi) = {np.cos(np.radians(phi)):.3f}")

    z = 200 + np.argmax((moving_average(v, 25)[200:-1] < 0) & (moving_average(v, 25)[201:] >= 0))
    s = slice(z, z + int(0.06 / (t[1] - t[0])))
    ms = (t[s] - t[z]) * 1e3
    fig, (a, b) = plt.subplots(2, 1, figsize=(6.6, 5.0), sharex=True, height_ratios=[1, 1.6])
    a.plot(ms, v[s], color=GREY, lw=1)
    a.set_ylabel("$v_{ac}$ (V)")
    a.set_title(f"AC current loop at {abs(pv) / np.sqrt(2):.0f} V rms (measured)")
    b.plot(ms, i1[s], color=BLUE, lw=0.4, alpha=0.3)
    b.plot(ms, moving_average(i1, 25)[s], color=BLUE, lw=2.6, label="$i_{L1}$")
    b.plot(ms, moving_average(i2, 25)[s], color=ORANGE, lw=1.4, ls="--", label="$i_{L2}$")
    b.set_ylabel("clamp output (V)")
    b.set_xlabel("time (ms), light: raw $i_{L1}$, lines: 0.5 ms average")
    b.set_xlim(0, 60)
    b.legend(frameon=False, loc="upper right", ncols=2)
    fig.savefig(OUT / "ac_current.png")


def lab3_interleaving():
    d = load("lab3_interleaving.csv")
    t = d["time_us"]
    s = t < 25
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    for name, c, lab in (("clamp_iL1_V", BLUE, "$i_{L1}$"), ("clamp_iL2_V", ORANGE, "$i_{L2}$")):
        x = moving_average(d[name] - d[name].mean(), 9)
        ax.plot(t[s], x[s], color=c, lw=2, label=lab)
    ax.set_title("Measured")
    ax.set_xlabel("time (µs)")
    ax.set_ylabel("ripple, clamp output (V)")
    ax.set_xlim(0, 25)
    ax.set_ylim(-1.15, 1.35)
    ax.legend(frameon=False, loc="upper right", ncols=2)
    fig.savefig(OUT / "interleaving_measured.png")


def lab3_scaling():
    """Is 1 V at the clamp output 1 A? Two independent checks."""
    d = load("lab3_load_step.csv")
    t = d["time_ms"] * 1e-3
    n = int(round(0.12 / (t[1] - t[0])))                   # 6 grid periods
    for lab, s, r in (("before", slice(0, n), LOADS[0]), ("after", slice(-n, None), LOADS[1])):
        v = d["vac_V"][s] - d["vac_V"][s].mean()
        i = sum(d[c][s] - d[c][s].mean() for c in ("clamp_iL1_V", "clamp_iL2_V"))
        vbus = d["vbus_V"][s].mean()
        p_in, p_out = np.mean(v * i), vbus ** 2 / r
        print(f"Lab 3  load step, {lab}: V_bus = {vbus:.0f} V, P_out = V_bus^2/R = {p_out:.0f} W, "
              f"P_in at 1 A/V = {p_in:.0f} W, ratio {p_in / p_out:.2f}")
    d = load("lab3_reference_step.csv")
    t = d["time_ms"] * 1e-3
    n = int(round(0.10 / (t[1] - t[0])))
    for ref, s in ((0.5, slice(0, n)), (1.5, slice(-n, None))):
        a = abs(fundamental(t[s], d["clamp_iL1_V"][s]))
        print(f"Lab 3  reference {ref} A peak -> clamp {a:.2f} V peak, ratio {a / ref:.2f}")


if __name__ == "__main__":
    lab2(*lab1())
    lab3_ac()
    lab3_interleaving()
    lab3_scaling()
