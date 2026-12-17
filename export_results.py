"""Coarser-mesh run of design 20: S11/VSWR, pattern cuts and peak realized gain, each saved as soon as it exists."""
import csv, json, os, time
import build_dualband as b

b.MAX_DELTA, b.MAX_PASSES, b.MIN_CONVERGED, b.PHI_STEP = 0.04, 9, 1, 15   # coarser mesh, for gain only
P=dict(b.BASE,g=0.5,Wst=3.0,Hs=10,Wa=2.0,y2=1.5,A1=9.7,A2=5.8)
def table(h,expr,freq,phi,n=[0]):
    """Theta sweep at one frequency; returns header and all columns."""
    n[0]+=1; name=f"ff_{n[0]}"
    h.post.create_report(expressions=expr,setup_sweep_name="Setup1 : GainSweep",primary_sweep_variable="Theta",
        report_category="Far Fields",context="FF",plot_name=name,
        variations={"Freq":[freq],"Theta":["All"],"Phi":phi})
    p=h.post.export_report_to_csv(b.OUT,name)
    rows=list(csv.reader(open(p,newline=""))); h.post.delete_report(name); os.remove(p)
    return rows[0],[[float(x) for x in q] for q in rows[1:] if q and all(x.strip() for x in q)]
h=None
try:
    h,proj=b.build("DualBand_gain.aedt"); b.log("Model built.")
    h.create_linear_step_sweep("Setup1","GHz",3.0,6.5,0.25,name="GainSweep",save_fields=True,sweep_type="Discrete")
    f,s,r=b.solve(h,P); h.save_project()
    _,v=b.export_trace(h,"VSWR(P1)")
    with open(b.OUT+"/S11_VSWR_coarse.csv","w",newline="") as o:
        w=csv.writer(o); w.writerow(["Freq_GHz","S11_dB","VSWR"]); w.writerows(zip(f,s,v))
    b.log("S11/VSWR saved")
    cuts={}
    for fr in ("3.5GHz","5.5GHz"):
        for phi in ("0deg","90deg"):
            hd,t=table(h,"dB(GainTotal)",fr,[phi]); cuts[f"{fr}_{phi}"]=dict(header=hd,theta=[q[-2] for q in t],gain=[q[-1] for q in t])
            json.dump(cuts,open(b.OUT+"/pattern_cuts.json","w")); b.log(f"pattern {fr} {phi} header={hd} max={max(q[-1] for q in t):.2f}")
    out=[]
    for k in range(15):
        fr=3+.25*k; hd,t=table(h,"dB(RealizedGainTotal)",f"{fr:g}GHz",["All"])
        if k==0: b.log(f"peak header={hd[:5]} cols={len(hd)} rows={len(t)}")
        i0=next(i for i,x in enumerate(hd) if "Gain" in x); g=max(max(q[i0:]) for q in t); out.append((fr,round(g,3)))
        with open(b.OUT+"/PeakGain_vs_freq.csv","w",newline="") as o:
            w=csv.writer(o); w.writerow(["Freq_GHz","PeakRealizedGain_dB"]); w.writerows(out)
        b.log(f"peak {fr:g} GHz {g:.2f} dB")
    h.save_project(); b.log("ALL DONE")
finally:
    if h: h.release_desktop(close_projects=True,close_desktop=True)
