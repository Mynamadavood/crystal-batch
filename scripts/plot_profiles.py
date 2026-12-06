"""Plots T(t) and jacket duty (kW) for the cooling profiles: linear, natural and cubic over the 6 hour batch duration, with one minute intervals.
Run from repo root:  .venv/Scripts/python scripts/plot_profiles.py
Writes docs/profiles.png.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))  # no package install; same as pytest.ini pythonpath

from crystal_batch.profiles import linear_T, cubic_T, natural_T, duty, BATCH_TIME_S # noqa: E402

M_WATER = 350.0 # kg
M_SHELL = 89.76 # kg, wetted stainless steel shell (316L)
M_PA_KG = 12.54 # kg, 12.04 kg dissolved + 0.5 kg seed, 04 p.2
T_SAT = 323.15 # K, saturated at 50 °C
T_FINAL = 288.15 # K, final temperature 15 °C

t_grid = np.linspace(0, BATCH_TIME_S, 361) #  one minute intervals

PROFILES = [("Linear", linear_T), ("Cubic", cubic_T), ("Natural", natural_T)]

results = {}

for label, profile in PROFILES:
    T_K = np.array([profile(t, T_SAT, T_FINAL) for t in t_grid])
    duty_W = duty(t_grid, profile, M_WATER, M_PA_KG, M_SHELL, T_SAT, T_FINAL)
    Q_J = np.trapezoid(duty_W, t_grid)  # J, integral of duty over time

    print(label, Q_J / 1e6)  # MJ check

    assert abs(Q_J - 55.13e6) / 55.13e6 < 0.01, f"{label}: {Q_J / 1e6:.2f} MJ, expected 55.13 MJ"

    results[label] = (T_K, duty_W)

fig, (ax_T, ax_Q) = plt.subplots(2, 1, sharex=True, figsize=(7, 6))
for label, (T_K, duty_W) in results.items():
    ax_T.plot(t_grid / 3600, T_K - 273.15, label=label) # °C
    ax_Q.plot(t_grid / 3600, duty_W / 1000, label=label) # kW

ax_Q.axhline(2.55, color="0.4", ls="--", lw=1, label="Mean 2.55 kW")
ax_T.set_ylabel("Temperature (°C)")
ax_Q.set_ylabel("Jacket Duty (kW)")
ax_Q.set_xlabel("Time (h)")

ax_T.grid(color="0.9", lw=0.8)
ax_Q.grid(color="0.9", lw=0.8)
ax_T.spines[["top", "right"]].set_visible(False)
ax_Q.spines[["top", "right"]].set_visible(False)

ax_T.legend(frameon=False, loc="upper right")
ax_Q.legend(frameon=False, loc="upper center")
fig.suptitle("Cooling Profiles: Linear, Cubic and Natural, 50 → 15 °C, 6 h Batch")
fig.tight_layout()

out = ROOT / "docs/profiles.png"
fig.savefig(out, dpi=150)
print(f"wrote {out}")