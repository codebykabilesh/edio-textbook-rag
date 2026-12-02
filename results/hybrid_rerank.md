# Retrieval Evaluation (hybrid_rerank, k=5)

## Overall

| Metric | Value |
|---|---:|
| Top-5 Hit Rate | 10/15 (66.7%) |
| Mean Reciprocal Rank (MRR@5) | 0.3533 |

## Hit Rate by Difficulty Tier

| Tier | Hits | Total | Hit Rate | MRR |
|---|---:|---:|---:|---:|
| easy | 4 | 4 | 100.0% | 0.6750 |
| medium | 2 | 4 | 50.0% | 0.3000 |
| hard | 3 | 4 | 75.0% | 0.3000 |
| numerical | 1 | 3 | 33.3% | 0.0667 |

## Hit Rate by Book

| Book | Hits | Total | Hit Rate | MRR |
|---|---:|---:|---:|---:|
| Fiore_DC_Electrical_Circuit_Analysis.pdf | 5 | 9 | 55.6% | 0.3222 |
| Fiore_Semiconductor_Devices.pdf | 5 | 6 | 83.3% | 0.4000 |

## Per-Question Results

| ID | Tier | Book | Expected Pages | Hit | Rank | Top-5 (Book, Page) |
|---|---|---|---|---|---:|---|
| easy_dc_kcl | easy | Fiore_DC_Electrical_Circuit_Analysis.pdf | [115] | HIT | 1 | (DC_Electrical_Circuit_Analysis, p.115), (DC_Electrical_Circuit_Analysis, p.115), (DC_Electrical_Circuit_Analysis, p.117), (DC_Electrical_Circuit_Analysis, p.115), (DC_Electrical_Circuit_Analysis, p.176) |
| easy_semi_depletion | easy | Fiore_Semiconductor_Devices.pdf | [30] | HIT | 2 | (Semiconductor_Devices, p.267), (Semiconductor_Devices, p.30), (Semiconductor_Devices, p.90), (Semiconductor_Devices, p.55), (Semiconductor_Devices, p.32) |
| easy_semi_zener | easy | Fiore_Semiconductor_Devices.pdf | [47, 78] | HIT | 1 | (Semiconductor_Devices, p.47), (Semiconductor_Devices, p.78), (Semiconductor_Devices, p.47), (Semiconductor_Devices, p.111), (Semiconductor_Devices, p.48) |
| easy_dc_rc_tau | easy | Fiore_DC_Electrical_Circuit_Analysis.pdf | [276, 277] | HIT | 5 | (DC_Electrical_Circuit_Analysis, p.275), (DC_Electrical_Circuit_Analysis, p.280), (DC_Electrical_Circuit_Analysis, p.279), (DC_Electrical_Circuit_Analysis, p.278), (DC_Electrical_Circuit_Analysis, p.277) |
| med_dc_parallel_r | medium | Fiore_DC_Electrical_Circuit_Analysis.pdf | [113] | MISS | - | (DC_Electrical_Circuit_Analysis, p.146), (DC_Electrical_Circuit_Analysis, p.116), (DC_Electrical_Circuit_Analysis, p.118), (DC_Electrical_Circuit_Analysis, p.112), (DC_Electrical_Circuit_Analysis, p.124) |
| med_semi_silicon_07v | medium | Fiore_Semiconductor_Devices.pdf | [32] | MISS | - | (Semiconductor_Devices, p.81), (Semiconductor_Devices, p.44), (Semiconductor_Devices, p.39), (Semiconductor_Devices, p.49), (Semiconductor_Devices, p.84) |
| med_semi_jfet_mosfet | medium | Fiore_Semiconductor_Devices.pdf | [326] | HIT | 5 | (Semiconductor_Devices, p.266), (Semiconductor_Devices, p.325), (Semiconductor_Devices, p.266), (Semiconductor_Devices, p.348), (Semiconductor_Devices, p.326) |
| med_dc_max_power | medium | Fiore_DC_Electrical_Circuit_Analysis.pdf | [188, 190] | HIT | 1 | (DC_Electrical_Circuit_Analysis, p.190), (DC_Electrical_Circuit_Analysis, p.191), (DC_Electrical_Circuit_Analysis, p.361), (DC_Electrical_Circuit_Analysis, p.188), (DC_Electrical_Circuit_Analysis, p.190) |
| hard_dc_load_drop | hard | Fiore_DC_Electrical_Circuit_Analysis.pdf | [171, 173] | MISS | - | (Semiconductor_Devices, p.78), (Semiconductor_Devices, p.78), (Semiconductor_Devices, p.255), (Semiconductor_Devices, p.380), (Semiconductor_Devices, p.130) |
| hard_semi_beta_hfe | hard | Fiore_Semiconductor_Devices.pdf | [94, 116] | HIT | 2 | (Semiconductor_Devices, p.288), (Semiconductor_Devices, p.94), (Semiconductor_Devices, p.99), (Semiconductor_Devices, p.277), (Semiconductor_Devices, p.158) |
| hard_dc_series_parallel | hard | Fiore_DC_Electrical_Circuit_Analysis.pdf | [138, 139] | HIT | 2 | (DC_Electrical_Circuit_Analysis, p.140), (DC_Electrical_Circuit_Analysis, p.138), (DC_Electrical_Circuit_Analysis, p.143), (DC_Electrical_Circuit_Analysis, p.143), (DC_Electrical_Circuit_Analysis, p.170) |
| hard_semi_qpoint_shift | hard | Fiore_Semiconductor_Devices.pdf | [116, 117, 127] | HIT | 5 | (Semiconductor_Devices, p.182), (Semiconductor_Devices, p.202), (Semiconductor_Devices, p.232), (Semiconductor_Devices, p.215), (Semiconductor_Devices, p.117) |
| num_dc_series_current | numerical | Fiore_DC_Electrical_Circuit_Analysis.pdf | [83, 84] | MISS | - | (DC_Electrical_Circuit_Analysis, p.316), (DC_Electrical_Circuit_Analysis, p.149), (DC_Electrical_Circuit_Analysis, p.89), (DC_Electrical_Circuit_Analysis, p.186), (DC_Electrical_Circuit_Analysis, p.145) |
| num_dc_voltage_divider | numerical | Fiore_DC_Electrical_Circuit_Analysis.pdf | [83, 91] | MISS | - | (Semiconductor_Devices, p.128), (Semiconductor_Devices, p.129), (Semiconductor_Devices, p.44), (DC_Electrical_Circuit_Analysis, p.273), (DC_Electrical_Circuit_Analysis, p.117) |
| num_dc_rc_tau | numerical | Fiore_DC_Electrical_Circuit_Analysis.pdf | [276, 279] | HIT | 5 | (DC_Electrical_Circuit_Analysis, p.275), (Semiconductor_Devices, p.68), (DC_Electrical_Circuit_Analysis, p.280), (DC_Electrical_Circuit_Analysis, p.281), (DC_Electrical_Circuit_Analysis, p.276) |
