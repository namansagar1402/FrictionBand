# Test A robustness checks

**Note, 2026-11-25: open-interest checks re-run on the corrected panel.** For four index-expiries around Diwali (BANKNIFTY 2017-10-18 and 2018-11-06, BANKNIFTY and NIFTY 2021-11-03) the panel lacked the trading day before expiry, so the open-interest measure compared the expiry close with a chain 5 or 6 calendar days older. The three missing days (2017-10-17, 2018-11-05, 2021-11-02) are now in the panel, and an expiry whose nearest earlier panel day is more than 4 calendar days before it now gets no open-interest values. The open-interest figures below replace the earlier ones. The box discount at the expiry close does not use the day before, so the box figures are unchanged except check 9, whose day-before comparison now covers all 437 index-expiries instead of 433 (check 6a's index-move cutoff moved from 1.9400% to 1.9373% and drops the same 43 index-expiries).

437 index-expiries with a usable index level, 2017-01-05 to 2021-12-30; 120 have an expiring future (exact settlement). Box share = box discount / two old tax charges (1.0 = fully capitalised); main band = legs 3 tax charges to 2.5% of the index in the money, each leg >= 100 contracts. Pre = expiry before 1 Sep 2019. Rows are index-expiries unless marked date-level (mean across indices per expiry date). Bootstrap: moving blocks of 4 expiry dates, 2000 resamples, seed 20190901.

Cross-check against the saved pilot output test_a_full.csv (written before the correction above, so its open-interest values for the affected index-expiries are the old ones):

- share_main: 437 index-expiries are in both this run and test_a_full.csv; 0 differ by more than 0.0001, largest absolute difference 0.00005; 0 only in the saved file, 0 only here.
- oi_log_gap: 437 index-expiries are in both this run and test_a_full.csv; 4 differ by more than 0.0001 (BANKNIFTY 2017-10-18, BANKNIFTY 2018-11-06, BANKNIFTY 2021-11-03, NIFTY 2021-11-03), largest absolute difference 1.30779; 0 only in the saved file, 0 only here.

## Box discount

### Baseline, all index-expiries

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| box discount / two tax charges | 193 | 0.479 | 0.458 | 1.000 | 244 | 0.062 | 0.020 | 0.693 |

Before and after the change - box discount / two tax charges: mean 0.479 before (median 0.458, n = 193) and 0.062 after (median 0.020, n = 244).

### Check 1: volume threshold on each leg

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| each leg >= 50 contracts | 193 | 0.475 | 0.462 | 0.995 | 244 | 0.062 | 0.019 | 0.680 |
| each leg >= 100 contracts (baseline) | 193 | 0.479 | 0.458 | 1.000 | 244 | 0.062 | 0.020 | 0.693 |
| each leg >= 500 contracts | 192 | 0.482 | 0.453 | 1.000 | 244 | 0.062 | 0.019 | 0.676 |
| each leg >= 2000 contracts | 190 | 0.485 | 0.464 | 1.000 | 244 | 0.062 | 0.018 | 0.693 |

Pre-change means are 0.475 to 0.485 (medians 0.453 to 0.464) and post-change means 0.062 to 0.062 (medians 0.018 to 0.020); pre is above post, as predicted, in mean in 4 and in median in 4 of 4 rows with data on both sides.

### Check 2: leg-depth bands

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| 1-2 tax charges | 18 | 0.265 | 0.241 | 1.000 | 38 | -0.030 | -0.020 | 0.237 |
| 2-3 tax charges | 10 | 0.472 | 0.414 | 1.000 | 30 | 0.093 | 0.021 | 0.800 |
| 3-5 tax charges | 67 | 0.530 | 0.452 | 1.000 | 132 | 0.088 | 0.037 | 0.780 |
| 5-8 tax charges | 165 | 0.510 | 0.469 | 1.000 | 205 | 0.075 | 0.018 | 0.707 |
| 2.5-5% of index | 127 | 0.357 | 0.374 | 0.953 | 231 | 0.012 | 0.006 | 0.524 |

Pre-change means are 0.265 to 0.530 (medians 0.241 to 0.469) and post-change means -0.030 to 0.093 (medians -0.020 to 0.037); pre is above post, as predicted, in mean in 5 and in median in 5 of 5 rows with data on both sides.

### Check 3a: each index separately

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | 139 | 0.472 | 0.444 | 1.000 | 122 | 0.087 | 0.026 | 0.705 |
| NIFTY | 54 | 0.497 | 0.475 | 1.000 | 122 | 0.038 | 0.016 | 0.680 |

Pre-change means are 0.472 to 0.497 (medians 0.444 to 0.475) and post-change means 0.038 to 0.087 (medians 0.016 to 0.026); pre is above post, as predicted, in mean in 2 and in median in 2 of 2 rows with data on both sides.

### Check 3b: placebo break dates by index, window 20

| series | window | dates | real shift | largest placebo | on | placebos | rank | p |
|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | 20 | 261 | 0.488 | 0.142 | 2021-06-03 | 183 | 1 | 0.005 |
| NIFTY | 20 | 176 | 0.501 | 0.075 | 2021-04-01 | 98 | 1 | 0.010 |

The real date has the largest absolute shift in 2 of 2 computable rows (0 not computable); the weakest is NIFTY at window 20, rank 1 of 99 (p = 0.0101).

### Check 4: placebo window length, both indices

| series | window | dates | real shift | largest placebo | on | placebos | rank | p |
|---|---|---|---|---|---|---|---|---|
| both indices | 10 | 261 | 0.510 | -0.159 | 2020-03-12 | 223 | 1 | 0.004 |
| both indices | 20 | 261 | 0.495 | 0.101 | 2021-04-08 | 183 | 1 | 0.005 |
| both indices | 30 | 261 | 0.442 | 0.103 | 2021-04-01 | 143 | 1 | 0.007 |
| both indices | 40 | 261 | 0.421 | 0.072 | 2021-04-01 | 103 | 1 | 0.010 |

The real date has the largest absolute shift in 4 of 4 computable rows (0 not computable); the weakest is both indices at window 40, rank 1 of 104 (p = 0.0096).

### Check 5: monthly versus weekly-only expiries

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| monthly (expiring future in panel) | 64 | 0.489 | 0.471 | 1.000 | 56 | 0.099 | 0.028 | 0.696 |
| weekly only | 129 | 0.474 | 0.454 | 1.000 | 188 | 0.051 | 0.016 | 0.691 |

Pre-change means are 0.474 to 0.489 (medians 0.454 to 0.471) and post-change means 0.051 to 0.099 (medians 0.016 to 0.028); pre is above post, as predicted, in mean in 2 and in median in 2 of 2 rows with data on both sides.

### Check 6a: excluding high-movement expiries

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| all index-expiries (baseline) | 193 | 0.479 | 0.458 | 1.000 | 244 | 0.062 | 0.020 | 0.693 |
| drop top decile of index move (> 1.94%; 8 pre, 35 post dropped) | 185 | 0.470 | 0.452 | 1.000 | 209 | 0.046 | 0.017 | 0.684 |
| drop Mar-Jun 2020 | 193 | 0.479 | 0.458 | 1.000 | 210 | 0.055 | 0.016 | 0.676 |

Pre-change means are 0.470 to 0.479 (medians 0.452 to 0.458) and post-change means 0.046 to 0.062 (medians 0.016 to 0.020); pre is above post, as predicted, in mean in 3 and in median in 3 of 3 rows with data on both sides.

### Check 6b: post-change distribution with and without Mar-Jun 2020

| sample | n | mean | sd | min | p10 | median | p90 | max | >0 |
|---|---|---|---|---|---|---|---|---|---|
| post-change, all | 244 | 0.062 | 0.156 | -0.163 | -0.025 | 0.020 | 0.183 | 1.039 | 0.693 |
| post-change, excluding Mar-Jun 2020 | 210 | 0.055 | 0.142 | -0.082 | -0.025 | 0.016 | 0.169 | 1.002 | 0.676 |
| Mar-Jun 2020 only | 34 | 0.109 | 0.218 | -0.163 | -0.064 | 0.045 | 0.369 | 1.039 | 0.794 |

Post-change distribution by sub-period - post-change, all: mean 0.062, median 0.020, n = 244; post-change, excluding Mar-Jun 2020: mean 0.055, median 0.016, n = 210; Mar-Jun 2020 only: mean 0.109, median 0.045, n = 34.

### Check 7: narrow windows around 1 Sep 2019 (date-level)

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| last 8 / first 8 expiry dates (2019-07-11 to 2019-10-24) | 8 | 0.566 | 0.517 | 1.000 | 8 | 0.021 | 0.022 | 0.875 |
| last 12 / first 12 expiry dates (2019-06-13 to 2019-11-21) | 12 | 0.512 | 0.483 | 1.000 | 12 | 0.019 | 0.016 | 0.917 |
| last 26 / first 26 expiry dates (2019-03-07 to 2020-02-27) | 26 | 0.493 | 0.472 | 1.000 | 26 | 0.014 | 0.012 | 0.731 |

Pre-change means are 0.493 to 0.566 (medians 0.472 to 0.517) and post-change means 0.014 to 0.021 (medians 0.012 to 0.022); pre is above post, as predicted, in mean in 3 and in median in 3 of 3 rows with data on both sides.

### Check 8: call and put legs separately, against the exact settlement

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| calls only / one tax charge (monthly, exact settlement) | 64 | 0.585 | 0.496 | 0.906 | 56 | 0.093 | -0.004 | 0.500 |
| puts only / one tax charge (monthly, exact settlement) | 64 | 0.394 | 0.382 | 0.797 | 56 | 0.106 | 0.024 | 0.518 |
| box / two tax charges (monthly, exact settlement) | 64 | 0.489 | 0.471 | 1.000 | 56 | 0.099 | 0.028 | 0.696 |

Before and after the change - calls only / one tax charge (monthly, exact settlement): mean 0.585 before (median 0.496, n = 64) and 0.093 after (median -0.004, n = 56); puts only / one tax charge (monthly, exact settlement): mean 0.394 before (median 0.382, n = 64) and 0.106 after (median 0.024, n = 56); box / two tax charges (monthly, exact settlement): mean 0.489 before (median 0.471, n = 64) and 0.099 after (median 0.028, n = 56).

### Check 9: anticipation, the trading day before expiry

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| day before: four-leg box (time value netted out) | 193 | 0.403 | 0.378 | 1.000 | 244 | 0.079 | 0.031 | 0.807 |
| expiry day: four-leg box | 193 | 0.488 | 0.465 | 1.000 | 244 | 0.085 | 0.031 | 0.807 |
| day before: in-the-money call + put only (includes time value) | 193 | -0.281 | -0.080 | 0.332 | 244 | -1.692 | -0.864 | 0.004 |
| expiry day: in-the-money call + put only (baseline statistic) | 193 | 0.479 | 0.458 | 1.000 | 244 | 0.062 | 0.020 | 0.693 |

One trading day before expiry the four-leg box sold below its payoff by 0.403 of two tax charges on average before the change (median 0.378, positive on 100% of 193) and by 0.079 after (median 0.031, n = 244), against 0.488 and 0.085 at the expiry close on the same index-expiries; the two-leg statistic (mean -0.281 before, -1.692 after) is dominated by time value on that day and is not a discount measure.

### Check 10: inference without independence (date-level)

| dates pre | dates post | pre - post | boot 2.5% | boot 97.5% | NW se | NW t | Welch t |
|---|---|---|---|---|---|---|---|
| 139 | 122 | 0.412 | 0.375 | 0.442 | 0.016 | 25.542 | 26.124 |

The date-level pre-minus-post difference is +0.412; its moving-block bootstrap 95% interval [0.375, 0.442] excludes zero, and the 4-lag Newey-West t is 25.5 against 26.1 under independence.

### Check 11: dose, pre-change index-expiries (box points on two-tax points)

| statistic | n | estimate | boot 2.5% | boot 97.5% | benchmark |
|---|---|---|---|---|---|
| slope, pooled (benchmark: mean box / mean tax) | 193 | 0.441 | 0.406 | 0.484 | 0.475 |
| slope, index fixed effects (same benchmark) | 193 | 0.370 | 0.207 | 0.651 | 0.475 |
| Bank Nifty / Nifty mean discount, all pre (benchmark: tax ratio) | 193 | 2.237 | n/a | n/a | 2.366 |
| Bank Nifty / Nifty mean discount, common dates (benchmark: tax ratio) | 108 | 2.441 | 2.282 | 2.554 | 2.510 |

Each extra point of tax goes with 0.441 points of discount pooled (95% 0.406 to 0.484) and 0.370 within index (95% 0.207 to 0.651); on common dates Bank Nifty's mean discount is 2.44 times Nifty's (95% 2.28 to 2.55) against a tax ratio of 2.51.

## Check 12: open-interest outcome (log gap, in-the-money minus out-of-the-money retention)

### Baseline, all index-expiries

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| in-the-money retention | 193 | 0.123 | 0.096 | 1.000 | 244 | 0.586 | 0.534 | 1.000 |
| out-of-the-money retention | 193 | 1.785 | 1.632 | 1.000 | 244 | 1.799 | 1.393 | 1.000 |
| log gap, in minus out of the money | 193 | -2.829 | -2.866 | 0.000 | 244 | -1.046 | -0.925 | 0.000 |

Before and after the change - in-the-money retention: mean 0.123 before (median 0.096, n = 193) and 0.586 after (median 0.534, n = 244); out-of-the-money retention: mean 1.785 before (median 1.632, n = 193) and 1.799 after (median 1.393, n = 244); log gap, in minus out of the money: mean -2.829 before (median -2.866, n = 193) and -1.046 after (median -0.925, n = 244).

### Check 2: leg-depth bands

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| 1-2 tax charges | 56 | -2.762 | -2.778 | 0.018 | 133 | -1.094 | -1.136 | 0.188 |
| 2-3 tax charges | 120 | -2.671 | -2.569 | 0.050 | 129 | -1.073 | -1.030 | 0.225 |
| 3-5 tax charges | 167 | -3.351 | -3.445 | 0.012 | 225 | -1.363 | -1.346 | 0.071 |
| 5-8 tax charges | 190 | -3.372 | -3.313 | 0.000 | 238 | -1.228 | -1.188 | 0.042 |
| 2.5-5% of index | 193 | -2.149 | -2.094 | 0.000 | 244 | -0.428 | -0.249 | 0.143 |

Pre-change means are -3.372 to -2.149 (medians -3.445 to -2.094) and post-change means -1.363 to -0.428 (medians -1.346 to -0.249); pre is below post, as predicted, in mean in 5 and in median in 5 of 5 rows with data on both sides.

### Check 3a: each index separately

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | 139 | -3.019 | -3.013 | 0.000 | 122 | -1.129 | -1.020 | 0.000 |
| NIFTY | 54 | -2.341 | -2.183 | 0.000 | 122 | -0.963 | -0.859 | 0.000 |

Pre-change means are -3.019 to -2.341 (medians -3.013 to -2.183) and post-change means -1.129 to -0.963 (medians -1.020 to -0.859); pre is below post, as predicted, in mean in 2 and in median in 2 of 2 rows with data on both sides.

### Check 3b: placebo break dates by index, window 20

| series | window | dates | real shift | largest placebo | on | placebos | rank | p |
|---|---|---|---|---|---|---|---|---|
| BANKNIFTY | 20 | 261 | -1.723 | -0.642 | 2019-01-17 | 183 | 1 | 0.005 |
| NIFTY | 20 | 176 | -1.521 | 0.766 | 2019-01-31 | 98 | 1 | 0.010 |

The real date has the largest absolute shift in 2 of 2 computable rows (0 not computable); the weakest is NIFTY at window 20, rank 1 of 99 (p = 0.0101).

### Check 4: placebo window length, both indices

| series | window | dates | real shift | largest placebo | on | placebos | rank | p |
|---|---|---|---|---|---|---|---|---|
| both indices | 10 | 261 | -1.844 | -0.796 | 2017-07-13 | 223 | 1 | 0.004 |
| both indices | 20 | 261 | -1.622 | -0.634 | 2019-01-17 | 183 | 1 | 0.005 |
| both indices | 30 | 261 | -1.593 | -0.648 | 2020-11-26 | 143 | 1 | 0.007 |
| both indices | 40 | 261 | -1.573 | -0.679 | 2020-11-26 | 103 | 1 | 0.010 |

The real date has the largest absolute shift in 4 of 4 computable rows (0 not computable); the weakest is both indices at window 40, rank 1 of 104 (p = 0.0096).

### Check 5: monthly versus weekly-only expiries

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| monthly (expiring future in panel) | 64 | -2.198 | -2.097 | 0.000 | 56 | -0.934 | -0.855 | 0.000 |
| weekly only | 129 | -3.142 | -3.093 | 0.000 | 188 | -1.080 | -1.008 | 0.000 |

Pre-change means are -3.142 to -2.198 (medians -3.093 to -2.097) and post-change means -1.080 to -0.934 (medians -1.008 to -0.855); pre is below post, as predicted, in mean in 2 and in median in 2 of 2 rows with data on both sides.

### Check 6a: excluding high-movement expiries

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| all index-expiries (baseline) | 193 | -2.829 | -2.866 | 0.000 | 244 | -1.046 | -0.925 | 0.000 |
| drop top decile of index move (> 1.94%; 8 pre, 35 post dropped) | 185 | -2.806 | -2.858 | 0.000 | 209 | -0.936 | -0.861 | 0.000 |
| drop Mar-Jun 2020 | 193 | -2.829 | -2.866 | 0.000 | 210 | -0.976 | -0.864 | 0.000 |

Pre-change means are -2.829 to -2.806 (medians -2.866 to -2.858) and post-change means -1.046 to -0.936 (medians -0.925 to -0.861); pre is below post, as predicted, in mean in 3 and in median in 3 of 3 rows with data on both sides.

### Check 6b: post-change distribution with and without Mar-Jun 2020

| sample | n | mean | sd | min | p10 | median | p90 | max | >0 |
|---|---|---|---|---|---|---|---|---|---|
| post-change, all | 244 | -1.046 | 0.551 | -2.989 | -1.858 | -0.925 | -0.397 | -0.102 | 0.000 |
| post-change, excluding Mar-Jun 2020 | 210 | -0.976 | 0.522 | -2.989 | -1.704 | -0.864 | -0.367 | -0.102 | 0.000 |
| Mar-Jun 2020 only | 34 | -1.479 | 0.531 | -2.472 | -2.195 | -1.352 | -0.829 | -0.356 | 0.000 |

Post-change distribution by sub-period - post-change, all: mean -1.046, median -0.925, n = 244; post-change, excluding Mar-Jun 2020: mean -0.976, median -0.864, n = 210; Mar-Jun 2020 only: mean -1.479, median -1.352, n = 34.

### Check 7: narrow windows around 1 Sep 2019 (date-level)

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| last 8 / first 8 expiry dates (2019-07-11 to 2019-10-24) | 8 | -3.368 | -3.725 | 0.000 | 8 | -1.509 | -1.411 | 0.000 |
| last 12 / first 12 expiry dates (2019-06-13 to 2019-11-21) | 12 | -3.220 | -3.281 | 0.000 | 12 | -1.334 | -1.163 | 0.000 |
| last 26 / first 26 expiry dates (2019-03-07 to 2020-02-27) | 26 | -2.961 | -2.814 | 0.000 | 26 | -1.356 | -1.315 | 0.000 |

Pre-change means are -3.368 to -2.961 (medians -3.725 to -2.814) and post-change means -1.509 to -1.334 (medians -1.411 to -1.163); pre is below post, as predicted, in mean in 3 and in median in 3 of 3 rows with data on both sides.

### Check 8: calls and puts separately

| variant | n pre | mean pre | median pre | >0 pre | n post | mean post | median post | >0 post |
|---|---|---|---|---|---|---|---|---|
| calls only | 193 | -2.601 | -2.656 | 0.010 | 242 | -0.758 | -0.914 | 0.140 |
| puts only | 192 | -2.508 | -2.620 | 0.010 | 244 | -0.665 | -0.821 | 0.205 |

Pre-change means are -2.601 to -2.508 (medians -2.656 to -2.620) and post-change means -0.758 to -0.665 (medians -0.914 to -0.821); pre is below post, as predicted, in mean in 2 and in median in 2 of 2 rows with data on both sides.

### Check 10: inference without independence (date-level)

| dates pre | dates post | pre - post | boot 2.5% | boot 97.5% | NW se | NW t | Welch t |
|---|---|---|---|---|---|---|---|
| 139 | 122 | -1.889 | -2.050 | -1.693 | 0.099 | -19.117 | -25.331 |

The date-level pre-minus-post difference is -1.889; its moving-block bootstrap 95% interval [-2.050, -1.693] excludes zero, and the 4-lag Newey-West t is -19.1 against -25.3 under independence.

## Mechanical screen: rows with the wrong sign, an empty side, or missing a 5% threshold

- none

## Qualifications (computed from the tables above)

- Capitalisation is partial and differs by depth: the pre-change mean share runs from 0.265 (1-2 tax charges, n = 18) to 0.530 (3-5 tax charges, n = 67); it is 0.479 in the main band, not 1.
- The post-change share is small but not centred on zero: mean 0.062, median 0.020, positive on 69% of 244 index-expiries, maximum 1.039; within Mar-Jun 2020 the mean is 0.109 (n = 34).
- By leg, the pre-change discount is 0.585 of one tax charge on calls and 0.394 on puts, positive on 91% and 80% of 64 monthly index-expiries (the box on the same expiries is always positive).
- The day before expiry the pre-change four-leg discount is 0.403 of two tax charges against 0.488 at the expiry close; after the change it is 0.079 the day before, so the before/after gap that day is 0.324.
- The within-index dose slope is 0.370 with a wide interval (0.207 to 0.651); the pooled slope of 0.441 leans on the level difference between the two indices.
- box_share: the largest placebo shift reaches 31% of the real shift (both indices, window 10, 2020-03-12); with 223 overlapping placebo dates p cannot fall below 0.0045.
- oi_log_gap: the largest placebo shift reaches 50% of the real shift (NIFTY, window 20, 2019-01-31); with 98 overlapping placebo dates p cannot fall below 0.0101.
- Pre-change index-expiries by index: BANKNIFTY 139, NIFTY 54.
- Every index-expiry has a chain from within 4 calendar days before expiry (gaps of 1, 2 calendar days), so the prior-day guard on the open-interest measure removes none.

## Not computed

- Check 1 for open interest: the retention measure has no volume filter to vary.
- Check 8 for the box on weekly-only expiries: no expiring future, so no exact settlement level.
- Check 9 for open interest: needs open interest two trading days before expiry; the panel holds only the expiry day and the day before.
- Check 11 for open interest: the tax gives no points-denominated prediction for retention.
