"""
Dual-band printed monopole with two inverted-L radiating strips and a modified (partial,
notched) ground plane on FR-4 -- ANSYS HFSS via PyAEDT.

Target bands:  3.34-3.54 GHz (WiMAX/5G n78 low part)  and  4.90-6.26 GHz (WLAN 5.2/5.5/5.8).

Geometry (mm, origin at centre of the feed edge, +y along the feed, substrate z = 0..h):
  bottom (z=0):  partial ground  Ws x Lg, with a rectangular notch Wn x dn cut in its top edge under the feed
  top    (z=h):  50-ohm feed Wf from y=0 to y=Lg+g
                 vertical stem Wst from the feed up to y = Lg+g+Hs
                 Arm-1 (long inverted-L, low band):  width Wa, runs LEFT  from the stem top, length A1
                 Arm-2 (short inverted-L, high band): width Wa, runs RIGHT from the stem at height y2, length A2

usage:
  python build_dualband.py explore '[{"A1":5},{"A1":7}]'   # solve listed variations (overrides on the base set)
  python build_dualband.py final   '{"A1":6.2, ...}'        # solve one set and export every result + plots
"""
import csv
import json
import math
import os
import sys
import time

from ansys.aedt.core import Hfss

C = 299_792_458.0
ER, TAND, H = 4.4, 0.02, 1.6
F_LO, F_HI = 3.44e9, 5.58e9                    # band centres
BANDS = [(3.34, 3.54), (4.90, 6.26)]

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "run_log.txt"), "a", buffering=1)


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    LOG.write(line + "\n")


# ------------------------------------------------------------------ 1. closed-form start point
def microstrip_w(z0, er, h):
    """Hammerstad synthesis: strip width for impedance z0 (mm)."""
    A = z0 / 60 * math.sqrt((er + 1) / 2) + (er - 1) / (er + 1) * (0.23 + 0.11 / er)
    wh = 8 * math.exp(A) / (math.exp(2 * A) - 2)
    if wh > 2:
        B = 377 * math.pi / (2 * z0 * math.sqrt(er))
        wh = 2 / math.pi * (B - 1 - math.log(2 * B - 1) + (er - 1) / (2 * er) * (math.log(B - 1) + 0.39 - 0.61 / er))
    return wh * h


EEFF = (ER + 1) / 2                             # printed monopole, substrate on one side only
L1 = C / (4 * F_LO * math.sqrt(EEFF)) * 1e3     # quarter-guide length of the low-band path
L2 = C / (4 * F_HI * math.sqrt(EEFF)) * 1e3     # quarter-guide length of the high-band path
WF = microstrip_w(50, ER, H)

BASE = dict(Ws=24.0, Ls=30.0, Lg=11.0, Wn=4.0, dn=1.0, g=1.0, Wf=round(WF, 3), Wst=2.0,
            Hs=8.0, Wa=1.5, y2=2.0, A1=5.0, A2=4.5)


def path_lengths(p):
    """Centre-line path from the ground edge to each arm tip (mm)."""
    p1 = p["g"] + p["Hs"] - p["Wa"] / 2 + p["Wst"] / 2 + p["A1"]
    p2 = p["g"] + p["y2"] + p["Wa"] / 2 + p["Wst"] / 2 + p["A2"]
    return p1, p2


