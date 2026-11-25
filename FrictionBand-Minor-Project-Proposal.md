# FrictionBand — Minor Project Proposal and Build Plan

Prepared 25 Nov 2026 from 26 parallel research and planning runs (literature, data, regulation, mathematics, simulation, software, website, venues, policy, red-team). Anything the research could not confirm is marked **UNVERIFIED** and collected in section 12. A pilot on 124 daily NSE files, and then the full 2017–2021 sample for Test A (522 files), have since been run; results are in section 0. Everything else below is a prediction or a published fact, not a result.

## Build status (25 Nov 2026)

The library and website described in sections 7 and 8 now exist in `frictionband/`.

| Piece | Where | State |
|---|---|---|
| Regime table | `config/regimes.toml` | Five STT regimes (2016–2026) plus exchange charges, levy, SEBI fee, stamp duty and GST; every row carries a source and a status flag |
| Cost engine and statutory bounds | `src/frictionband/costs/` | Itemised costs, parity and box bounds, exercise-or-sell |
| Ingest | `src/frictionband/ingest/` | Parsers for both NSE formats; polite downloader |
| Studies | `src/frictionband/study/` | Test A, Test B, placebo-date inference |
| Export and command line | `export.py`, `cli.py` | `fetch`, `test-a`, `test-b`, `export`, `costs`, `regimes` |
| Tests | `tests/` | 396 pass, including regression tests that rerun both studies on the downloaded files (437 Test A rows, 81 Test B rows). An independent code review found one high-severity and several medium issues; all but one are fixed (the rate table is not yet packaged for a non-editable install) |
| Figures | `tools/make_figures.py`, `reports/figures/` | Eight figures with captions |
| Website | `web/` | Overview, evidence, cost calculator, methods; 35 tests; builds to a static `dist/` |
| Documentation | `README.md`, `docs/` | Methods, data, regimes, limitations |
| Robustness | `pilot/out/robustness/` | Twelve checks on Test A |

Differences from the plan in sections 7 and 8: the runtime uses only the Python standard library, so the regime table is TOML instead of YAML and there is no DuckDB or pydantic; the website uses hand-written CSS instead of Tailwind and has a cost calculator and exercise-trap replay instead of a per-contract band ladder. Not yet done: contract-note reconciliation (needs real contract notes), linting and type-checking (ruff and mypy are not installed), and a public deployment.

## 0. Pilot results (run 25 Nov 2026)

Data: 43 expiry-day files from April 2019 – January 2020 (old format) and 81 daily files from December 2025 – January 2026 and 9 April – 5 June 2026 (UDiFF), all from NSE's public archive. Code is in `pilot/scripts/`, outputs in `pilot/out/`. Closing prices only; comparisons of means use a naive Welch statistic that ignores serial correlation. These are pilot numbers, not final estimates.

### Test A: the box discount fell to about zero on the exact date

Expiry-day box discount in index points (positive means the box closed below its guaranteed payoff). Legs in the money by 3 old tax charges to 2.5% of the index, at least 100 contracts traded.

| Index | Period | Expiries | Mean | Median | Share positive | Mean ÷ two tax charges |
|---|---|---|---|---|---|---|
| Bank Nifty | Before 1 Sep 2019 | 22 | 36.5 | 35.7 | 100% | 0.49 |
| Bank Nifty | After | 20 | 1.3 | 1.0 | 70% | 0.02 |
| Nifty | Before 1 Sep 2019 | 22 | 14.8 | 14.0 | 100% | 0.52 |
| Nifty | After | 20 | 0.6 | 0.5 | 85% | 0.02 |

- **Sharp break.** Bank Nifty: 35.6 on 29 Aug 2019, 0.5 on 5 Sep 2019. Nifty: 12.1, then 0.5.
- **No overlap.** The smallest pre-change discount (23.9 Bank Nifty, 9.9 Nifty) exceeds the largest post-change one (13.6 and 2.8). Welch t is about 15 and 16.
- **Dose matches.** Bank Nifty's discount is 2.47 times Nifty's; the tax in points was 2.5 times larger.
- **About half the tax was capitalised.** The discount is close to one tax charge where two would be full capitalisation, consistent with price settling midway between what holders would accept and what writers would pay.
- **Liquidity is not the explanation.** The same strikes show a discount of about one point after the change.

### Test A, full sample: January 2017 – December 2021

Every weekly expiry day and the trading day before it: 522 files, 437 index-expiries (261 Bank Nifty, 176 Nifty). Code in `pilot/scripts/test_a.py`, results in `pilot/out/test_a_full.csv`.

**Outcome 1: box discount as a share of two old tax charges** (1.0 would be full capitalisation)

| Regime | Index | Expiries | Mean | Median | Share positive |
|---|---|---|---|---|---|
| Taxed on contract value, no opt-out (to Aug 2017) | Bank Nifty | 34 | 0.49 | 0.48 | 100% |
| | Nifty | 7 | 0.40 | 0.44 | 100% |
| Taxed on contract value, opt-out available (to Aug 2019) | Bank Nifty | 105 | 0.47 | 0.43 | 100% |
| | Nifty | 47 | 0.51 | 0.48 | 100% |
| Taxed on intrinsic value (from Sep 2019) | Bank Nifty | 122 | 0.09 | 0.03 | 70% |
| | Nifty | 122 | 0.04 | 0.02 | 68% |

| | Expiries | Mean | Median |
|---|---|---|---|
| All before 1 Sep 2019 | 193 | 0.48 | 0.46 |
| All after | 244 | 0.06 | 0.02 |
| Main window, Mar–Aug 2019 | 52 | 0.49 | |
| Main window, Sep 2019 – Feb 2020 | 52 | 0.01 | |

