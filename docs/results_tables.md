### Whole region

Per test winter (leave-one-winter-out). Positives = frost-risk point-nights; caught = positives on which a call was made; false calls = calls on non-positive nights. Per farmer = per grid point.

| Winter | Positives (point-nights) | Positives per farmer | Baseline caught % | Baseline false calls/farmer | Paala caught % | Paala false calls/farmer | Paala p threshold |
|---|---|---|---|---|---|---|---|
| 2017-18 | 22 | 0.24 | 4.5 | 0.18 | 13.6 | 0.23 | 0.185 |
| 2018-19 | 146 | 1.59 | 19.9 | 0.76 | 28.8 | 1.10 | 0.230 |
| 2019-20 | 75 | 0.82 | 44.0 | 1.57 | 46.7 | 1.39 | 0.205 |
| 2020-21 | 146 | 1.59 | 38.4 | 0.83 | 43.8 | 1.08 | 0.190 |
| 2021-22 | 73 | 0.79 | 57.5 | 0.41 | 54.8 | 0.36 | 0.195 |
| 2022-23 | 252 | 2.74 | 51.2 | 1.09 | 49.6 | 0.83 | 0.195 |
| 2023-24 | 15 | 0.16 | 20.0 | 1.04 | 13.3 | 0.08 | 0.280 |
| 2024-25 | 15 | 0.16 | 33.3 | 0.21 | 33.3 | 0.55 | 0.225 |
| 2025-26 | 93 | 1.01 | 54.8 | 0.82 | 35.5 | 0.49 | 0.180 |

Pooled (sums over test winters), and headline winter 2025-26:

| Scope | System | Positives/farmer/season | Caught % | Caught nights/farmer/season | False calls/farmer/season | Calls/farmer/season |
|---|---|---|---|---|---|---|
| 9 winters LOWO | Baseline (<=3 C) | 1.01 | 41.7 | 0.42 | 0.77 | 1.19 |
| 9 winters LOWO | Paala (train-matched threshold) | 1.01 | 41.7 | 0.42 | 0.68 | 1.10 |
| 9 winters LOWO | Paala p>=0.2 | 1.01 | 42.8 | 0.43 | 0.75 | 1.18 |
| 9 winters LOWO | Paala p>=0.3 | 1.01 | 21.0 | 0.21 | 0.36 | 0.58 |
| 9 winters LOWO | Paala p>=0.5 | 1.01 | 3.1 | 0.03 | 0.11 | 0.14 |
| 2025-26 headline | Baseline (<=3 C) | 1.01 | 54.8 | 0.55 | 0.82 | 1.37 |
| 2025-26 headline | Paala (train-matched threshold) | 1.01 | 35.5 | 0.36 | 0.49 | 0.85 |
| 2025-26 headline | Paala p>=0.2 | 1.01 | 35.5 | 0.36 | 0.48 | 0.84 |
| 2025-26 headline | Paala p>=0.3 | 1.01 | 26.9 | 0.27 | 0.35 | 0.62 |
| 2025-26 headline | Paala p>=0.5 | 1.01 | 0.0 | 0.00 | 0.00 | 0.00 |

Brier (pooled LOWO, all): Paala 0.0109, baseline 0/1 forecast 0.0211, climatology 0.0130; skill score vs climatology: Paala 0.164, baseline -0.627.

Bootstrap over winters (5000 resamples of the 9 test winters), Paala minus baseline: caught % 95% interval [-7.0, 5.5] percentage points; false calls/farmer/season 95% interval [-0.37, 0.15].

### Sri Ganganagar pilot points

Per test winter (leave-one-winter-out). Positives = frost-risk point-nights; caught = positives on which a call was made; false calls = calls on non-positive nights. Per farmer = per grid point.

| Winter | Positives (point-nights) | Positives per farmer | Baseline caught % | Baseline false calls/farmer | Paala caught % | Paala false calls/farmer | Paala p threshold |
|---|---|---|---|---|---|---|---|
| 2017-18 | 2 | 0.25 | 0.0 | 0.00 | 0.0 | 0.00 | 0.185 |
| 2018-19 | 28 | 3.50 | 7.1 | 0.00 | 17.9 | 0.50 | 0.230 |
| 2019-20 | 12 | 1.50 | 41.7 | 1.12 | 58.3 | 1.25 | 0.205 |
| 2020-21 | 29 | 3.62 | 20.7 | 0.88 | 37.9 | 1.12 | 0.190 |
| 2021-22 | 14 | 1.75 | 64.3 | 0.38 | 71.4 | 0.38 | 0.195 |
| 2022-23 | 51 | 6.38 | 37.3 | 0.38 | 35.3 | 1.00 | 0.195 |
| 2023-24 | 0 | 0.00 | n/a | 0.88 | n/a | 0.00 | 0.280 |
| 2024-25 | 2 | 0.25 | 0.0 | 0.25 | 0.0 | 0.38 | 0.225 |
| 2025-26 | 14 | 1.75 | 64.3 | 1.25 | 35.7 | 1.12 | 0.180 |

Pooled (sums over test winters), and headline winter 2025-26:

| Scope | System | Positives/farmer/season | Caught % | Caught nights/farmer/season | False calls/farmer/season | Calls/farmer/season |
|---|---|---|---|---|---|---|
| 9 winters LOWO | Baseline (<=3 C) | 2.11 | 32.9 | 0.69 | 0.57 | 1.26 |
| 9 winters LOWO | Paala (train-matched threshold) | 2.11 | 36.8 | 0.78 | 0.64 | 1.42 |
| 9 winters LOWO | Paala p>=0.2 | 2.11 | 39.5 | 0.83 | 0.65 | 1.49 |
| 9 winters LOWO | Paala p>=0.3 | 2.11 | 19.1 | 0.40 | 0.35 | 0.75 |
| 9 winters LOWO | Paala p>=0.5 | 2.11 | 2.6 | 0.06 | 0.12 | 0.18 |
| 2025-26 headline | Baseline (<=3 C) | 1.75 | 64.3 | 1.12 | 1.25 | 2.38 |
| 2025-26 headline | Paala (train-matched threshold) | 1.75 | 35.7 | 0.62 | 1.12 | 1.75 |
| 2025-26 headline | Paala p>=0.2 | 1.75 | 35.7 | 0.62 | 1.00 | 1.62 |
| 2025-26 headline | Paala p>=0.3 | 1.75 | 28.6 | 0.50 | 0.75 | 1.25 |
| 2025-26 headline | Paala p>=0.5 | 1.75 | 0.0 | 0.00 | 0.00 | 0.00 |

Brier (pooled LOWO, pilot): Paala 0.0203, baseline 0/1 forecast 0.0280, climatology 0.0269; skill score vs climatology: Paala 0.247, baseline -0.038.

Bootstrap over winters (5000 resamples of the 9 test winters), Paala minus baseline: caught % 95% interval [-6.7, 13.6] percentage points; false calls/farmer/season 95% interval [-0.22, 0.31].