# ------------------------------------------------------------------ 2. model
def build(project_name):
    proj = os.path.join(HERE, project_name)
    for fn in (proj, proj + ".lock"):
        if os.path.exists(fn):
            os.remove(fn)
    hfss = Hfss(project=proj, design="DualBand_InvL", solution_type="Modal", version="2025.2",
                student_version=True, non_graphical=False, new_desktop=True)
    hfss.modeler.model_units = "mm"
    for k, v in BASE.items():
        hfss[k] = f"{v}mm"
    hfss["h"] = f"{H}mm"
    m = hfss.modeler

    sub = m.create_box(["-Ws/2", "0mm", "0mm"], ["Ws", "Ls", "h"], name="Substrate", material="FR4_epoxy")
    sub.color = (30, 120, 60); sub.transparency = 0.45

    gnd = m.create_rectangle("XY", ["-Ws/2", "0mm", "0mm"], ["Ws", "Lg"], name="Ground")
    notch = m.create_rectangle("XY", ["-Wn/2", "Lg-dn", "0mm"], ["Wn", "dn"], name="GndNotch")
    m.subtract(gnd, [notch], keep_originals=False)

    feed = m.create_rectangle("XY", ["-Wf/2", "0mm", "h"], ["Wf", "Lg+g"], name="Radiator")
    stem = m.create_rectangle("XY", ["-Wst/2", "Lg+g", "h"], ["Wst", "Hs"], name="Stem")
    arm1 = m.create_rectangle("XY", ["-Wst/2-A1", "Lg+g+Hs-Wa", "h"], ["A1+Wst", "Wa"], name="Arm1")
    arm2 = m.create_rectangle("XY", ["-Wst/2", "Lg+g+y2", "h"], ["A2+Wst", "Wa"], name="Arm2")
    m.unite([feed, stem, arm1, arm2])
    rad = m["Radiator"]; rad.color = (255, 180, 0)

    hfss.assign_perfecte_to_sheets(["Ground"], name="PerfE_Ground")
    hfss.assign_perfecte_to_sheets(["Radiator"], name="PerfE_Radiator")

    wf = BASE["Wf"]
    m.create_polyline([[-wf / 2, 0, 0], [wf / 2, 0, 0], [wf / 2, 0, H], [-wf / 2, 0, H], [-wf / 2, 0, 0]],
                      cover_surface=True, close_surface=True, name="PortSheet")
    hfss.lumped_port(assignment="PortSheet", reference=["Ground"], integration_line=[[0, 0, 0], [0, 0, H]],
                     impedance=50, name="P1", renormalize=True)

    a = C / 2.0e9 / 4 * 1e3                      # lambda/4 at the lowest swept frequency
    air = m.create_box([-BASE["Ws"] / 2 - a, -a, -a], [BASE["Ws"] + 2 * a, BASE["Ls"] + 2 * a, H + 2 * a],
                       name="AirBox", material="air")
    air.transparency = 0.97; air.display_wireframe = True
    hfss.assign_radiation_boundary_to_objects("AirBox", name="Rad")

    setup = hfss.create_setup("Setup1")
    setup.props["SolveType"] = "MultiFrequency"
    setup.props["MultipleAdaptiveFreqsSetup"] = {"AdaptAt": [
        {"Frequency": "3.44GHz", "MaxDelta": "0.02"},
        {"Frequency": "5.58GHz", "MaxDelta": "0.02"}]}
    setup.props["MaximumPasses"] = 15
    setup.props["MinimumConvergedPasses"] = 2
    setup.update()
    hfss.create_linear_count_sweep("Setup1", "GHz", 2.0, 8.0, 601, name="Sweep",
                                   save_fields=False, sweep_type="Interpolating")
    hfss.insert_infinite_sphere(definition="Theta-Phi", theta_start=-180, theta_stop=180, theta_step=2,
                                phi_start=0, phi_stop=180, phi_step=5, name="FF")
    hfss.save_project()
    return hfss, proj


# ------------------------------------------------------------------ helpers
_rep = [0]


def read_csv(path, xkey):
    with open(path, newline="") as f:
        r = csv.reader(f)
        hdr = [h.strip().strip('"') for h in next(r)]
        xi = next(k for k, h in enumerate(hdr) if h.startswith(xkey))
        rows = [(float(x[xi]), float(x[-1])) for x in r if len(x) == len(hdr) and x[-1].strip()]
    return [a for a, _ in rows], [b for _, b in rows]


def export_trace(hfss, expr, ctx="Setup1 : Sweep", xkey="Freq", **kw):
    _rep[0] += 1
    name = f"tmp_{_rep[0]}"
    hfss.post.create_report(expressions=expr, setup_sweep_name=ctx, primary_sweep_variable=xkey,
                            plot_name=name, **kw)
    p = hfss.post.export_report_to_csv(OUT, name)
    xs, ys = read_csv(p, xkey)
    hfss.post.delete_report(name)
    os.remove(p)
    return xs, ys


def bands_below(f, s, lvl=-10.0):
    """All contiguous -10 dB bands as (f_lo, f_hi, f_min, s_min)."""
    out, i, n = [], 0, len(s)
    while i < n:
        if s[i] < lvl:
            j = i
            while j + 1 < n and s[j + 1] < lvl:
                j += 1
            lo = f[i] if i == 0 else f[i - 1] + (lvl - s[i - 1]) * (f[i] - f[i - 1]) / (s[i] - s[i - 1])
            hi = f[j] if j == n - 1 else f[j] + (lvl - s[j]) * (f[j + 1] - f[j]) / (s[j + 1] - s[j])
            k = min(range(i, j + 1), key=lambda q: s[q])
            out.append((round(lo, 3), round(hi, 3), round(f[k], 3), round(s[k], 2)))
            i = j + 1
        else:
            i += 1
    return out


def dips(f, s):
    return [(round(f[i], 3), round(s[i], 2)) for i in range(1, len(s) - 1)
            if s[i] < s[i - 1] and s[i] <= s[i + 1] and s[i] < -5]


def solve(hfss, params):
    for k, v in params.items():
        hfss[k] = f"{v}mm"
    t = time.time()
    hfss.analyze_setup("Setup1", cores=4)
    f, s = export_trace(hfss, "dB(S(P1,P1))")
    res = dict(params=params, paths_mm=[round(x, 2) for x in path_lengths(params)],
               bands=bands_below(f, s), dips=dips(f, s), secs=round(time.time() - t))
    log(f"   {json.dumps(res)}")
    return f, s, res