- **Stable for 32 months, then gone in a week.** Yearly means before the change: 0.47 (2017), 0.49 (2018), 0.48 (2019). All 193 pre-change values are positive.
- **In points:** Bank Nifty averaged 30.3 before and a median of 1.8 after; Nifty 13.5 before and a median of 0.5 after.
- **Placebo-date test.** Comparing the 20 expiries before a break with the 20 after, the shift at 1 Sep 2019 is +0.495. Across 183 placebo break dates the largest shift is +0.10, so the real date ranks first (p = 0.0054, the smallest value this test can return). Only 6 of those windows do not overlap; that is the honest count of independent comparisons.
- **The opt-out facility did not matter for deep strikes, as predicted:** the shift at 31 Aug 2017 is +0.04.
- **Dose.** Within the taxed period the discount rises 0.44 points for each point of *two* tax charges, which is about 0.88 points per point of a single charge (193 observations).
- **Leg depth.** The main band (three tax charges to 2.5% in the money) gives 0.48; nearer strikes give 0.32 and deeper, thinner strikes 0.36 with much more noise. All three fall to about zero after the change.
- **Post-change spikes.** After the change, 18 of 244 index-expiries exceed 0.25, on 14 dates, so the two periods do overlap in the full sample (smallest pre-change value 0.19, largest post-change value 1.04); the clean separation held only in the pilot window. The spikes include 12 Mar 2020, 24 Sep 2020, 15 Oct 2020 and 25 Mar 2021; both indices spike together on 4 of the 14 dates. Reading them as volatility artefacts of half-hour-average closes is an interpretation with only weak support: dropping the top decile of index-move days lowers the post-change mean from 0.062 to 0.046, and nothing was tested against a volatility series. The median stays at 0.02.

**Outcome 2: open interest left at the expiry close, as a share of the previous day's**

| Regime | Expiries | In-the-money strikes | Out-of-the-money strikes |
|---|---|---|---|
| Taxed, no opt-out | 41 | 0.16 | 1.74 |
| Taxed, opt-out available | 152 | 0.11 | 1.80 |
| Taxed on intrinsic value | 244 | 0.59 | 1.80 |

- **Holders fled in-the-money positions before the close when exercise was taxed on contract value.** About 11–16% of the previous day's open interest was left at the close before the change, against 59% after. Out-of-the-money strikes did not change.
- **Placebo-date test** on the log gap between the two: shift of −1.62 at 1 Sep 2019; largest of 183 placebos is −0.63; p = 0.0054.
- These figures are from the library after a code review found that four expiries around Diwali had used a "previous day" from the week before. Three missing files were downloaded and a guard added; the earlier figures were 0.12, 1.84, 1.82 and −0.70.
- This outcome uses no prices at all, so it is independent of any closing-price measurement issue.

**What this establishes and what it does not.** Two different outcomes, one from prices and one from quantities (measured on the same expiries, so not two independent confirmations), break on the same date, in the predicted direction, by an amount that scales with the tax, and no placebo date comes close. What remains open: closing prices are half-hour averages, not synchronous quotes; the sample gives six non-overlapping windows; standard errors treat expiries as independent; and "about half the tax" is an average that the data do not yet explain. Before publishing, verify the exact wording and date in NSE circular NSE/FATAX/41919 and repeat the prior-work search on Scopus and Google Scholar.

### Test B: a one-sided shift of the right size, on the other side

Daily median of W = futures minus option-implied forward, in points at Nifty 25,000. Monthly expiry, strikes within 1% of the future, at least 500 lots on each leg, 8–45 days to expiry.

| Period | Days | 10th pct | 20th pct | Median | 80th pct | 90th pct | Cross-strike spread |
|---|---|---|---|---|---|---|---|
| Dec 2025 – Jan 2026 | 42 | −7.8 | −7.1 | −5.0 | −2.9 | −1.4 | 1.5 |
| 9 Apr – 5 Jun 2026 | 39 | −17.5 | −14.6 | −8.3 | −2.8 | −0.7 | 3.2 |
| Shift | | | **−7.5** | −3.3 | **+0.1** | | |

- **The future trades below the synthetic, not above it**, on most days in both periods.
- **The lower part of the distribution moved by 7.5 points and the upper part did not move.** The statutory change was 7.5 points. The result is unchanged at interest rates of 4.5%, 5.5% and 6.5%.
- **This is the opposite side from the proposal's prediction, and it matches the red-team's objection.** A long future pays the tax when it is sold, so buying the cheap future and selling the synthetic also carries the futures tax. On that reading the library's cost engine puts the futures-cheap bound at about −7.2 before and −15.0 after, against observed 20th percentiles of −7.1 and −14.6. (An earlier hand calculation counting only taxes and exchange charges gave −6.6 and −14.4.)
- **It is suggestive, not established.** Daily values swing by 10–20 points from one day to the next, the cross-strike spread doubled after the change, the naive t on means is about −3, and there is one event. The gap is also more negative at longer times to expiry, which the tax alone does not explain.
- **No migration is visible in this window.** Nifty futures volume fell about 9% per day and the futures-to-options volume ratio did not change. The 52% fall reported in the press is measured to October and is not in this sample.

### Decision

**Test A is the centrepiece.** Test B becomes a second, pre-registered study with placebo-date inference, reframed as a two-sided band in which the market sits on the futures-cheap side.

### Facts about the files, confirmed by opening them

- Old format: columns as documented; expiring options show a settle price of zero on expiry day, and the expiring future's settle price is the final settlement price. Weekly expiries therefore have no settlement price in the file; the box statistic does not need one.
- UDiFF: an untraded strike carries the previous close and a theoretical settle price, so every leg must be filtered on traded volume. Volume is in lots; open interest is in units.

## 1. The idea

**Side-specific taxes should leave one-sided footprints in no-arbitrage relations.**

India's Securities Transaction Tax (STT) on derivatives is not charged per trade; it is charged per *side*. The option seller pays on premium. The option buyer pays on exercise. Only the seller of a future pays on notional. Standard no-arbitrage relations (put-call-futures parity, the box spread) assume none of this. If the tax really binds on prices, each relation should be distorted in one specific direction, by an amount that can be computed from the statute alone, and the distortion should appear or vanish on the exact date the rule changed.

Two Indian rule changes give two tests of that single principle. Neither needs a pricing model, a volatility estimate, or anything beyond free closing prices.

