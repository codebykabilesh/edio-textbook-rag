# Retrieval Evaluation (vector, k=5)

## Overall

| Metric | Value |
|---|---:|
| Top-5 Hit Rate | 11/15 (73.3%) |
| Mean Reciprocal Rank (MRR@5) | 0.4211 |

## Hit Rate by Difficulty Tier

| Tier | Hits | Total | Hit Rate | MRR |
|---|---:|---:|---:|---:|
| easy | 4 | 4 | 100.0% | 0.8333 |
| medium | 3 | 4 | 75.0% | 0.4250 |
| hard | 3 | 4 | 75.0% | 0.2583 |
| numerical | 1 | 3 | 33.3% | 0.0833 |

## Hit Rate by Book

| Book | Hits | Total | Hit Rate | MRR |
|---|---:|---:|---:|---:|
| Fiore_DC_Electrical_Circuit_Analysis.pdf | 7 | 9 | 77.8% | 0.4204 |
| Fiore_Semiconductor_Devices.pdf | 4 | 6 | 66.7% | 0.4222 |

## Per-Question Results

| ID | Tier | Book | Expected Pages | Hit | Rank | Top-5 (Book, Page) |
|---|---|---|---|---|---:|---|
| easy_dc_kcl | easy | Fiore_DC_Electrical_Circuit_Analysis.pdf | [115] | HIT | 1 | (DC_Electrical_Circuit_Analysis, p.115), (DC_Electrical_Circuit_Analysis, p.82), (DC_Electrical_Circuit_Analysis, p.115), (DC_Electrical_Circuit_Analysis, p.117), (DC_Electrical_Circuit_Analysis, p.117) |
| easy_semi_depletion | easy | Fiore_Semiconductor_Devices.pdf | [30] | HIT | 1 | (Semiconductor_Devices, p.30), (Semiconductor_Devices, p.32), (Semiconductor_Devices, p.30), (Semiconductor_Devices, p.267), (Semiconductor_Devices, p.31) |
| easy_semi_zener | easy | Fiore_Semiconductor_Devices.pdf | [47, 78] | HIT | 1 | (Semiconductor_Devices, p.47), (Semiconductor_Devices, p.47), (Semiconductor_Devices, p.49), (Semiconductor_Devices, p.48), (Semiconductor_Devices, p.78) |
| easy_dc_rc_tau | easy | Fiore_DC_Electrical_Circuit_Analysis.pdf | [276, 277] | HIT | 3 | (DC_Electrical_Circuit_Analysis, p.279), (DC_Electrical_Circuit_Analysis, p.275), (DC_Electrical_Circuit_Analysis, p.276), (DC_Electrical_Circuit_Analysis, p.278), (DC_Electrical_Circuit_Analysis, p.278) |
| med_dc_parallel_r | medium | Fiore_DC_Electrical_Circuit_Analysis.pdf | [113] | HIT | 2 | (DC_Electrical_Circuit_Analysis, p.112), (DC_Electrical_Circuit_Analysis, p.113), (DC_Electrical_Circuit_Analysis, p.77), (DC_Electrical_Circuit_Analysis, p.143), (DC_Electrical_Circuit_Analysis, p.112) |
| med_semi_silicon_07v | medium | Fiore_Semiconductor_Devices.pdf | [32] | HIT | 5 | (Semiconductor_Devices, p.34), (Semiconductor_Devices, p.81), (Semiconductor_Devices, p.33), (Semiconductor_Devices, p.84), (Semiconductor_Devices, p.32) |
| med_semi_jfet_mosfet | medium | Fiore_Semiconductor_Devices.pdf | [326] | MISS | - | (Semiconductor_Devices, p.325), (Semiconductor_Devices, p.266), (Semiconductor_Devices, p.454), (Semiconductor_Devices, p.266), (Semiconductor_Devices, p.296) |
| med_dc_max_power | medium | Fiore_DC_Electrical_Circuit_Analysis.pdf | [188, 190] | HIT | 1 | (DC_Electrical_Circuit_Analysis, p.188), (DC_Electrical_Circuit_Analysis, p.190), (DC_Electrical_Circuit_Analysis, p.191), (DC_Electrical_Circuit_Analysis, p.188), (DC_Electrical_Circuit_Analysis, p.190) |
| hard_dc_load_drop | hard | Fiore_DC_Electrical_Circuit_Analysis.pdf | [171, 173] | HIT | 5 | (Semiconductor_Devices, p.70), (Semiconductor_Devices, p.252), (Semiconductor_Devices, p.380), (Semiconductor_Devices, p.80), (DC_Electrical_Circuit_Analysis, p.171) |
| hard_semi_beta_hfe | hard | Fiore_Semiconductor_Devices.pdf | [94, 116] | MISS | - | (Semiconductor_Devices, p.99), (Semiconductor_Devices, p.158), (Semiconductor_Devices, p.277), (Semiconductor_Devices, p.100), (Semiconductor_Devices, p.110) |
| hard_dc_series_parallel | hard | Fiore_DC_Electrical_Circuit_Analysis.pdf | [138, 139] | HIT | 2 | (DC_Electrical_Circuit_Analysis, p.143), (DC_Electrical_Circuit_Analysis, p.138), (DC_Electrical_Circuit_Analysis, p.140), (DC_Electrical_Circuit_Analysis, p.138), (DC_Electrical_Circuit_Analysis, p.143) |
| hard_semi_qpoint_shift | hard | Fiore_Semiconductor_Devices.pdf | [116, 117, 127] | HIT | 3 | (Semiconductor_Devices, p.182), (Semiconductor_Devices, p.232), (Semiconductor_Devices, p.127), (Semiconductor_Devices, p.120), (Semiconductor_Devices, p.211) |
| num_dc_series_current | numerical | Fiore_DC_Electrical_Circuit_Analysis.pdf | [83, 84] | MISS | - | (DC_Electrical_Circuit_Analysis, p.88), (DC_Electrical_Circuit_Analysis, p.144), (DC_Electrical_Circuit_Analysis, p.145), (DC_Electrical_Circuit_Analysis, p.176), (DC_Electrical_Circuit_Analysis, p.149) |
| num_dc_voltage_divider | numerical | Fiore_DC_Electrical_Circuit_Analysis.pdf | [83, 91] | MISS | - | (Semiconductor_Devices, p.128), (DC_Electrical_Circuit_Analysis, p.183), (DC_Electrical_Circuit_Analysis, p.94), (Semiconductor_Devices, p.129), (Semiconductor_Devices, p.169) |
| num_dc_rc_tau | numerical | Fiore_DC_Electrical_Circuit_Analysis.pdf | [276, 279] | HIT | 4 | (DC_Electrical_Circuit_Analysis, p.281), (DC_Electrical_Circuit_Analysis, p.275), (Semiconductor_Devices, p.422), (DC_Electrical_Circuit_Analysis, p.279), (DC_Electrical_Circuit_Analysis, p.277) |
