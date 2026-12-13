# Methods

This document defines the two statistics FrictionBand computes, the filters applied to the data, the regimes compared, and the inference procedure. The definitions follow the pilot scripts (`pilot/scripts/test_a.py` and `pilot/scripts/pilot_analysis.py`), which the library's `study` package reimplements.

Both tests are model-free. Neither uses an option-pricing model or a volatility estimate. Both use daily closing prices only.

## Notation

| Symbol | Meaning |
|---|---|
| $S$ | Index level on the expiry day (Test A) |
| $K$ | Strike price |
| $C(K)$, $P(K)$ | Closing price of the call and the put at strike $K$ |
| $F$ | Closing price of the Nifty future (Test B) |
| $r$ | Annual interest rate, continuously compounded (default 0.055) |
| $T$ | Time to expiry in years, calendar days divided by 365 |
| $\tau$ | One old exercise-tax charge in index points, $\tau = 0.00125 \times S$ |

## Test A: the exercise tax and the box spread

### The rule change

Until 31 August 2019 the buyer of an exercised option paid STT of 0.125% of the settlement price, that is, of full contract value. From 1 September 2019 the base became intrinsic value. At Nifty 11,000 the old charge is about 14 points per unit, and at Bank Nifty 28,000 about 35 points.

A box made of a long call at $K_1$ and a long put at $K_2$, with $K_1 < S < K_2$, pays exactly $K_2 - K_1$ at expiry. Before the change both legs finished in the money and both were taxed on full contract value, so a box held to expiry was worth up to $2\tau$ less than its payoff.

### Index level

The index level is needed only to select legs by depth and to scale the result. It is obtained in this order:

1. The settlement price of the future that expires on the same day (in the old file format this is the final settlement price).
2. If no such future exists or its settlement price is not positive, a level implied from the option chain: among strikes where both the call and the put traded that day, take the five with the smallest $|C - P|$, compute $K + C - P$ for each, and use the median.

If neither gives a positive level the expiry is dropped.

### Leg filters

Legs are taken from the chain of index options (Bank Nifty and Nifty) that expire on the day itself, using that day's closing prices. The depth of a leg is $S - K$ for a call and $K - S$ for a put. A leg is kept when all of the following hold:

- its depth lies inside the chosen depth band;
- at least 100 contracts traded that day;
- its closing price is positive.

| Depth band | Lower limit | Upper limit | Use |
|---|---|---|---|
| Main | $3\tau$ | 2.5% of $S$ | All headline results |
| Near | $1\tau$ | $3\tau$ | Robustness |
| Deep | 2.5% of $S$ | 5% of $S$ | Robustness |

The main band can include strikes that the "do not exercise" facility covered (see Regimes below), but for them the facility changes nothing. Abandoning an option pays only when its intrinsic value is below the tax, and every main-band leg is at least $3\tau$ deep, so exercising and paying the tax beats abandoning.

### Box discount

Let $\mathcal{C}$ be the set of calls and $\mathcal{P}$ the set of puts that pass the filters. The box discount, in index points, is

$$
B = \overline{K}_{\mathcal{P}} - \overline{K}_{\mathcal{C}} - \overline{C} - \overline{P}
$$

where bars denote simple means over the legs kept. In plain text: `B = mean(put strikes) - mean(call strikes) - mean(call closes) - mean(put closes)`.

For a single pair this is $B = (K_2 - K_1) - [C(K_1) + P(K_2)]$. It equals the average call discount to intrinsic value, $S - K - C$, plus the average put discount, $K - S - P$. The index level cancels in the sum, so no settlement price enters $B$ itself. A positive $B$ means the box closed below its guaranteed payoff.

An expiry is kept only if at least one call and one put pass the main-band filters.

### Capitalised share

$$
s = \frac{B}{2\tau} = \frac{B}{2 \times 0.00125 \times S}
$$

An option writer would buy back at intrinsic value, while a holder facing the tax would sell down to intrinsic value minus $\tau$. Each leg should therefore close between those two prices, $B$ should lie between 0 and $2\tau$, and $s$ between 0 and 1. A share of 1 means the tax is fully capitalised into price; a share of 0 means none of it is. The denominator uses the old rate in every regime, so $s$ after the change is the discount measured in the same units, not a share of the new tax.

### Open-interest run-off

The second outcome uses quantities only. For one index and one expiry, let the prior day be the latest trading day before expiry that is present in the data (files within six calendar days of expiry are read). Strikes are selected by depth on the expiry day:

- in the money: depth between $1\tau$ and 2.5% of $S$;
- out of the money: the mirror image, that is, depth between $-2.5\%$ of $S$ and $-1\tau$.

Over the selected strikes that had positive open interest on the prior day,

$$
R = \frac{\sum \text{open interest at the expiry close}}{\sum \text{open interest on the prior day}}
$$