### Test A — the 2019 exercise tax and the box spread

Until 31 Aug 2019, a buyer whose option was exercised paid 0.125% of the *full contract value*: about 14 points per unit at Nifty 11,000 and about 35 at Bank Nifty 28,000. From 1 Sep 2019 the base became *intrinsic value*, which cut the charge to almost nothing.

A box spread (long call at K1, long put at K2, with K1 < index < K2) pays exactly K2 − K1 at expiry. Before September 2019 both legs finished in the money and both were taxed on full contract value, so a box held to expiry was worth up to two tax charges less than its payoff.

| Expiry-day observable | Before 1 Sep 2019 | After |
|---|---|---|
| Box discount, Nifty | up to about 27 points | about 0 |
| Box discount, Bank Nifty | up to about 70 points | about 0 |
| In-the-money option close versus intrinsic | below, by up to one tax charge | about equal |
| Open interest left in in-the-money strikes at the close | drains (holders sell to avoid the tax) | no special drain |

Why it is a strong test: the signal is three to four times the size of anything in 2026; the box needs no futures price and no settlement price, so timing errors cancel between call and put; Bank Nifty against Nifty is a built-in dose (the tax in points is 2.5 times larger); and there was no volatility shock on the date. The estimate is the *share* of the tax capitalised into price, between 0 and 1, because option writers would buy back at intrinsic while holders would sell down to intrinsic minus tax.

### Test B — the 2026 futures tax and the synthetic future

A Nifty future and a synthetic future (long call, short put at one strike) have the same payoff. Selling the real future now costs 0.05% of notional, about 12.5 points at Nifty 25,000. Selling the synthetic costs 0.15% of the call premium, well under one point. On 1 Apr 2026 that gap widened from about 5 points to about 12.

Define the gap W = F − [K + e^(rT)(C − P)]. Two predictions follow.

- **Quantities.** Sellers should migrate from futures to synthetics. Press reports already put index-futures turnover down 52% between March and October 2026 against 6% for index options; nobody has measured it properly.
- **Prices.** The future should trade richer against the synthetic. Statutory bounds on W for an at-the-money, 30-day pair at Nifty 25,000 (script-computed; taxes and exchange charges only, held to expiry):

| Regime | Futures-cheap bound | Futures-rich bound |
|---|---|---|
| Before 1 Oct 2024 | −1.4 | +4.7 |
| 1 Oct 2024 – 31 Mar 2026 | −1.6 | +6.7 |
| From 1 Apr 2026 | −1.9 | +14.5 |

One bound moves by about 8 points and the other by about 0.3, so the untaxed side acts as a placebo: a volatility shock widens both sides, the tax widens one.

**The pilot contradicts this table's one-sidedness (section 0).** The table assumes a long future held to expiry is *not* taxed at final cash settlement. The statute charges "sale of a futures", and no source found says whether settlement counts as a sale. In the pilot the future sits *below* the synthetic and it is the futures-cheap side that widened by 7.5 points, which is what the bounds would show if the long side also bears the futures tax on exit (about −6.6 before and −14.4 after). Treat the band as two-sided, use the box spread (no futures leg) as the placebo, and settle the statutory question from one real contract note before writing any claim.

### Why this is new

Three independent searches plus a scripted database search (OpenAlex, Crossref, arXiv) found no study of either test.

| Closest prior work | What it did | What it did not do |
|---|---|---|
| Vipul (2008), *J. Futures Markets* | Nifty put-call-futures parity net of costs, time-stamped trades | No tax event, no one-sided prediction |
| Vipul (2009), *J. Futures Markets* | Nifty box-spread efficiency | No exercise tax |
| Dixit, Singh & Vipul (2019), *J. Futures Markets* | A short-selling rule shifts one side of Nifty parity | Not a tax |
| Slivka, Aggarwal & Sisodia (2012) | Simulated hypothetical STT rates for stock-futures arbitrage | No actual tax change, no options |
| Battalio, Figlewski & Neal (2020), *Financial Analysts J.* | US in-the-money bids sit below intrinsic for liquidity reasons | The non-tax explanation Test A must rule out |
| Maheshwari & Kediya (2026, SSRN); SEBI retail F&O study (2026) | 2024–25 reforms: participation and trader losses | Not prices, not causal |
| Li & Abdullah (2012) | Implied transaction costs from Leland's model, Australia | Symmetric costs, no tax shock |

Safe wording: *"To our knowledge, no prior study uses a change in a side-specific transaction tax to test the one-sided distortion it predicts in a model-free no-arbitrage relation."* "Not found in these searches" is not proof of absence; repeat the search on Scopus and Google Scholar and keep the log.

## 2. Research purpose (synopsis-ready)

**Working title.** FrictionBand: A Dated Cost-Regime Engine and Model-Free Tests of Side-Specific Transaction Taxes in Indian Index Derivatives

**Purpose statement.** Textbook option pricing assumes no taxes or transaction costs, yet India levies a Securities Transaction Tax that falls on specific sides of specific trades, and its rates or bases changed four times between 2019 and 2026 with no open tool that tracks them by date. Whether these statutory costs actually bind on market prices has not been tested. This project builds an open, date-versioned engine of Indian derivatives trading costs and uses it to derive, for any date, the distortion that statute predicts in two model-free relations: the box spread and put-call-futures parity. It then tests those predictions on free NSE closing data around two rule changes, the September 2019 change in the exercise-tax base and the April 2026 rise in futures tax. The result shows whether, and on which side, a transaction tax is capitalised into derivative prices, which is the premise the later major project's cost-aware pricing model depends on.

**Objectives.**
1. Design and validate a date-versioned cost-regime engine for NSE index futures and options covering 2017–2026, with every rate tied to a source circular and the output reconciled against real broker contract notes.
2. Derive and implement the statutory no-arbitrage bounds for the box spread and for put-call-futures parity under each regime.
3. Test whether observed prices and open interest moved as those bounds predict around 1 September 2019 and 1 April 2026, and state in advance the smallest effect the data can detect.
4. Deliver a web tool that shows any liquid Nifty contract against its cost band on any historical date and lets the user switch tax regimes.