# ------------------------------------------------------------------ main
def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "explore"
    arg = json.loads(sys.argv[2]) if len(sys.argv) > 2 else ([{}] if mode == "explore" else {})
    log(f"=== {mode}  eeff={EEFF:.2f}  L1={L1:.2f} mm  L2={L2:.2f} mm  Wf(50ohm)={WF:.3f} mm")

    hfss, proj = build("DualBand_InvL_FR4.aedt")
    log("Model built.")

    if mode == "explore":
        hist = []
        for ov in arg:
            p = dict(BASE, **ov)
            _, _, r = solve(hfss, p)
            hist.append(r)
        with open(os.path.join(OUT, f"explore_{time.strftime('%H%M%S')}.json"), "w") as fo:
            json.dump(hist, fo, indent=1)
        hfss.save_project()
        hfss.release_desktop(close_projects=True, close_desktop=True)
        return

    # ---------------- final: full export
    p = dict(BASE, **arg)
    hfss.create_linear_step_sweep("Setup1", "GHz", 3.0, 6.5, 0.1, name="GainSweep",
                                  save_fields=True, sweep_type="Discrete")
    f, s, r = solve(hfss, p)
    _, vswr = export_trace(hfss, "VSWR(P1)")
    with open(os.path.join(OUT, "S11_VSWR.csv"), "w", newline="") as fo:
        w = csv.writer(fo); w.writerow(["Freq_GHz", "S11_dB", "VSWR"])
        w.writerows(zip(f, s, vswr))
    # peak realized gain (max over the whole sphere) vs frequency
    gf, gpk = export_trace(hfss, "max(dB(RealizedGainTotal))", ctx="Setup1 : GainSweep",
                           report_category="Far Fields", context="FF",
                           variations={"Freq": ["All"], "Theta": ["All"], "Phi": ["All"]})
    with open(os.path.join(OUT, "PeakGain_vs_freq.csv"), "w", newline="") as fo:
        w = csv.writer(fo); w.writerow(["Freq_GHz", "PeakRealizedGain_dBi"]); w.writerows(zip(gf, gpk))

    # pattern cuts at the two adaptive (band-centre) frequencies
    cuts = {}
    for fc in ("3.44GHz", "5.58GHz"):
        for plane, phi in (("XZ_phi0", "0deg"), ("YZ_phi90", "90deg")):
            th, g = export_trace(hfss, "dB(GainTotal)", ctx="Setup1 : LastAdaptive", xkey="Theta",
                                 report_category="Far Fields", context="FF",
                                 variations={"Freq": [fc], "Theta": ["All"], "Phi": [phi]})
            cuts[f"{fc}_{plane}"] = (th, g)
    with open(os.path.join(OUT, "pattern_cuts.json"), "w") as fo:
        json.dump(cuts, fo)
    peak = {fc: round(max(max(cuts[f"{fc}_XZ_phi0"][1]), max(cuts[f"{fc}_YZ_phi90"][1])), 2)
            for fc in ("3.44GHz", "5.58GHz")}

    # keep native reports + 3-D gain plots in the project
    hfss.post.create_report("dB(S(P1,P1))", "Setup1 : Sweep", primary_sweep_variable="Freq", plot_name="S11")
    hfss.post.create_report("VSWR(P1)", "Setup1 : Sweep", primary_sweep_variable="Freq", plot_name="VSWR")
    for fc in ("3.44GHz", "5.58GHz"):
        for plane, phi in (("XZ", "0deg"), ("YZ", "90deg")):
            hfss.post.create_report("dB(GainTotal)", "Setup1 : LastAdaptive", report_category="Far Fields",
                                    context="FF", primary_sweep_variable="Theta",
                                    variations={"Freq": [fc], "Theta": ["All"], "Phi": [phi]},
                                    plot_type="Radiation Pattern", plot_name=f"Gain_{plane}_{fc}")
        try:
            hfss.post.create_report("dB(GainTotal)", "Setup1 : LastAdaptive", report_category="Far Fields",
                                    context="FF", primary_sweep_variable="Phi", secondary_sweep_variable="Theta",
                                    variations={"Freq": [fc], "Theta": ["All"], "Phi": ["All"]},
                                    plot_type="3D Polar Plot", plot_name=f"Gain3D_{fc}")
            hfss.post.export_report_to_jpg(OUT, f"Gain3D_{fc}")
        except Exception as e:
            log(f"   (3-D plot {fc} skipped: {e})")
    for rpt in ("S11", "VSWR"):
        try:
            hfss.post.export_report_to_jpg(OUT, rpt)
        except Exception as e:
            log(f"   (jpg {rpt} failed: {e})")

    summary = dict(substrate=f"FR-4 er={ER} tand={TAND} h={H} mm", design_mm=p,
                   start_point=dict(eeff=EEFF, L1_quarter_guide=round(L1, 2), L2_quarter_guide=round(L2, 2),
                                    Wf_50ohm=round(WF, 3)),
                   paths_mm=r["paths_mm"], bands_10dB=r["bands"], dips=r["dips"],
                   vswr_min=round(min(vswr), 3), peak_gain_dBi_at_centres=peak,
                   peak_realized_gain_vs_freq=dict(zip([round(x, 2) for x in gf], [round(x, 2) for x in gpk])))
    with open(os.path.join(OUT, "summary.json"), "w") as fo:
        json.dump(summary, fo, indent=2)
    log(json.dumps(summary, indent=2))
    hfss.save_project()
    log(f"Project saved: {proj}")
    hfss.release_desktop(close_projects=True, close_desktop=True)


if __name__ == "__main__":
    main()
