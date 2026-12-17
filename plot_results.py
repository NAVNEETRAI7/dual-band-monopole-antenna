"""Plot the exported HFSS results. Reads ./results, writes PNGs there."""
import csv, json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
BLUE, ORANGE, INK, SOFT = "#2a4bd0", "#d0641f", "#0d1638", "#46507a"
BANDS = [(3.31, 3.68), (5.09, 6.32)]
plt.rcParams.update({"font.family": "Arial", "font.size": 13, "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": "#c9d0ee", "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#e4e8f7", "axes.titlelocation": "left",
    "axes.titleweight": "bold", "axes.titlesize": 14})

def cols(name):
    return np.array([[float(v) for v in r] for r in list(csv.reader(open(os.path.join(R, name))))[1:]]).T

def band_axes(title, ylabel, xlim):
    fig, ax = plt.subplots(figsize=(9, 4.4))
    for lo, hi in BANDS: ax.axvspan(lo, hi, color="#e6eafb", lw=0)
    ax.set(title=title, xlabel="Frequency (GHz)", ylabel=ylabel, xlim=xlim)
    return fig, ax

def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(R, name), dpi=150); plt.close(fig)

f, s, v = cols("S11_VSWR.csv")
fig, ax = band_axes("Simulated S11 (shaded: −10 dB bands)", "S11 (dB)", (2, 8))
ax.plot(f, s, c=BLUE, lw=2); ax.axhline(-10, c=SOFT, lw=1, ls="--"); ax.set_ylim(-30, 0)
for lo, hi in BANDS:
    m = (f > lo) & (f < hi); i = np.argmin(np.where(m, s, 0))
    ax.plot(f[i], s[i], "o", ms=8, c=BLUE, mec="white", mew=2)
    ax.annotate(f"{s[i]:.1f} dB at {f[i]:.2f} GHz".replace("-", "−"), (f[i], s[i]), xytext=(0, -20), textcoords="offset points", ha="center")
save(fig, "s11.png")
fig, ax = band_axes("Simulated VSWR (shaded: −10 dB bands)", "VSWR", (2, 8))
ax.plot(f, v, c=BLUE, lw=2); ax.axhline(2, c=SOFT, lw=1, ls="--"); ax.set_ylim(1, 8); save(fig, "vswr.png")
gf, g = cols("PeakGain_vs_freq.csv")
fig, ax = band_axes("Peak realized gain (shaded: −10 dB bands)", "Realized gain (dBi)", (2.9, 6.6))
ax.plot(gf, g, "o-", c=BLUE, lw=2, ms=8, mec="white", mew=1.5); ax.set_ylim(0, 5)
for q in (3.5, 5.5):
    i = list(gf).index(q); ax.annotate(f"{g[i]:.1f} dBi", (q, g[i]), xytext=(0, 12), textcoords="offset points", ha="center")
save(fig, "peak_realized_gain.png")
C = json.load(open(os.path.join(R, "pattern_cuts.json")))
fig, axs = plt.subplots(1, 2, figsize=(9, 5.2), subplot_kw={"projection": "polar"})
for ax, fr in zip(axs, ("3.5GHz", "5.5GHz")):
    for phi, c, n, ls in (("0deg", BLUE, "φ = 0° (H-plane)", "-"), ("90deg", ORANGE, "φ = 90° (E-plane)", "--")):
        q = C[f"{fr}_{phi}"]; ax.plot(np.radians(q["theta"]), np.maximum(q["gain"], -25), c=c, lw=2, ls=ls, label=n)
    ax.set_theta_zero_location("N"); ax.set_theta_direction(-1); ax.set_ylim(-25, 5); ax.set_yticks([-20, -10, 0])
    ax.set_yticklabels(["−20", "−10", "0"], fontsize=11); ax.set_rlabel_position(22)
    ax.set_title("Gain (dBi) at " + fr.replace("GHz", " GHz"), loc="center", pad=14)
fig.legend(*axs[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False)
fig.tight_layout(rect=(0, .08, 1, 1)); fig.savefig(os.path.join(R, "gain_patterns.png"), dpi=150)