**Hypotheses.**
- **H1 (exercise tax).** Before 1 September 2019, expiry-day box spreads with both legs in the money closed below their payoff by a positive share of twice the exercise tax; after that date the discount is not different from zero. The discount in points is larger for Bank Nifty than Nifty in proportion to the tax.
- **H2 (futures tax).** After 1 April 2026, activity shifts from index futures toward synthetic futures, and the futures-minus-synthetic gap moves in the direction and on the side the statute predicts.
- **H3 (placebos).** Neither effect appears at placebo dates, in out-of-the-money strikes, or (for H2) in box spreads, which have no futures leg.

**What each outcome means.**
- Effect on the taxed side only: the tax binds at the margin and is capitalised into price.
- No effect within the stated detection limit: statutory tax is not the binding cost; spreads and margin funding set the band. Still a finding, reported as "shifts above X points are ruled out".
- Effect on both sides or at placebo dates: a volatility or liquidity artefact, not a tax effect.

## 3. Test design and what the data can support

### Test A (2019)

- **Sample.** Expiry days, January 2017 – September 2021. Bank Nifty weekly expiries are the spine (about 130 pre-change expiries); Nifty monthly expiries are the second series. Main window March 2019 – February 2020; the full sample is a robustness check because the 2020–21 retail boom changed liquidity.
- **Outcome.** Box discount B = (K2 − K1) − [C(K1) + P(K2)] from closing prices, restricted to legs in the money by at least three tax charges and at most 5% of the index, traded that day.
- **Estimate.** B regressed on the tax in points interacted with a pre-change indicator, with index and expiry-type fixed effects and controls for India VIX and the day's range. The coefficient is the capitalised share.
- **Second outcome.** Change in open interest from the day before expiry to expiry, in-the-money minus out-of-the-money strikes. It needs no prices at all.
- **Complication.** From 31 August 2017 a "do not exercise" facility covered the three in-the-money strikes nearest settlement, so the pure trap for barely in-the-money options existed only until then. Treat it as a third regime and keep the main test on deeper strikes.
- **Biggest threat.** Deep in-the-money closes can be thin, stale, bid-side prints. The before/after contrast removes this only if liquidity is stable, hence the narrow main window.
- **Inference.** Cluster by expiry date; placebo breaks at September 2018 and February 2019; drop the September 2019 expiries (the corporate-tax-cut rally fell on the 20th).

### Test B (2026)

- **Daily statistic.** For Nifty monthly options sharing an expiry with the near-month future, compute W at strikes within ±1% of the futures close where call and put both traded, take the median across strikes, and scale to a common index level. Keep 6–30 trading days to expiry.
- **Estimate.** Quantile regressions of the daily statistic at the 80th and 20th percentiles on a post-change indicator, India VIX and days to expiry. The sum of the two post coefficients is the one-sided shift; a symmetric widening cancels in it. Full pass-through is 7.5 points; any positive value below that is consistent with a band that binds only sometimes.
- **Windows.** Drop 1 February – 8 April 2026 (announcement to ceasefire). Stop at 31 July 2026, because the closing auction introduced on 3 August 2026 changed how closing prices form.
- **Inference.** Ordinary clustered standard errors are invalid with one event date and serially correlated days (the simulation found they reject a true null far too often). Rerun the identical pipeline at every placebo break date that sits inside one tax regime and rank the real estimate in that distribution. Extend the data back to 2019 to get at least ten non-overlapping placebo windows.
- **Dose check.** 1 April 2025 (no change), 1 October 2024 (about 1.9 points), 1 April 2026 (about 7.5 points). October 2024 is declared underpowered in advance and used for sign only; exchange charges also changed that day.
- **Quantity evidence.** Monthly turnover and open interest in index futures against at-the-money call-put pairs, with the same placebo dates.

### What the power simulation says

A Monte Carlo with assumed, not fitted, noise found:

- With last-trade-quality prices neither Test B nor the original spec's pricing regression has usable power.
- With volume-weighted closes and a band that binds often, Test B detects a full-size effect about 90% of the time with six months each side.
- The original spec's model-based pass-through regression is not identified on closing data: its smallest detectable effect is about nine times the predicted effect, because term-structure and skew shocks are five to ten times larger than the tax signal.

Published evidence adds a caution: after-cost parity violations on Nifty close within about two minutes and typical gaps are a few points, so the band probably binds only sometimes. That is why Test A, with its much larger signal, is the recommended centrepiece and Test B is pre-registered with a declared detection limit.

### Pilot gate (week 1)

Before committing, compute both statistics on a small sample: about 40 expiry days around September 2019 and about 80 trading days around April 2026. Choose the centrepiece from what the pilot shows. If neither shows measurable signal, the project is reframed as a compliance study ("how often do closing prices respect the statutory band, by regime"), and the engine and web tool stand regardless.

### Minor versus major project

| | Minor project | Major project (to May 2027) |
|---|---|---|
| Question | Does statutory tax bind on no-arbitrage relations? (model-free) | Do option prices embed hedging costs? (model-based) |
| Software | Regime engine, band calculator, web tool | Adds Leland and CRR-with-costs pricing band, implied-cost solver |
| Evidence | Tests A and B on closing data | Cross-sectional pass-through with minute data, Sensex box-spread replication |
| Paper | Conference paper | Journal paper |

The two use different methods and report different results, which keeps them clear of duplicate publication.

## 4. Statutory tax history

| Effective | Option sale (seller, on premium) | Exercised option (buyer) | Futures sale (seller, on traded value) |
|---|---|---|---|
| 1 Jun 2008 | 0.017% | 0.125% of settlement price (full contract value) | 0.017% |
| 1 Jun 2013 | 0.017% | 0.125% of settlement price | 0.01% |
| 1 Jun 2016 | 0.05% | 0.125% of settlement price | 0.01% |
| **1 Sep 2019** | 0.05% | **0.125% of intrinsic value** | 0.01% |
| 1 Apr 2023 | 0.0625% | 0.125% of intrinsic value | 0.0125% |
| 1 Oct 2024 | 0.10% | 0.125% of intrinsic value (unchanged, inferred) | 0.02% |
| **1 Apr 2026** | 0.15% | 0.15% of intrinsic value | **0.05%** |