giving $R_{\text{ITM}}$ and $R_{\text{OTM}}$. The statistic used for inference is the log gap

$$
G = \ln\left(\frac{R_{\text{ITM}}}{R_{\text{OTM}}}\right)
$$

computed when both ratios are positive. If holders sell in-the-money options before the close to avoid the exercise tax, $R_{\text{ITM}}$ is low under the old rule and rises after the change, while $R_{\text{OTM}}$ should not move.

### Regimes

| Regime | Dates | Exercise tax base | "Do not exercise" facility |
|---|---|---|---|
| 1 | Before 31 August 2017 | Contract value | Not available |
| 2 | 31 August 2017 to 31 August 2019 | Contract value | Available for the three in-the-money strikes nearest settlement |
| 3 | From 1 September 2019 | Intrinsic value | Available until 13 October 2021, then withdrawn for index options |

The facility covered cash-settled equity options, index options included, from the August 2017 expiry (SEBI board memorandum, October 2022, para 2.1). NSE Clearing withdrew it from 14 October 2021 (circular NCL/CMPT/49775) and restored it from 28 April 2022 for stock options only (NCL/CMPT/51971).

The event date is 1 September 2019. The main window is 1 March 2019 to 29 February 2020. The full sample (January 2017 to December 2021) is the robustness check, because liquidity changed during 2020–21.

### Dose

Bank Nifty's tax in points is about 2.5 times Nifty's, because the tax is a percentage of the index level. Within the taxed period the dose check is the ordinary least-squares slope of $B$ on $2\tau$, both in points, across all pre-change index-expiries. A slope close to the mean share, with a small intercept, indicates that the discount scales with the tax. In the full sample the slope is 0.44 with an intercept of 1.8 points (193 observations).

## Test B: the futures tax and the synthetic future

### The rule change

Only the seller of a future pays STT on traded value. On 1 April 2026 the rate rose from 0.02% to 0.05%, which at Nifty 25,000 is a rise from 5.0 to 12.5 points. A synthetic future (long call, short put at one strike) has the same payoff, and selling it costs STT on the call premium only, well under one point.

### Daily statistic

For each trading day, using Nifty rows only:

1. Choose the futures expiry: the nearest one with between 8 and 45 calendar days to expiry. $F$ is its closing price.
2. Choose strikes: options with the same expiry whose strike is within 1% of $F$, where the call and the put each traded at least 500 lots that day.
3. For each such strike compute the gap

$$
W_K = F - \left[ K + e^{rT}\,(C(K) - P(K)) \right]
$$

4. Require at least three strikes. Take the median of $W_K$ across strikes and scale it to a common index level: $W = \text{median}_K(W_K) \times 25{,}000 / F$.

The cross-strike spread reported with each day is the interquartile range of $W_K$, scaled the same way. It is a measure of noise in that day's value.

A positive $W$ means the future is rich relative to the synthetic; a negative $W$ means it is cheap.

### Comparison

Days before 1 April 2026 are the pre period and days on or after it the post period. The 10th, 20th, 50th, 80th and 90th percentiles of $W$ are computed in each period by linear interpolation between order statistics. The reported shifts are post minus pre at the 20th, 50th and 80th percentiles.

Two summaries of those shifts appear in the project's sources, and they answer different questions:

- The pilot script prints the shift at the 80th percentile minus the shift at the 20th. A parallel move of the whole distribution cancels in this difference, so it measures how much the band widened, on whichever side.
- The proposal's design sums the two shifts. A symmetric widening cancels in the sum, so what remains is a one-sided move.

Both can be read directly from the table of shifts, and the documentation reports the three shifts rather than either summary.

The default interest rate is 5.5% a year. The pilot repeated the calculation at 4.5% and 6.5% and the result did not change.

### Statutory bounds

The bounds on $W$ below are computed by `frictionband.costs.parity_bounds` for an at-the-money pair at Nifty 25,000 with call and put premiums of 400, held to expiry, on 31 March 2026 and 1 April 2026. They count every statutory charge on each traded leg (STT, exchange charge, SEBI fee, investor-protection levy and stamp duty) and exclude GST, brokerage, spreads and margin funding. They are written to `web/public/data/test_b.json` by `fb export`.

| Assumption about a long future held to expiry | Period | Futures-cheap bound | Futures-rich bound |
|---|---|---|---|
| Not taxed at final settlement | Before 1 April 2026 | −2.2 | +6.7 |
| | From 1 April 2026 | −2.5 | +14.5 |
| Taxed on exit like a sale | Before 1 April 2026 | −7.2 | +6.7 |
| | From 1 April 2026 | −15.0 | +14.5 |

The second pair of rows subtracts the futures tax in points (5.0, then 12.5) from the futures-cheap bound. An earlier hand calculation that counted only taxes and exchange charges gave −1.6 and −1.9 for the first pair. Which assumption is correct is an open statutory question; see [limitations.md](limitations.md).

