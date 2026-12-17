# Dual-band inverted-L printed monopole antenna

Printed monopole on FR-4 (εr = 4.4, tan δ = 0.02, h = 1.6 mm), modelled by Python script and simulated in ANSYS HFSS Student 2025 R2. Results are simulated; the antenna has not been fabricated or measured.

## Results

| | Lower band | Upper band |
|---|---|---|
| Simulated −10 dB band | 3.31–3.68 GHz | 5.09–6.32 GHz |
| Minimum S11 | −11.7 dB at 3.49 GHz | −24.7 dB at 5.62 GHz |
| Peak realized gain | 1.7 dBi at 3.5 GHz | 3.7 dBi at 5.5 GHz |

Board size: 24 × 30 × 1.6 mm.

![Simulated S11](results/s11.png)

![Gain patterns at 3.5 and 5.5 GHz](results/gain_patterns.png)

Also see the [VSWR](results/vswr.png) and [peak realized gain](results/peak_realized_gain.png) plots.

**Mesh:** S11 and VSWR come from the finer run (max ΔS 0.02, up to 15 passes). Gain and patterns come from a coarser run (max ΔS 0.04, up to 9 passes), whose bands were 3.28–3.67 and 5.05–6.31 GHz.

Two inverted-L strips over a partial, notched ground plane. The long strip sets the lower band and the short strip sets the upper band, which covers 5 GHz WLAN (5.15–5.85 GHz).

In the strip-length study, lengthening the long strip from 5 to 8 mm moved the lower resonance from 4.27 to 3.74 GHz. All 20 solved variations are in [tuning_runs.csv](results/tuning_runs.csv); the results above are run 20.

## Still to do

The lower band has little margin below −10 dB, so its matching needs improvement. The antenna also needs to be fabricated and measured.

## Run

Needs Windows, HFSS Student 2025 R2 and PyAEDT. This reproduces run 20:

```
pip install pyaedt
python build_dualband.py explore "[{\"g\":0.5,\"Wst\":3.0,\"Hs\":10,\"Wa\":2.0,\"y2\":1.5,\"A1\":9.7,\"A2\":5.8}]"
```

`export_results.py` solves the same design on the coarser mesh and exports gain and patterns. `plot_results.py` redraws the plots from the saved data.