Sources: NSE circulars NSE/FATAX/41919 (20 Aug 2019), FATAX56235 (Apr 2023, read in full), FATAX63809 (Sep 2024), FATAX73524 (31 Mar 2026); the pre-2016 rows rest on a secondary table and are UNVERIFIED against the Finance Acts. STT is charged on all sell trades, including a sale that closes a long. Proprietary traders have had no rebate since Section 88E was withdrawn in 2008. Trades on IFSC exchanges in foreign currency are outside STT (secondary source).

### Other charges

Read from a broker's live charges page and bulletins on 25 Nov 2026; the NSE circular PDFs timed out, so none of these was read from an NSE primary document.

| Charge | Futures | Options | From | To |
|---|---|---|---|---|
| NSE transaction charge (both sides) | 0.0019% of value | 0.05% of premium | 1 Apr 2023 | 31 Mar 2024 |
| | 0.00188% | 0.0495% | 1 Apr 2024 | 30 Sep 2024 |
| | 0.00173% | 0.03503% | 1 Oct 2024 | 28 Feb 2026 |
| | 0.00183% | 0.03553% | 1 Mar 2026 | current |
| Investor-protection levy (both sides) | ₹10 per crore of value | ₹50 per crore of premium | 1 Apr 2023 | 28 Feb 2026 |
| | ₹0.01 per crore | ₹0.01 per crore | 1 Mar 2026 | current |
| SEBI turnover fee (both sides) | ₹10 per crore | ₹10 per crore | 2019 (date UNVERIFIED) | current |
| Stamp duty (buyer only) | 0.002% of value | 0.003% of premium | 1 Jul 2020 | current |
| GST | 18% on brokerage, transaction charge and SEBI fee | | | current |

The March 2026 change folded the old levy into the transaction charge, so the total outflow did not change. Before October 2024 NSE used volume slabs; the rows above are the top-slab rates a retail client paid, and the lower slabs were not retrieved. Before July 2020 stamp duty varied by the client's state.

Worked check for the engine's golden tests, selling one Nifty lot (65 units) on 15 Nov 2026 at a flat ₹20 brokerage: an option at ₹150 premium costs about ₹27.70 excluding STT; a future at 25,000 costs about ₹60.61 excluding STT.

## 5. Data (all free)

| Dataset | Access | Notes |
|---|---|---|
| NSE F&O bhavcopy, UDiFF format | `https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{YYYYMMDD}_F_0000.csv.zip` | Only format since 8 Jul 2024. Options, futures and underlying price in one file. No bid/ask. Column meanings UNVERIFIED until a file is opened. |
| NSE F&O bhavcopy, old format | `https://nsearchives.nseindia.com/content/historical/DERIVATIVES/{YYYY}/{MON}/fo{DD}{MON}{YYYY}bhav.csv.zip` | Needed for Test A (2017–2021). Still served as of 25 Nov 2026 (probed for 2018, 2019 and 2024 dates). Columns: INSTRUMENT, SYMBOL, EXPIRY_DT, STRIKE_PR, OPTION_TYP, OPEN, HIGH, LOW, CLOSE, SETTLE_PR, CONTRACTS, VAL_INLAKH, OPEN_INT, CHG_IN_OI, TIMESTAMP. No underlying-price column. The server rejects HEAD requests; use GET. |
| Nifty and Bank Nifty closes | `https://nsearchives.nseindia.com/content/indices/ind_close_all_{DDMMYYYY}.csv` | Daily; probed for 2017 and 2018 dates. |
| Final settlement prices | `https://nsearchives.nseindia.com/archives/nsccl/sett/FOSett_prce_{DDMMYYYY}.csv` | File exists; contents not inspected. |
| India VIX | NSE historical VIX report | Daily. |
| 91-day T-bill yield | FBIL / RBI DBIE | Manual download. A 1% error in the rate moves W by at most 0.2 points. |
| BSE Sensex options | BSE derivatives bhavcopy (URL responds; content UNVERIFIED) | Taxed like NSE: a replication, not a control. Sensex futures are far too thin for a parity test (about 1% of index-futures turnover), so only the box spread can be replicated there. |
| GIFT Nifty (NSE IX) | nseix.com daily files (free access UNVERIFIED) | Untaxed and very liquid in futures, but USD-denominated with different settlement timing. Usable only with synchronous intraday quotes. Options have been listed since 2023, not October 2025. |
| Minute candles (optional) | Dhan Data API, about ₹499/month; Upstox expired-instruments API | No free historical bid/ask exists. |