## Placebo-date inference

### Procedure

The procedure is applied to the box share $s$ and to the open-interest log gap $G$.

1. Reduce the data to one value per expiry date, the mean across the indices that expire on that date.
2. For a break at position $i$ in the dated series and a window of $n = 20$ expiries, define the shift as the mean of the $n$ values before the break minus the mean of the $n$ values from the break onward:

$$
\Delta_i = \frac{1}{n}\sum_{j=i-n}^{i-1} x_j \;-\; \frac{1}{n}\sum_{j=i}^{i+n-1} x_j
$$

3. The real break $i^*$ is the first expiry on or after 1 September 2019.
4. A placebo break is any other position that has 20 expiries on each side and whose 40-expiry window lies entirely before or entirely after the real break, so that every placebo compares expiries within one tax regime.
5. With $N$ placebo shifts, the p-value is

$$
p = \frac{1 + \#\{\,i : |\Delta_i| \ge |\Delta_{i^*}|\,\}}{1 + N}
$$

6. The number of non-overlapping windows is $\lfloor i^*/2n \rfloor + \lfloor (M - i^*)/2n \rfloor$ for a series of $M$ dates. This is reported next to the p-value as the count of independent comparisons.

In the full sample $N = 183$, so the smallest p-value the test can return is $1/184 = 0.0054$, and there are 6 non-overlapping windows. The shift at the 31 August 2017 opt-out date is computed the same way and reported separately.

### Why ordinary clustered standard errors are not used

Each test has one event date, and the observations on either side of it are serially correlated. The project's power simulation found that clustered standard errors reject a true null far too often in that setting. The Welch statistics printed by the scripts treat expiries or days as independent and are shown for description only. The placebo ranking asks a narrower question that the data can answer: is the shift at the real date larger than the shift at every other date inside a single tax regime?

The placebo test has its own limit. Adjacent placebo windows share most of their observations, so the 183 placebo shifts are far from independent.

## How to read each outcome

### Test A

| Pattern in the data | Reading |
|---|---|
| $s$ positive before the change and near zero after; discount in points larger for Bank Nifty in proportion to the tax; no placebo date close; $R_{\text{ITM}}$ low before and higher after, $R_{\text{OTM}}$ unchanged | The exercise tax bound at the margin and was capitalised into price. The size of $s$ is the capitalised share. |
| $s$ near 1 before the change | Full capitalisation: price settled at what holders would accept. |
| $s$ near 0.5 before the change | Price settled about midway between what holders would accept and what writers would pay. |
| $s$ near zero before and after | The statutory tax was not the binding cost. Report the smallest shift the data could have detected. |
| $s$ positive both before and after, on the same strikes | A liquidity discount on in-the-money options, not a tax effect. |
| Shifts of similar size at placebo dates, or in out-of-the-money strikes | A volatility or liquidity artefact, not a tax effect. |
| A shift at 31 August 2017 for deep strikes | Would contradict the expectation that the opt-out facility does not matter for deep strikes. |

### Test B

| Pattern in the data | Reading |
|---|---|
| Upper percentiles of $W$ rise after the change, lower percentiles unchanged | The seller's tax binds and the future trades richer, as the proposal first predicted. |
| Lower percentiles fall by about 7.5 points, upper percentiles unchanged | Consistent with a long future also bearing the tax on exit. This reading requires the statutory point to be confirmed. |
| Both sides widen | A volatility or liquidity shock, not a tax effect. |
| No shift within the stated detection limit | Statutory tax is not the binding cost; spreads and margin funding set the band. Report "shifts above X points are ruled out". |
| A shift of similar size at placebo dates, or in box spreads (which have no futures leg) | An artefact, not a tax effect. |

## Planned design and what is implemented

The proposal's design section and the scripts that produced the results differ in several places. The implemented choices are the ones documented above.

| Item | Proposal design | As run |
|---|---|---|
| Test A depth cap (main band) | 5% of the index | 2.5% of the index |
| Test A sample end | September 2021 | December 2021 |
| Test A estimate | Regression with index and expiry-type fixed effects and controls for India VIX and the day's range | Group means and medians of $s$; least-squares dose slope; no controls |
| Test A inference | Cluster by expiry date; placebo breaks at September 2018 and February 2019; drop the September 2019 expiries | Placebo ranking over every within-regime break date; September 2019 expiries kept |
| Test B days to expiry | 6–30 trading days | 8–45 calendar days |
| Test B estimate | Quantile regressions at the 80th and 20th percentiles with India VIX and days to expiry | Unconditional percentile differences; no controls |
| Test B inference | Placebo-date ranking, with data back to 2019 for at least ten non-overlapping windows | Naive Welch statistic only |
| Test B quantities | Monthly turnover and open interest, with placebo dates | Daily futures and options units traded in the sample window |
