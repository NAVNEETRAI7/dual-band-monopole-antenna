# Dual-band inverted-L printed monopole antenna

Printed monopole on FR-4 (εr = 4.4, tan δ = 0.02, h = 1.6 mm), modelled by Python script and simulated in ANSYS HFSS Student 2025 R2. Results are simulated; the antenna has not been fabricated or measured.

## Results

| | Lower band | Upper band |
|---|---|---|
| Simulated −10 dB band | 3.31–3.68 GHz | 5.09–6.32 GHz |
| Minimum S11 | −11.7 dB at 3.49 GHz | −24.7 dB at 5.62 GHz |

Board size: 24 × 30 × 1.6 mm.

Two inverted-L strips over a partial, notched ground plane. The long strip sets the lower band and the short strip sets the upper band, which covers 5 GHz WLAN (5.15–5.85 GHz).

In the strip-length study, lengthening the long strip from 5 to 8 mm moved the lower resonance from 4.27 to 3.74 GHz. All 20 solved variations are in [tuning_runs.csv](results/tuning_runs.csv); the results above are run 20.

## Still to do

The lower band has little margin below −10 dB, and gain and radiation patterns have not been exported yet.

## Run

Needs Windows, HFSS Student 2025 R2 and PyAEDT. This reproduces run 20:

```
pip install pyaedt
python build_dualband.py explore "[{\"g\":0.5,\"Wst\":3.0,\"Hs\":10,\"Wa\":2.0,\"y2\":1.5,\"A1\":9.7,\"A2\":5.8}]"
```