**How closing prices are formed.** The futures close is the last-half-hour volume-weighted price, and untraded futures get a theoretical price (verified from NSE's settlement-price page). Option closes are believed to follow the same rule, with stale or theoretical values for untraded strikes (UNVERIFIED). Use the close field on every leg, require volume on every leg, and drop expiry-day rows from Test B.

**Regime breaks in the data itself.** The closing auction from 3 Aug 2026 changed index closes; a further change to settlement windows and NSE file dissemination is scheduled around 7 Dec 2026, so download the archive before then and expect paths to move.

**Download etiquette.** One request every few seconds, a browser-like User-Agent, a SHA-256 manifest, and never re-fetch a file already held. Expect about 1,240 old-format files (2017–2021) and about 715 UDiFF files (2024–2026), roughly 1.5–2.5 GB zipped, and under 1 GB once filtered to Nifty and Bank Nifty rows (estimates, not measured).

## 6. Event calendar and confounds

| Date | Event | Why it matters |
|---|---|---|
| 31 Aug 2017 | "Do not exercise" facility for close-to-money strikes | Third regime inside Test A's sample |
| 11 Feb 2019 | Nifty weekly options begin (date from memory, UNVERIFIED) | Use Bank Nifty weeklies as the spine |
| 1 Sep 2019 | Exercise STT base changes to intrinsic value | **Test A** |
| 20 Sep 2019 | Corporate-tax-cut rally | Not an expiry day; drop September 2019 expiries |
| Mar 2020 onward | COVID volatility, then retail boom | Narrow main window |
| 1 Oct 2024 | STT rise; exchange charges changed the same day | Small dose, sign check only |
| 20 Nov 2024 | One weekly expiry per exchange; larger contracts | Structural break in listed contracts |
| 1 Sep 2025 | NSE expiry day moves to Tuesday | Expiry-day effects shift weekday |
| 1 Oct – 6 Dec 2025 | Intraday position limits; F&O pre-open session | Inside Test B's pre-window |
| 30 Dec 2025 | Nifty lot 75 → 65 | Mechanical |
| 1 Feb 2026 | Budget announces the STT rise | Anticipation starts here |
| 28 Feb – 8 Apr 2026 | US–Iran war to ceasefire; India VIX about 13.7 → 22.7 | **Straddles the tax date**; excluded as a donut |
| 1 Mar 2026 | NSE transaction charges revised (rate UNVERIFIED) | Small fee change |
| 1 Apr 2026 | Futures STT 0.02% → 0.05%; option STT 0.10% → 0.15%; exercise 0.125% → 0.15% | **Test B** |
| 3 Aug 2026 | Closing auction for F&O stocks | End Test B's post-window on 31 Jul |

## 7. Software plan

One installable Python library holds all the finance; the study runner and the website are thin layers over it, so the report's numbers and the demo's numbers cannot disagree.

### Repository layout

```
frictionband/
  pyproject.toml              # uv; ruff, mypy, pytest config; `fb` CLI
  config/regimes.yaml         # dated cost regimes, one source URL per row
  config/contracts.yaml       # dated lot sizes and expiry-day history
  config/study.yaml           # filters, windows, event and placebo dates
  data/raw/  data/parquet/    # gitignored; raw is an immutable cache
  src/frictionband/
    store.py                  # DuckDB connection over Parquet
    cli.py                    # fb ingest | build-panel | study run | export
    ingest/fetch.py           # throttled downloader with sha256 manifest
    ingest/bhavcopy.py        # old and UDiFF parsers -> one schema
    ingest/market.py          # index closes, India VIX, T-bill
    ingest/filters.py         # logged filters
    costs/regime.py           # pydantic models, YAML load, date lookup
    costs/engine.py           # itemised costs per instrument, side, date
    costs/contract_note.py    # reconciliation against real broker notes
    pricing/black.py          # Black-76, implied volatility (for display)
    pricing/noarb.py          # parity gap, box discount, statutory bounds
    study/panel.py            # joins forward, rate, days to expiry, regime
    study/box2019.py          # Test A
    study/wedge2026.py        # Test B, price and quantity
    study/placebo.py          # placebo-date randomisation
    study/figures.py
    study/run.py              # one command regenerates every table and figure
  tests/{unit,property,golden}/
  web/                        # the website (section 8)
```

### Regime table as code

```yaml
regimes:
  - id: R2019B
    effective_from: 2019-09-01
    effective_to: 2023-03-31
    option:
      stt_sell_premium: 0.0005
      stt_exercise: {rate: 0.00125, base: intrinsic}   # was base: settlement
    future:
      stt_sell: 0.0001
    sources: [NSE/FATAX/41919]
```

The loader rejects date gaps, overlaps and unknown keys. The exercise-tax *base* is a field, not just a rate, because the 2019 change was a change of base.

### Core interfaces

```python
def compute_costs(instrument, side, on: date, price: float, quantity: int,
                  *, settlement: float | None = None, strike: float | None = None,
                  regimes: RegimeTable) -> CostBreakdown: ...
def parity_gap(call, put, F, K, T, r) -> float: ...
def box_discount(call_k1, put_k2, k1, k2) -> float: ...
def statutory_bounds(relation: Literal["parity", "box"], on: date, *, F, K, T, r,
                     premiums: Premiums, regimes: RegimeTable) -> tuple[float, float]: ...
def placebo_rank(estimator, panel, event: date, placebo_dates: list[date]) -> PlaceboResult: ...
def run_all(cfg_path: Path, out: Path) -> RunManifest: ...
```

### Tests that must pass

- Regime lookup is correct on each boundary day (31 Aug / 1 Sep 2019; 30 Sep / 1 Oct 2024; 31 Mar / 1 Apr 2026).
- The exercise charge on a barely in-the-money option exceeds its intrinsic value before September 2019 and never after.
- Costs are non-negative, linear in quantity, and the total equals the sum of items.
- At least five real contract notes reconcile to within ₹0.01 per line.
- With all rates set to zero, both statutory bounds collapse to zero.
- Old-format and UDiFF fixture files parse to identical canonical rows.

Tooling: pytest with hypothesis, ruff, mypy, GitHub Actions.

### Build order

| # | Milestone | Days |
|---|---|---|
| M1 | Scaffold, CI, DuckDB store | 1 |
| M2 | Bhavcopy ingest (both formats), index closes, filters | 3 |
| M3 | Pilot: box discount and parity gap on a small sample | 1 |
| — | **Pilot gate: choose the centrepiece** | |
| M4 | Regime YAML and cost engine | 2 |
| M5 | Contract-note reconciliation | 1.5 |
| M6 | Statutory bounds, Test A and Test B, placebo inference, figures | 4 |
| M7 | Snapshot export for the website | 1 |
| — | **Minor-project cut line: about 13.5 working days** | |
| M8 | Leland band, implied-cost solver | 3 |
| M9 | CRR with costs (Boyle–Vorst) | 3 |
| M10 | Pass-through regression on minute data | 4 |
| M11 | Sensex box-spread replication | 2 |

### Engineering risks

1. **NSE scraping breaks, and paths change around 7 Dec 2026.** Download early; keep raw files as an immutable, checksummed cache.
2. **Two file formats.** Detect the format from the header, not the date, and test both against fixtures.
3. **Contract metadata drift.** Lot sizes changed four times and the expiry weekday once. Read expiries from the data and lot sizes from the dated config.
4. **Stale closes.** Require traded volume on every leg and a close that differs from the previous day's.
5. **Windows.** DuckDB allows one writer; keep `data/` out of OneDrive.

## 8. Website plan

A static-first single-page app. Every chart reads precomputed JSON snapshots exported by the Python library, so the demo runs from a laptop with Wi-Fi off and no server.

**Stack.** Vite + React + TypeScript; Tailwind with shadcn/ui; Apache ECharts; TanStack Query; URL search params as the only state store, so every demo view is a shareable link; KaTeX for the methods page.

| Route | Purpose | Main content |
|---|---|---|
| `/` | The two-minute story | The principle in one sentence, the headline result, three figure cards |
| `/explorer` | One contract against its cost band | Date, expiry, strike and regime controls; band ladder; itemised cost table per side |
| `/evidence` | The research result | Box discount by expiry across the 2019 change; futures-minus-synthetic gap with statutory bounds stepping at each tax date; placebo histogram |
| `/trap` | The exercise-tax trap, replayed | Pick a pre-2019 expiry: exercise versus sell, with the tax shown in points |
| `/breakeven` | Trader tool | Strategy form; payoff chart gross versus net of costs |
| `/methods` | Method, regime table with sources, data, disclaimer | Text and formulas |

**The signature graphic** is a band ladder: a vertical rupee axis with the seller's bound on top, the frictionless value as a dashed line, and the buyer's bound below. Each wedge is stacked by cost item with the STT segment hatched. The market price is a dot labelled "inside band" or "₹x outside". When the regime switch is flipped, the old band stays as a ghost outline.

**Visual direction.** Warm off-white surface with ink text, graphite dark mode. IBM Plex Sans for interface text and IBM Plex Mono with tabular figures for numbers, formatted in `en-IN`. Seller in ochre, buyer in indigo; red and green are avoided for sides because traders read them as down and up.

**Compliance built into the design.** Historical dates only, at least 30 days behind the market; no buy or sell wording, price targets or return claims; derived values rather than raw NSE files; a fixed notice reading "Educational and research use only. Not investment advice."

**Hosting.** Cloudflare Pages free tier for the front end. No API is needed: the break-even page computes in the browser from the regime table and is tested against Python-exported cases.

**Viva fallback.** Serve the built `dist/` folder locally, self-host the fonts, rehearse with Wi-Fi off, and keep a 90-second screen recording.

| # | Milestone | Days |
|---|---|---|
| W0 | Scaffold, theme, first deploy | 0.5 |
| W1 | Types, fixtures, static data adapter | 1 |
| W2 | Explorer: controls, band ladder, cost table, regime switch | 2 |
| W3 | Evidence page and overview | 1.5 |
| — | **Minimum viable demo: day 5** | |
| W4 | Trap replay and break-even tool | 1.5 |
| W5 | Methods page, accessibility and mobile pass, offline kit | 1.5 |

**Demo script.**
1. Open the trap page on an August 2019 expiry with an option 10 points in the money: exercising costs more tax than the option is worth. Flip to September 2019 and the charge collapses.
2. Open the evidence page: the box discount sits above zero before the change and at zero after; then the 2026 chart, with the statutory bound stepping at the tax date.
3. Open the explorer on a 2026 contract and flip the regime back one step: the band narrows, the ghost outline shows the difference, and only the STT rows change.

## 9. Three-week schedule

| Week | Work | Exit test |
|---|---|---|
| 1 | Scaffold; download both archives; ingest; pilot both tests; confirm the expiry-settlement tax fact from a contract note | Pilot figures exist; centrepiece chosen |
| 2 | Regime table from circulars; cost engine; contract-note reconciliation; statutory bounds; full tests with placebo inference | One command regenerates every table and figure |
| 3 | Website to minimum viable demo; report and slides; offline rehearsal | Demo runs with Wi-Fi off |

The engine and the web tool are the guaranteed deliverables; the empirical tests are pre-specified and time-boxed.

## 10. Publication route, DTU rules and compliance

- **DTU.** The 2022 ordinance ties project grades to a Scopus/SCI journal paper or a Scopus-indexed conference paper. Whether this applies to the minor project is UNVERIFIED; the notification pages could not be read. Ask the supervisor.
- **Conferences.** INDIACom 2027 (IEEE, BVICAM New Delhi, 7–9 Apr 2027) is the only venue with an officially confirmed deadline, 7 Dec 2026, which is too soon. IEEE ICCCA 2027 is disputed between sources (one read a 15 Feb 2027 deadline on the site, another found no 2027 edition); check iccca.co.in. For any venue, confirm that past proceedings actually appear in IEEE Xplore or Scopus.
- **Journals.** Asia-Pacific Financial Markets, Journal of Emerging Market Finance and Finance Research Letters are the best fits with no fee on the subscription route; Journal of Futures Markets is the natural home if the result is strong, since the closest prior papers are there. Indexing is recalled, not checked: verify on the Scopus Sources list.
- **Software paper.** JOSS needs a repository public for six months and an AI-use disclosure, so make the repository public now. SoftwareX is nearer but charges about USD 760.

**Compliance checklist for the README.**
1. AI disclosure: name the assistant and version, state where it was used (code, documentation, drafting), and confirm the author reviewed and validated everything. No AI listed as author. IEEE, Springer Nature, Elsevier and JOSS all require this.
2. Every figure is generated by scripts in the repository directly from data; no generative-AI images.
3. Report similarity kept under 10%, against DTU's reported 20% ceiling (current validity UNVERIFIED). Write the report yourself.
4. Data sourced from NSE; raw files are not redistributed, only derived statistics and a download script. NSE's terms of use bar reproducing or distributing its content without written permission; its separate research data-sharing policy could not be read.
5. Code under MIT or Apache-2.0; the regime table under CC BY 4.0; a `CITATION.cff` and a Zenodo DOI per release.
6. Website notice as in section 8; data lagged at least 30 days (SEBI's 2025–26 education-versus-advice rules, read from secondary sources).

## 11. Viva preparation

**Opening pitch (about 70 words).** "FrictionBand is an open-source library that encodes every Indian derivatives tax and fee as a dated, source-cited regime table. From it I compute what statute alone predicts for two model-free relations, the box spread and put-call-futures parity. I then test those predictions at two rule changes, in 2019 and 2026, and report each answer with its detection limit, whichever way it comes out."

**Hardest questions.**

| Question | Honest answer |
|---|---|
| Is this more than a fee calculator? | The contribution is a versioned, source-cited regime table with a tested engine, plus bounds derived from it. The tests are clients of the library. |
| Did prices sit below intrinsic for tax or for liquidity? | Battalio, Figlewski & Neal show a liquidity discount exists. The before/after contrast on the same strikes, the Bank Nifty dose and the open-interest outcome separate the two. |
| Does the parity band even bind? | Often not; published work finds violations close in minutes. That is why the 2019 test leads and the 2026 test reports a declared detection limit. |
| How do you get inference from one event? | Placebo-date randomisation, not clustered standard errors, which the simulation showed are invalid here. |
| What about the war in March 2026? | The window from announcement to ceasefire is dropped, and the estimate contrasts the taxed and untaxed sides, which a volatility shock moves together. |
| Closing prices are not tradeable quotes. | Agreed. Closes are half-hour averages; I require volume on every leg, take medians across strikes, and state that true bounds need synchronous quotes. |

**Do not claim:** "tax incidence" without qualification; "immune to volatility" (say "robust to the volatility level"); that the October 2024 rise is a dose-response test (it is a sign check); that the tool prices "any" option (limit it to liquid, near-the-money contracts).

## 12. Corrections to the earlier spec, and what is still unverified

**Corrections.**
1. GIFT Nifty options have been listed since 2023, not October 2025, and are a weak control.
2. "Only volume commentary exists" is too strong: SEBI's 2026 studies and two 2026 SSRN papers cover the 2024–25 reforms, though not prices.
3. The pass-through regression cannot be identified on closing data (detection limit about nine times the predicted effect). It moves to the major project with minute data.
4. The predicted-rise table (+1.3%, +5.1%, +1.2%, +3.8%) reproduces only when maturity is in calendar days (T = d/365) and rebalancing in trading days (dt = 1/252). State the convention.
5. In Leland's adjustment the cost is the sum of buy-side and sell-side rates. The spec's values (0.026% and 0.056%) are right, but describe them as sell-side STT plus fees on both sides; do not halve or double them. Asymmetry adds no first-order drift term.
6. Leland omits the cost of setting up and unwinding the hedge, roughly k × S × delta, which at short maturities is as large as the Leland effect itself.
7. The buyer's exit choice in the bid formula currently resolves to exercising in both recent regimes.
8. The October 2024 rise left exercise STT unchanged and coincided with an exchange-fee change. There was also a rise on 1 April 2023.
9. The pre-window starting 1 October 2025 coincides with new intraday position limits; the post-window runs into the August 2026 closing auction.

**Still unverified — confirm before relying on them.**
- Whether a long future held to expiry pays STT at final settlement (decides whether Test B is one-sided).
- Whether the April 2026 exercise rate applies by exercise date.
- How option close and settle fields are computed, and what untraded strikes show.
- How the old format fills SETTLE_PR for untraded option strikes.
- Whether the "do not exercise" facility applied to index options through 2021.
- Non-STT charge rates against NSE's own circulars, the pre-October-2024 slab table, and whether NSE circular FA75961 is a further revision.
- DTU's current similarity limit, any AI policy, and whether the publication rule covers the minor project.
- NSE's redistribution terms; SEBI's May 2026 circular on lagged data.
- Indexing of every candidate journal and conference.

## 13. Key sources

- NSE STT circulars: `nsearchives.nseindia.com/content/circulars/FATAX73524.pdf`, `.../FATAX63809.pdf`, `archives.nseindia.com/content/circulars/FATAX56235.pdf`
- NSE settlement price rules: `nseindia.com/static/products-services/equity-derivatives-settlement-price`
- Vipul (2008): `ideas.repec.org/a/wly/jfutmk/v28y2008i9p889-910.html`; Vipul (2009): `ideas.repec.org/a/wly/jfutmk/v29y2009i6p544-562.html`
- Battalio, Figlewski & Neal (2020): `ideas.repec.org/a/taf/ufajxx/v76y2020i1p82-99.html`
- Li & Abdullah (2012): `link.springer.com/article/10.1057/jdhf.2012.12`
- Chou & Wang (2006): `ideas.repec.org/a/wly/jfutmk/v26y2006i12p1195-1216.html`
- Maheshwari & Kediya (2026): `papers.ssrn.com/sol3/papers.cfm?abstract_id=7696927`
- SEBI retail F&O studies: `sebi.gov.in/sebi_data/attachdocs/jul-2025/1751900271726.pdf`
- Exercise-tax change, practitioner accounts: `zerodha.com/z-connect/trending/stt-options-nse-bse-mcx-sx`, `rupeezy.in/blog/stt-calculation-changed-for-options`
- Futures turnover after the 2026 rise: `daijiworld.com/news/newsDisplay?newsID=1335805`
- Publisher AI policies: `open.ieee.org/author-guidelines-for-artificial-intelligence-ai-generated-text/`, `springer.com/us/editorial-policies/artificial-intelligence--ai-/25428500`, `joss.readthedocs.io/en/latest/policies.html`
- Method references (cited from memory, confirm before use): Koenker & Bassett (1978); Andrews (2003); Bertrand, Duflo & Mullainathan (2004); Conley & Taber (2011); Politis & Romano (1994)

Scripts from the verification runs (model arithmetic, power simulation, literature-search log) are in the session scratch folder and can be copied into the repository on request.
