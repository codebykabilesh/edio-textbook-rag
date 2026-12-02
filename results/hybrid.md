# Retrieval Evaluation (hybrid, k=5)

## Overall

| Metric | Value |
|---|---:|
| Top-5 Hit Rate | 11/15 (73.3%) |
| Mean Reciprocal Rank (MRR@5) | 0.5189 |

## Hit Rate by Difficulty Tier

| Tier | Hits | Total | Hit Rate | MRR |
|---|---:|---:|---:|---:|
| easy | 4 | 4 | 100.0% | 0.8000 |
| medium | 2 | 4 | 50.0% | 0.3750 |
| hard | 4 | 4 | 100.0% | 0.7083 |
| numerical | 1 | 3 | 33.3% | 0.0833 |

## Hit Rate by Book

| Book | Hits | Total | Hit Rate | MRR |
|---|---:|---:|---:|---:|
| Fiore_DC_Electrical_Circuit_Analysis.pdf | 7 | 9 | 77.8% | 0.4944 |
| Fiore_Semiconductor_Devices.pdf | 4 | 6 | 66.7% | 0.5556 |

## Per-Question Results

| ID | Tier | Book | Expected Pages | Hit | Rank | Top-5 (Book, Page) |
|---|---|---|---|---|---:|---|
| easy_dc_kcl | easy | Fiore_DC_Electrical_Circuit_Analysis.pdf | [115] | HIT | 1 | (DC_Electrical_Circuit_Analysis, p.115), (DC_Electrical_Circuit_Analysis, p.82), (DC_Electrical_Circuit_Analysis, p.115), (DC_Electrical_Circuit_Analysis, p.117), (DC_Electrical_Circuit_Analysis, p.117) |
| easy_semi_depletion | easy | Fiore_Semiconductor_Devices.pdf | [30] | HIT | 1 | (Semiconductor_Devices, p.30), (Semiconductor_Devices, p.32), (Semiconductor_Devices, p.267), (Semiconductor_Devices, p.31), (Semiconductor_Devices, p.30) |
| easy_semi_zener | easy | Fiore_Semiconductor_Devices.pdf | [47, 78] | HIT | 1 | (Semiconductor_Devices, p.47), (Semiconductor_Devices, p.49), (Semiconductor_Devices, p.78), (Semiconductor_Devices, p.47), (Semiconductor_Devices, p.48) |
| easy_dc_rc_tau | easy | Fiore_DC_Electrical_Circuit_Analysis.pdf | [276, 277] | HIT | 5 | (DC_Electrical_Circuit_Analysis, p.279), (DC_Electrical_Circuit_Analysis, p.275), (DC_Electrical_Circuit_Analysis, p.278), (DC_Electrical_Circuit_Analysis, p.280), (DC_Electrical_Circuit_Analysis, p.276) |
| med_dc_parallel_r | medium | Fiore_DC_Electrical_Circuit_Analysis.pdf | [113] | HIT | 2 | (DC_Electrical_Circuit_Analysis, p.118), (DC_Electrical_Circuit_Analysis, p.113), (DC_Electrical_Circuit_Analysis, p.112), (DC_Electrical_Circuit_Analysis, p.140), (DC_Electrical_Circuit_Analysis, p.124) |
| med_semi_silicon_07v | medium | Fiore_Semiconductor_Devices.pdf | [32] | MISS | - | (Semiconductor_Devices, p.34), (Semiconductor_Devices, p.33), (Semiconductor_Devices, p.81), (Semiconductor_Devices, p.39), (Semiconductor_Devices, p.84) |
| med_semi_jfet_mosfet | medium | Fiore_Semiconductor_Devices.pdf | [326] | MISS | - | (Semiconductor_Devices, p.296), (Semiconductor_Devices, p.327), (Semiconductor_Devices, p.325), (Semiconductor_Devices, p.267), (Semiconductor_Devices, p.348) |
| med_dc_max_power | medium | Fiore_DC_Electrical_Circuit_Analysis.pdf | [188, 190] | HIT | 1 | (DC_Electrical_Circuit_Analysis, p.190), (DC_Electrical_Circuit_Analysis, p.172), (DC_Electrical_Circuit_Analysis, p.188), (Semiconductor_Devices, p.241), (DC_Electrical_Circuit_Analysis, p.188) |
| hard_dc_load_drop | hard | Fiore_DC_Electrical_Circuit_Analysis.pdf | [171, 173] | HIT | 2 | (Semiconductor_Devices, p.380), (DC_Electrical_Circuit_Analysis, p.171), (Semiconductor_Devices, p.252), (Semiconductor_Devices, p.205), (Semiconductor_Devices, p.255) |
| hard_semi_beta_hfe | hard | Fiore_Semiconductor_Devices.pdf | [94, 116] | HIT | 3 | (Semiconductor_Devices, p.100), (Semiconductor_Devices, p.288), (Semiconductor_Devices, p.94), (Semiconductor_Devices, p.288), (Semiconductor_Devices, p.99) |
| hard_dc_series_parallel | hard | Fiore_DC_Electrical_Circuit_Analysis.pdf | [138, 139] | HIT | 1 | (DC_Electrical_Circuit_Analysis, p.138), (DC_Electrical_Circuit_Analysis, p.140), (DC_Electrical_Circuit_Analysis, p.140), (DC_Electrical_Circuit_Analysis, p.143), (DC_Electrical_Circuit_Analysis, p.142) |
| hard_semi_qpoint_shift | hard | Fiore_Semiconductor_Devices.pdf | [116, 117, 127] | HIT | 1 | (Semiconductor_Devices, p.127), (Semiconductor_Devices, p.117), (Semiconductor_Devices, p.232), (Semiconductor_Devices, p.215), (Semiconductor_Devices, p.182) |
| num_dc_series_current | numerical | Fiore_DC_Electrical_Circuit_Analysis.pdf | [83, 84] | MISS | - | (DC_Electrical_Circuit_Analysis, p.149), (DC_Electrical_Circuit_Analysis, p.151), (DC_Electrical_Circuit_Analysis, p.88), (DC_Electrical_Circuit_Analysis, p.316), (DC_Electrical_Circuit_Analysis, p.144) |
| num_dc_voltage_divider | numerical | Fiore_DC_Electrical_Circuit_Analysis.pdf | [83, 91] | MISS | - | (Semiconductor_Devices, p.128), (Semiconductor_Devices, p.129), (Semiconductor_Devices, p.169), (Semiconductor_Devices, p.124), (DC_Electrical_Circuit_Analysis, p.273) |
| num_dc_rc_tau | numerical | Fiore_DC_Electrical_Circuit_Analysis.pdf | [276, 279] | HIT | 4 | (DC_Electrical_Circuit_Analysis, p.281), (Semiconductor_Devices, p.422), (Semiconductor_Devices, p.68), (DC_Electrical_Circuit_Analysis, p.276), (DC_Electrical_Circuit_Analysis, p.275) |
