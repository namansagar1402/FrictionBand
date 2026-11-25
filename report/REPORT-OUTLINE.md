# FrictionBand minor project report: writing outline

Prepared 25 Nov 2026. This is a writing plan, not report text. Every section lists its purpose, the argument in order, the numbers and exhibits that belong there, the citations, a target length and likely examiner questions. Write every sentence of the report yourself; do not paste bullets from this file as prose.

**Check first (TO CONFIRM):** the order of the front matter, page and font formatting, citation style, abstract word limit, required page count and the similarity limit must be checked against DTU's own B.Tech project report guidelines and with the supervisor. The proposal reports a 20% similarity ceiling (unverified) and advises staying under 10%.

Rules for using this outline:

- Numbers: copy from the numbers sheet below, which names the source file for each. Where sources differ, the two JSON files and the proposal's "full sample" subsection win.
- "TO CONFIRM" means the fact is not in the project sources or is flagged unverified there. Do not state it as fact until checked.
- Working title (proposal, section 2): *FrictionBand: a dated cost-regime engine and model-free tests of side-specific transaction taxes in Indian index derivatives*. Student name, roll number, supervisor, department, session: TO CONFIRM.

Source file short names used below:

| Short name | File |
|---|---|
| PROP | `FrictionBand-Minor-Project-Proposal.md` |
| README | `frictionband/README.md` |
| METH, DATA, REG, LIM | `frictionband/docs/methods.md`, `data.md`, `regimes.md`, `limitations.md` |
| ROB | `pilot/out/robustness/robustness_a.md` |
| CAP | `frictionband/reports/figures/captions.md` |
| TOML | `frictionband/config/regimes.toml` |
| A-JSON, B-JSON | `frictionband/web/public/data/test_a.json`, `test_b.json` |

---

## 1. Numbers sheet

### Test A sample and headline

| Item | Value | Definition | Source |
|---|---|---|---|
| Daily files | 525 | Old-format files: each weekly expiry day and the trading day before it (522, plus three prior days added after the code review) | PROP s0, download manifest |
| Index-expiries | 437 (261 Bank Nifty, 176 Nifty) on 261 expiry dates | One row per index per expiry, 5 Jan 2017 to 30 Dec 2021 | A-JSON, DATA |
| With an expiring future | 120 (64 before, 56 after) | Monthly expiries; exact settlement level available | ROB |
| Weekday of expiry | 414 Thu, 22 Wed, 1 Tue | | DATA |
| Before / after counts | 193 / 244 | Expiry before 1 Sep 2019, or on/after | A-JSON headline |
| Mean share before / after | 0.4793 / 0.0624 | Share s = box discount ÷ two old tax charges | A-JSON headline |
| Median share before / after | 0.4583 / 0.0198 | Same | A-JSON headline |
| Share positive before / after | 100% / 69.3% | Fraction of index-expiries with s > 0 | A-JSON, ROB baseline |
| Main window | 0.49 (52) / 0.01 (52) | Mean share, Mar–Aug 2019 and Sep 2019 – Feb 2020 | PROP s0, README |
| Yearly means before | 0.47, 0.49, 0.48 | 2017, 2018, 2019 to August | PROP s0 |
| Smallest before / largest after | 0.19 / 1.04 | The two periods overlap in the tails | PROP s0, LIM |
| Post-change spikes | 18 of 244 above 0.25, on 14 dates; both indices on 4 of those dates | | PROP s0, LIM |
| Discount in points, before | Bank Nifty 30.3, Nifty 13.5 (means) | Regime split: 27.1 and 31.3; 9.2 and 14.2 | PROP s0; A-JSON groups |
| Discount in points, after | Bank Nifty 1.8, Nifty 0.5 (medians); means 6.2 and 1.1 | | A-JSON groups |

### Test A by regime and index (A-JSON `groups`)

| Regime | Index | n | Mean share | Median share | Share positive | Mean box (pts) | ITM retained | OTM retained |
|---|---|---|---|---|---|---|---|---|
| 1 Contract value, no opt-out (to 30 Aug 2017) | Bank Nifty | 34 | 0.4929 | 0.4805 | 100% | 27.09 | 0.1477 | 1.8486 |
| 1 | Nifty | 7 | 0.3953 | 0.4398 | 100% | 9.20 | 0.1961 | 1.1914 |
| 2 Contract value, opt-out available (to 31 Aug 2019) | Bank Nifty | 105 | 0.4657 | 0.4295 | 100% | 31.27 | 0.1019 | 1.9844 |
| 2 | Nifty | 47 | 0.5123 | 0.4809 | 100% | 14.17 | 0.1393 | 1.3828 |
| 3 Intrinsic value (from 1 Sep 2019) | Bank Nifty | 122 | 0.0871 | 0.0259 | 70.5% | 6.19 | 0.6413 | 2.1146 |
| 3 | Nifty | 122 | 0.0376 | 0.0158 | 68.0% | 1.14 | 0.5300 | 1.4831 |

Pooled open interest retained (README, PROP s0): in the money 0.16 (regime 1, n = 41), 0.11 (regime 2, n = 152), 0.59 (regime 3, n = 244); out of the money 1.74, 1.80, 1.80.

### Test A inference and dose

| Item | Value | Definition | Source |
|---|---|---|---|
| Placebo shift, box share | +0.4948 real; largest placebo +0.1006 (8 Apr 2021); placebos range −0.0955 to +0.1006 | Mean of 20 expiry dates before minus 20 after | A-JSON placebo |
| Placebo shift, open-interest log gap | −1.6222 real; largest placebo −0.6343 (17 Jan 2019) | Same, on G = ln(R_ITM ÷ R_OTM) | A-JSON placebo |
| Placebo count, p-value | 183; p = 0.0054 = 1/184 | Floor of the test; says "ranks first" only | A-JSON, METH |
| Independent windows | 6 | Non-overlapping 40-expiry windows | A-JSON, METH |
| Shift at opt-out date | +0.04 | Same statistic at 31 Aug 2017 | PROP s0 |
| Dose slope, pooled | 0.441 (95% 0.406 to 0.484); intercept 1.8 points | OLS of box points on two-tax points, 193 pre-change rows | ROB check 11, METH |
| Dose slope, within index | 0.370 (95% 0.207 to 0.651) | Index fixed effects | ROB check 11 |
| Bank Nifty ÷ Nifty discount | 2.441 (95% 2.282 to 2.554) against tax ratio 2.510, 108 common-date rows | | ROB check 11 |
| Date-level difference | +0.412; block-bootstrap 95% 0.375 to 0.442; Newey–West t 25.5; Welch t 26.1 | 139 dates before, 122 after; blocks of 4 dates, 2,000 resamples | ROB check 10 |
| Depth bands (pre-change mean share) | main 0.48; near (1–3 charges) 0.32; deep (2.5–5%) 0.36 | Finer: 0.265 (1–2), 0.472 (2–3), 0.530 (3–5), 0.510 (5–8) | PROP s0, ROB check 2 |
| Calls and puts separately | 0.585 and 0.394 of one charge before; positive on 91% and 80% of 64 | Monthly expiries, exact settlement | ROB check 8 |
| Day before expiry | 0.403 before the change, 0.079 after (expiry day, same rows: 0.489, 0.085) | Four-leg box, 191 and 242 rows | ROB check 9 |
| Dropping sharp-move days | post-change mean 0.062 → 0.046; median 0.020 → 0.017 | Top decile of index move removed (8 before, 35 after) | ROB check 6a |
| Mar–Jun 2020 only | mean 0.109, median 0.045, n = 34 | Post-change sub-period | ROB check 6b |

### Test B (B-JSON unless stated)

| Item | Before (n = 42) | After (n = 39) | Shift |
|---|---|---|---|
| 10th percentile of daily gap W | −7.82 | −17.52 | |
| 20th percentile | −7.14 | −14.59 | −7.45 |
| Median | −4.99 | −8.32 | −3.33 |
| 80th percentile | −2.85 | −2.75 | +0.10 |
| 90th percentile | −1.40 | −0.67 | |
| Mean | −5.29 | −8.96 | |
| Cross-strike spread (PROP s0) | 1.5 | 3.2 | |
| Bounds, long future untaxed at settlement | −2.2 / +6.7 | −2.5 / +14.5 | |
| Bounds, long future taxed on exit | −7.2 / +6.7 | −15.0 / +14.5 | |

- Sample: 81 days, 1 Dec 2025 – 30 Jan 2026 and 9 Apr – 5 Jun 2026; reference level 25,000; annual rate 5.5%, result unchanged at 4.5% and 6.5% (DATA, METH).
- Statutory change: futures-sale tax 0.02% to 0.05%, 5.0 to 12.5 points at Nifty 25,000, a rise of 7.5 (METH).
- Naive Welch t on means about −3; daily swings 10–20 points; Nifty futures volume down about 9% per day, futures-to-options ratio unchanged (PROP s0, LIM).

### Statute and software

| Item | Value | Source |
|---|---|---|
| Exercise tax, old base | 0.125% of settlement price: about 14 points at Nifty 11,000, about 35 at Bank Nifty 28,000 | METH |
| Worked exercise example | A 27,300 call with the index at 27,305: tax 34.13 per unit on 29 Aug 2019 against 0.006 on 5 Sep 2019 | website preset, CLI test |
| STT regimes in the table | Five, effective 1 Jun 2016, 1 Sep 2019, 1 Apr 2023, 1 Oct 2024, 1 Apr 2026 (four changes from 2019); one row `verified` (1 Apr 2023) | TOML, REG |
| Worked cost check | Sell one Nifty lot (65 units), 15 Nov 2026, ₹20 brokerage: option at ₹150 about ₹27.70 excluding STT (STT ₹14.625); future at 25,000 about ₹60.61 excluding STT (STT ₹812.50) | PROP s4, README |
| Tests | 396 Python tests and 35 website tests passed on 25 Nov 2026 after the review fixes; regression tests rerun both studies (437 and 81 rows). Re-run and record the counts on the submission date | test runs |
| Code review | One high-severity and several medium issues; all but one fixed (rate table not packaged for a non-editable install) | PROP build status |
| Version, runtime | 0.1.0; Python 3.11 or later; standard library only at runtime; MIT licence | README |

## 2. Where the sources disagree (use the right-hand column)

| Topic | Version A | Version B | Use |
|---|---|---|---|
| Test A depth cap | 5% of index (PROP s3 design) | 2.5% (PROP s0, METH, as run) | 2.5%; report the deviation |
| Test A sample end | Sep 2021 (PROP s3) | 30 Dec 2021 (A-JSON) | Dec 2021 |
| Test A estimate and inference | Regression with fixed effects, VIX and range controls, clustering, Sep 2019 expiries dropped (PROP s3) | Group means, dose slope, placebo ranking, Sep 2019 kept (METH) | As run; list in a deviation table |
| Open-interest figures in ROB check 12 | Largest placebo −0.700; computed before the prior-day fix | A-JSON after the fix: −0.6343; pooled 0.11–0.16 / 0.59 | A-JSON; rerun `robustness_a.py` on the corrected panel before quoting check 12 figures (TO CONFIRM) |
| Bank Nifty ÷ Nifty ratio | 2.47 against 2.5 (pilot, PROP s0) | 2.44 against 2.51 on common dates (ROB) | ROB |
| "No overlap" before and after | Pilot window only | Full sample overlaps (0.19 against 1.04) | Full sample |
| Test B bounds | −1.6 / +6.7 and −1.9 / +14.5; taxed-long −6.6 and −14.4 (PROP s1, hand calculation) | −2.2 / +6.7, −2.5 / +14.5; −7.2, −15.0 (B-JSON, METH) | B-JSON |
| Test B days to expiry | 6–30 trading days (PROP s3) | 8–45 calendar days (METH, as run) | As run |
| Test B one-number summary | Sum of 80th and 20th shifts (PROP) | 80th minus 20th (pilot script) | Report the three shifts, as METH does |
| GST base | Brokerage, transaction charge, SEBI fee (PROP s4) | Also the investor-protection levy (TOML comment, engine) | TO CONFIRM |
| Contract-note reconciliation | Planned in PROP objective 1 | Not done (README, LIM) | Not done; state as future work |
| Stack and website | YAML, DuckDB, pydantic, Tailwind, band ladder (PROP s7–8) | TOML, standard library, hand-written CSS, cost calculator and exercise-trap replay (as built) | As built |
| SEBI retail F&O study year | "2026" in PROP text | URL path dated Jul 2025 | TO CONFIRM from the document |
| Tax base wording for futures | "on price" (CAP fig. 7) | "on traded value" (TOML, REG) | Traded value |

## 3. Figure and table plan

| Report no. | Content | Source | Chapter |
|---|---|---|---|
| Fig. 2.1 | Box-spread payoff sketch (draw yourself) | METH definitions | 2 |
| Fig. 2.2 | STT rates on index derivatives, 2016–2026 | `fig7_stt_history` | 2 |
| Fig. 3.1 | Architecture: regime table → cost engine and bounds → studies → export → website (draw yourself) | README layout | 3 |
| Fig. 3.2–3.3 | Website screenshots: evidence page; cost calculator with exercise-trap replay (take yourself) | `web/` | 3 |
| Fig. 4.1 | Placebo-window schematic: 20 before, 20 after, sliding break (draw yourself) | METH | 4 |
| Fig. 5.1 | Box share by expiry, 2017–2021 | `fig1_box_share_timeseries` | 5 |
| Fig. 5.2 | Box share by regime and index | `fig2_box_share_by_regime` | 5 |
| Fig. 5.3 | Open interest retained at the expiry close | `fig4_open_interest_retained` | 5 |
| Fig. 5.4 | Placebo histogram, box share | `fig3_placebo_box` | 5 |
| Fig. 5.5 | Placebo histogram, open-interest log gap | `fig5_placebo_open_interest` | 5 |
| Fig. 5.6 | Box discount against two tax charges | `fig6_dose` | 5 |
| Fig. 5.7 | Futures-minus-synthetic gap around 1 Apr 2026 | `fig8_test_b_gap` | 5 |

All eight image files are in `frictionband/reports/figures/` (PNG and SVG). Rewrite each caption in your own words from CAP; keep its numbers. State under every exhibit that it is script-generated from derived statistics, source NSE.

Tables to build:

| No. | Table | Source |
|---|---|---|
| 2.1 | STT history by side and base | PROP s4, REG |
| 2.2 | Closest prior work: what it did, what it did not | PROP s1 |
| 3.1 | Requirements, functional and non-functional | PROP s2, s8, s10 |
| 3.2 | Regime-table series, fields, status flags | TOML, REG |
| 3.3 | Modules and responsibilities | README layout |
| 3.4 | Tests by area with counts (per-area counts TO CONFIRM by running pytest) | test runs |
| 3.5 | Design decisions and reasons | PROP build status, DATA, README |
| 4.1 | Notation | METH |
| 4.2 | Samples: files, dates, rows | DATA |
| 4.3 | Depth bands; 4.4 Regimes; 4.5 Planned design against as run | METH |
| 4.6 | The twelve robustness checks and what each varies | ROB |
| 5.1 | Box share by regime and index; 5.2 before and after summary | A-JSON |
| 5.3 | Open interest retained by regime | README, A-JSON |
| 5.4 | Placebo results, both outcomes, window lengths 10–40 | A-JSON, ROB checks 3b, 4 |
| 5.5 | Robustness summary: unchanged or qualified | ROB |
| 5.6 | Test B percentiles and shifts; 5.7 statutory bounds under both assumptions | B-JSON |
| 5.8 | Hypothesis, prediction, evidence, verdict | this outline, chapter 5 |
| 7.1 | Objective against outcome; 7.2 minor against major project | PROP s2, s3 |

## 4. Statements the report must not make

- "Tax incidence" without qualification; say the tax was "capitalised into the closing price" by a measured share.
- "Immune to volatility"; say "robust to the volatility level".
- That the result is a causal estimate or a proof. LIM: strong descriptive result, one event date.
- That p = 0.0054 measures strength of evidence. It is the floor (1/184); only 6 windows are independent.
- That the two outcomes are two independent confirmations. They are different measurements on the same expiries and one event.
- That the discount "vanished" or "is zero" after the change. Mean 0.06, median 0.02, positive on 69%, 18 of 244 above 0.25.
- That before and after do not overlap. True of the pilot window only.
- That half the tax falls on buyers and half on sellers, or any mechanism for "about half". Unexplained.
- That liquidity is ruled out. The same-strike contrast argues against it; no bid/ask data exist to settle it.
- That post-change spikes are volatility artefacts. Dropping the sharpest-move days lowers the post-change mean only from 0.062 to 0.046, and nothing was tested against a volatility series.
- That the opt-out facility had no effect in general. Only: shift of +0.04 for deep strikes.
- That dose-response holds within each index. Within-index slope has a wide interval (0.207 to 0.651).
- That Test B confirms a tax effect, or that the prediction was right. Opposite side to the prediction; reading formed after the data; no placebo inference.
- That a long future pays tax at final settlement. Open statutory question.
- That futures turnover fell 52% as a project finding. Press figure, outside the sample; the sample shows about 9% per day and an unchanged ratio.
- That the 1 Oct 2024 rise is a dose-response test. Sign check only.
- That the regime table is verified against primary circulars. One row is.
- That the engine is reconciled against contract notes, linted, type-checked or publicly deployed. None is done.
- That prices are tradeable or that an arbitrage existed. Closes are half-hour averages; no synchronous quotes.
- That the tool prices "any" option, or gives advice. Statutory costs for index futures and options; educational use.
- "First study" or "no prior work exists". Use the safe wording in chapter 2.
- That Welch or Newey–West t values are the inferential result. Descriptive only.

## 5. Page budget (45–60 pages; TO CONFIRM against DTU norms)

| Part | Pages |
|---|---|
| Front matter (usually roman-numbered, not counted) | 8–10 |
| 1 Introduction | 5–6 |
| 2 Background and literature review | 8–10 |
| 3 System design | 8–10 |
| 4 Methodology | 7–8 |
| 5 Results | 9–11 |
| 6 Discussion | 4–5 |
| 7 Conclusion and future work | 3 |
| References | 2–3 |
| Appendices | 5–7 |

---

## Front matter

Order to confirm with DTU guidelines: title page; candidate's declaration; certificate (supervisor); acknowledgement; abstract; contents; list of figures; list of tables; list of abbreviations and symbols.

- Declaration: original work, sources acknowledged. Ask the supervisor whether the AI-assistance statement belongs here, in the acknowledgement or in an appendix (TO CONFIRM; DTU AI policy unverified).
- Acknowledgement: supervisor, department; data source NSE; state AI assistance plainly if the department allows it here.
- Abstract: one paragraph, word limit TO CONFIRM (plan for 250–300 words). It must contain:
  1. Problem: textbook no-arbitrage relations ignore taxes; Indian STT falls on specific sides.
  2. What was built: dated, source-cited regime table, cost engine, bounds, static website.
  3. Method: model-free, closing data, box spread at the 1 Sep 2019 base change, placebo-date ranking.
  4. Main result: share about 0.48 before, median 0.02 after, 437 index-expiries; real date first of 183 placebos; in-the-money open interest retained 11–16% to 59%.
  5. Second result, labelled suggestive: 7.5-point widening on the futures-cheap side around 1 Apr 2026.
  6. Limits in one clause: closing prices, one event date, six independent windows.
- Abbreviations: STT, NSE, SEBI, F&O, UDiFF, GST, ITM, OTM, OI, OLS, CLI, JSON, TOML, VIX, IFSC.
- Symbols: S, K, C(K), P(K), F, r, T, τ, B, s, R, G, W (METH notation table).

## Chapter 1: Introduction (5–6 pages)

Purpose: say what question is asked, why it is answerable in India, and what the report claims.

Example opening sentence (rewrite in your own words): "Most option-pricing results assume that trading is free, yet every Indian derivatives trade carries a tax that depends on which side of it you are on."

**1.1 Motivation**
- Pricing theory assumes no taxes or costs; Indian traders face several statutory charges.
- Rates and bases changed repeatedly; no open tool tracks them by date (PROP s2).
- Whether the statutory cost binds on prices has not been tested (safe wording only).

**1.2 The side-specific structure of STT**
- Option seller pays on premium; option buyer pays on exercise; only the futures seller pays on traded value (README).
- Consequence: each relation is distorted in one direction, by an amount computable from statute, on a known date.
- Point to fig. 2.2 and table 2.1.

**1.3 Problem statement**
- Two parts: (a) no dated, cited, tested record of costs; (b) no test of whether side-specific tax shows in model-free relations.

**1.4 Research questions**
- RQ1: did expiry-day box spreads close below payoff while exercise was taxed on contract value, and did that end on 1 Sep 2019?
- RQ2: what share of the charge appears in price, and does it scale with the tax in points?
- RQ3: did holders leave in-the-money positions before the close under the old base?
- RQ4: did the futures-minus-synthetic gap move on one side around 1 Apr 2026?

**1.5 Objectives** (PROP s2, four objectives). State them as approved; note in one line each where the delivered work differs (reconciliation not done; website is a calculator and replay, not a band ladder). Ask the supervisor whether objectives may be reworded (TO CONFIRM).

**1.6 Contributions, each as a claim with its supporting chapter**
- C1: a dated regime table with source and status per row, and an engine that itemises costs (chapter 3, appendix A).
- C2: statutory bounds for parity and the box derived from the table (chapters 3, 4).
- C3: evidence that about half of two exercise-tax charges was in expiry-day box prices before 1 Sep 2019 and close to none after (chapter 5).
- C4: a price-free outcome, open-interest retention, that breaks on the same date (chapter 5).
- C5: a suggestive one-sided shift around the 2026 futures-tax rise, with the open statutory question stated (chapters 5, 6).
- C6: reproducible pipeline and static site from derived data only (chapter 3, appendices).

**1.7 Scope and limits**: NSE index futures and options (Nifty, Bank Nifty); daily closes; statutory costs only (no spreads, margin funding); 2017–2021 and Dec 2025 – Jun 2026.

**1.8 Organisation**: one line per chapter.

Citations: STT statute and circulars; one textbook for frictionless pricing (TO CONFIRM).

Examiner questions: Is this more than a fee calculator? Why India? Why two tests when one is weak? Which objective was not met?

## Chapter 2: Background and literature review (8–10 pages)

Purpose: give the reader the two relations, the tax history and the prior work, ending at the gap.

**2.1 Assumptions of option pricing**: frictionless trading, no taxes; where costs enter (Leland-type adjustments named only as context; they belong to the major project).

**2.2 No-arbitrage relations**
- Put-call-futures parity; synthetic future = long call, short put at one strike.
- Box spread: long call at K1, long put at K2, K1 < S < K2, pays K2 − K1 (fig. 2.1).
- Why both are model-free: no volatility input.
- With costs, an equality becomes a band; side-specific costs make the band asymmetric.

**2.3 India's STT on derivatives**
- Table 2.1 and fig. 2.2. Pre-2016 rows are unverified against the Finance Acts: mark them so or leave them out.
- The 2019 change: base, not rate (0.125% both sides of the date).
- The 2026 change: futures 0.02% to 0.05%; option sale 0.10% to 0.15%; exercise 0.125% to 0.15%.
- Other charges in brief (exchange charge, levy, SEBI fee, stamp duty, GST) and who pays each (REG).
- "Do not exercise" facility from 31 Aug 2017 for the three nearest in-the-money strikes.

**2.4 Transaction-tax literature**: studies of transaction taxes and derivatives markets (Chou and Wang 2006: content TO CONFIRM by reading); simulated STT for stock-futures arbitrage (Slivka, Aggarwal and Sisodia 2012); recent Indian reform studies on participation and losses, not prices (Maheshwari and Kediya 2026; SEBI retail F&O study).

**2.5 Indian parity and box-spread studies**: Vipul (2008) parity net of costs; Vipul (2009) box-spread efficiency; Dixit, Singh and Vipul (2019) a short-selling rule shifting one side of parity. Also Battalio, Figlewski and Neal (2020): in-the-money bids below intrinsic for liquidity reasons, the rival explanation. Li and Abdullah (2012): implied costs from a model, symmetric.

**2.6 The gap**
- None of the above uses a change in a side-specific tax to test a one-sided prediction in a model-free relation.
- Safe wording (PROP s1), to be paraphrased with "to our knowledge".
- State the search: three searches plus OpenAlex, Crossref, arXiv; Scopus and Google Scholar repeat is TO CONFIRM; keep the log as an appendix item.

**2.7 Table 2.2**: seven rows from PROP s1, columns "what it did" and "what it did not do". Fill only after reading each paper.

Target: about 25–30 references cited here. Examiner questions: How do you know nobody did this? Why is Battalio et al. not a full explanation? What did Vipul find about how fast violations close? (the "about two minutes" figure in PROP has no named source: TO CONFIRM.)

## Chapter 3: System design (8–10 pages)

Purpose: show the software as engineering work with stated requirements, structure, tests and reasons.

**3.1 Requirements** (table 3.1)
- Functional: rate lookup by date; itemised cost per instrument, side, date; parity and box bounds; parse two NSE formats; run both studies; export JSON; command line; static site.
- Non-functional: every row sourced and flagged; reproducible from one set of commands; no raw exchange data redistributed; runs offline; untrusted input handled safely; fixed "educational use" notice.

**3.2 Architecture** (fig. 3.1, table 3.3)
- One library holds all finance; study runner, export and website are thin layers, so report and site numbers cannot differ.
- Packages: `costs/` (regime, engine, bounds), `ingest/` (bhavcopy, fetch), `study/` (measure, placebo, test_a, test_b), `export.py`, `cli.py`, `tools/make_figures.py`, `web/`.

**3.3 The regime table as data** (table 3.2)
- Series: `stt`, `exchange_charge`, `ipft`, `sebi_fee`, `stamp_duty`, `gst`; each a dated list; a row applies until the next row's date.
- Fields: `effective_from`, rates as fractions, `option_exercise_base` ("settlement" or "intrinsic"), `status`, `source`; `schema_version = 1`, `coverage_from = 2016-06-01`.
- Why the base is its own field: the 2019 change was a change of base.
- Status flags: verified, secondary, unverified; counts per flag (one verified STT row).
- Validation on load: describe from `costs/regime.py` and `tests/costs/test_costs_regime.py` (read them before writing).

**3.4 Cost engine**: inputs (instrument, side, date, price, quantity, brokerage; settlement, strike, type for exercise); output itemised lines; worked check ₹27.70 and ₹60.61; the exercise example (34.13 against 0.006).

**3.5 Statutory bounds**: what is counted (STT, exchange charge, SEBI fee, levy, stamp duty) and excluded (GST, brokerage, spreads, margin funding); the two assumptions about a long future; exercise-or-sell choice.

**3.6 Ingest**: old format and UDiFF; format detected from the header, not the date; volume in contracts against lots, open interest in units; fetcher rules (delay between requests, never re-fetch a sound file, stop after repeated errors, validate each archive before saving).

**3.7 Study modules**: `measure` (box discount, share, retention), `placebo` (ranking), `test_a`, `test_b`; prior-day guard added after the review (Diwali weeks).

**3.8 Export and command line**: six commands (`fetch`, `test-a`, `test-b`, `export`, `costs`, `regimes`); four JSON files (`meta`, `regimes`, `test_a`, `test_b`).

**3.9 Website**: Vite + React static site; pages Overview, Evidence, Costs (calculator and exercise-trap replay), Methods; reads JSON only; front-end libraries from `web/package.json`.

**3.10 Testing strategy** (table 3.4): 396 Python tests, 35 website tests; unit tests per package; regression tests on real downloaded files (437 and 81 rows); independent code review, what it found and what was fixed; what is missing (contract-note reconciliation, ruff, mypy, continuous integration).

**3.11 Engineering decisions and reasons** (table 3.5)
- Standard library only: downloaded files are untrusted, so readers can run in isolated mode (`python -I`); nothing to install.
- TOML instead of YAML: parser is in the standard library.
- Derived data only: NSE terms bar redistribution.
- Static site, precomputed JSON: runs offline for the viva; no server.
- State what was dropped from the plan (DuckDB, pydantic, Tailwind, band ladder) and why.

Citations: Python, pytest, Vite, React documentation (TO CONFIRM versions); NSE archive pages.

Examiner questions: How do you know the engine is right without contract notes? What happens on a date before June 2016? Why not pandas? What did the code review find? Show one test failing if a rate is changed.

## Chapter 4: Methodology (7–8 pages)

Purpose: define exactly what was measured so a reader could recompute it.

**4.1 Data and sample** (table 4.2): source and formats; 525 files, 437 index-expiries; 81 Test B days; what was confirmed by opening files (expiring options show settle price zero; expiring future's settle is final settlement; untraded UDiFF strikes carry the previous close); how closes are formed (half-hour volume-weighted for futures, verified; options believed the same, unverified); what the data lack (bid/ask, intraday, rates, VIX).

**4.2 Test A statistics** (give each formula once, numbered)
- τ = 0.00125 × S.
- Index level S: expiring future's settlement price; else median of K + C − P over the five strikes with smallest |C − P|.
- Box discount: B = mean(put strikes) − mean(call strikes) − mean(call closes) − mean(put closes); single pair B = (K2 − K1) − [C(K1) + P(K2)]. S cancels.
- Share: s = B ÷ (2τ); between 0 and 1 in theory; old rate in the denominator in every regime.
- Retention: R = Σ open interest at expiry close ÷ Σ open interest on the prior day; log gap G = ln(R_ITM ÷ R_OTM).

**4.3 Test B statistic**: W_K = F − [K + e^(rT)(C(K) − P(K))]; daily W = median over strikes × 25,000 ÷ F; spread = interquartile range; T = calendar days ÷ 365; r = 0.055.

**4.4 Filters** (table 4.3): Test A legs at depth 3τ to 2.5% of S, at least 100 contracts, positive close; retention strikes 1τ to 2.5%; prior day within four calendar days of the expiry. Test B: 8–45 calendar days, strikes within 1% of F, at least 500 lots each leg, at least three strikes.

**4.5 Regimes and windows** (table 4.4): three Test A regimes; event 1 Sep 2019; main window 1 Mar 2019 – 29 Feb 2020; Test B event 1 Apr 2026, 1 Feb – 8 Apr 2026 excluded (budget announcement, war to ceasefire).

**4.6 Placebo-date inference** (fig. 4.1)
- One value per expiry date; shift = mean of 20 before minus mean of 20 from the break.
- Placebo = any break whose 40-expiry window lies inside one tax regime.
- p = (1 + count of placebos at least as large) ÷ (1 + N); N = 183; floor 0.0054.
- Report the count of non-overlapping windows (6) beside p.
- Why clustered standard errors are not used: one event date, serially correlated observations; the project's simulation (assumed noise) found over-rejection. Welch values shown for description only.

**4.7 Dose check**: OLS of B on 2τ in points across 193 pre-change rows; Bank Nifty tax about 2.5 times Nifty's.

**4.8 Robustness design** (table 4.6): the twelve checks from ROB and what each varies: 1 volume threshold; 2 depth bands; 3 each index, placebo by index; 4 placebo window length; 5 monthly against weekly; 6 high-movement expiries and Mar–Jun 2020; 7 narrow windows; 8 calls and puts separately; 9 day before expiry; 10 block bootstrap and Newey–West; 11 dose; 12 all of these on the open-interest outcome.

**4.9 Planned design against as run** (table 4.5): copy the rows of the METH table; say plainly that the as-run choices were not all fixed before seeing data.

**4.10 Threats to validity**: stale or bid-side closes on deep strikes; non-synchronous legs; liquidity change in 2020–21; implied index level on weekly expiries; no controls; one event; overlapping placebos; Test B confounds (position limits, lot change, fee revision, gap in coverage).

Citations: method references (placebo and randomisation inference, block bootstrap, Newey–West, Welch): all TO CONFIRM; NSE settlement-price page.

Examiner questions: Why does S cancel? Why 2.5% and not 5%? Why divide by the old rate after the change? Why 20 expiries? What is the smallest p possible? Which choices were made after seeing data?

## Chapter 5: Results (9–11 pages)

Purpose: report what was found, in the order of the hypotheses, with qualifications next to each number.

Example opening sentence (rewrite in your own words): "Across 193 index-expiries before 1 September 2019, not one box spread closed at or above its payoff."

**5.1 Test A, outcome 1: box discount** (tables 5.1, 5.2; figs. 5.1, 5.2)
- Share by regime and index; before 0.48 mean, 0.46 median; after 0.06 mean, 0.02 median.
- Stable across 2017, 2018, 2019; all 193 positive; main window 0.49 to 0.01.
- In points: 30.3 and 13.5 before.
- Opt-out date: +0.04; regimes 1 and 2 look alike.
- State the after-period honestly: 69% positive, 18 values above 0.25, maximum 1.04.

**5.2 Test A, outcome 2: open interest** (table 5.3; fig. 5.3)
- In the money: 0.16, 0.11, then 0.59. Out of the money: 1.74, 1.80, 1.80.
- Uses no prices; same expiries, so not a second event.
- Mention the prior-day correction and its size.

**5.3 Placebo tests** (table 5.4; figs. 5.4, 5.5)
- Box share: +0.4948 against largest placebo +0.1006; rank 1 of 184.
- Log gap: −1.6222 against −0.6343; rank 1.
- By index and by window length 10–40: rank 1 in every row (ROB 3b, 4).

**5.4 Dose** (fig. 5.6): pooled slope 0.441; within-index 0.370 with wide interval; ratio 2.44 against 2.51 on common dates.

**5.5 Robustness** (table 5.5)
- Leave the result unchanged: check 1 (0.475–0.485); 3 (each index); 4 (window length); 5 (monthly and weekly); 6a (drop top decile of index move: 0.470 and 0.046); 7 (narrow windows: 0.566 to 0.021 on 8 dates each side); 10 (bootstrap interval 0.375 to 0.442 excludes zero); 12 (open interest, same direction in every row; figures to be rerun).
- Qualify it: check 2 (share depends on depth, 0.265 to 0.530); 6b (after-period not centred on zero; Mar–Jun 2020 mean 0.109); 8 (calls 0.585, puts 0.394 of one charge); 11 (within-index dose imprecise).
- Not computed: the items listed at the end of ROB.

**5.6 Anticipation** (ROB check 9): the day before expiry the four-leg discount is already 0.403 before the change against 0.079 after; the two-leg statistic is not usable that day (time value).

**5.7 Test B** (tables 5.6, 5.7; fig. 5.7)
- Percentiles and the three shifts; future below synthetic on most days in both periods.
- Bounds under both assumptions; observed 20th percentiles −7.14 and −14.59 against −7.2 and −15.0.
- Caveats in the same subsection, not later: opposite side to the prediction; one event; spread doubled; gap more negative at longer maturities; naive t about −3; no placebo ranking; two months each side; no migration visible.

**5.8 Hypotheses and verdicts** (table 5.8)

| Hypothesis | Verdict to defend | Evidence |
|---|---|---|
| H1 exercise tax | Supported, with partial capitalisation; the after-period is close to zero, not exactly zero | 5.1, 5.3, 5.4 |
| H2 futures tax, quantities | Not supported in this window | 5.7 |
| H2 futures tax, prices | Not supported as stated; a shift of the statutory size on the other side; suggestive | 5.7 |
| H3 placebo dates | Supported for Test A (183 placebos; +0.04 at the opt-out date) | 5.3 |
| H3 out-of-the-money strikes | Supported: retention unchanged | 5.2 |
| H3 box spread as placebo for H2 | Not run | — |

Examiner questions: Why is the after-period mean three times its median? Why do calls and puts differ? If the tax was avoided by selling, who bought? Is rank 1 of 184 impressive with 6 independent windows? Why should anyone believe Test B?

## Chapter 6: Discussion (4–5 pages)

Purpose: interpret, separate what the data show from what they cannot, and state alternatives fairly.

**6.1 What "about half" might mean**
- Bounds of the argument: writers buy back at intrinsic, holders sell down to intrinsic minus one charge; price between the two.
- Candidate readings to list as open: bargaining midpoint; mix of taxed and untaxed marginal traders; averaging over the last half hour; depth dependence (0.265 to 0.530).
- What the data cannot say: who bore the tax; whether the share is the same intraday; why calls exceed puts.

**6.2 Liquidity against tax**
- Liquidity reading predicts a discount before and after on the same strikes; observed: about 0.02 median after.
- Tax reading predicts scaling with the index level and a quantity response; both seen.
- What is left: no bid/ask; liquidity changed in 2020–21; hence the narrow window result (0.49 to 0.01).

**6.3 The post-change residual**: small positive median, occasional spikes; a volatility reading is plausible but only weakly supported (check 6a moves the mean from 0.062 to 0.046) and untested against a volatility series.

**6.4 The open statutory question**: does final settlement of a long future count as a sale; how each answer changes Test B's bounds; one real contract note would settle it.

**6.5 What a null would have meant**: PROP s2 outcome table: statutory tax not the binding cost; report as "shifts above X ruled out"; the engine and site would stand regardless.

**6.6 Implications**: for users of parity and box relations on Indian data before Sep 2019; for expiry-day open-interest studies; for the major project's premise that statutory cost enters price; for policy only in cautious terms (a base change, not a rate change, removed the distortion).

Citations: Battalio et al.; Vipul; statutory sources. Examiner questions: Could exchange or broker practice explain the same pattern? Why did holders not all sell? What single extra dataset would change your mind?

## Chapter 7: Conclusion and future work (3 pages)

**7.1 Conclusions tied to objectives** (table 7.1)

| Objective | Outcome to state |
|---|---|
| 1 Engine with sources, reconciled | Built, five STT regimes plus other charges, source and flag per row; reconciliation not done; one row verified |
| 2 Statutory bounds | Implemented for parity and box, with exercise-or-sell |
| 3 Tests with detection limits | Test A run with placebo inference; Test B suggestive; no detection limit declared from fitted noise |
| 4 Web tool | Static site with evidence, calculator and replay; differs from the planned band explorer |

**7.2 Limitations**: five or six lines drawn from LIM: closing prices; one event; six windows; secondary sources; unexplained share; Test B post hoc.

**7.3 Future work, minor scope**: read NSE/FATAX/41919 and other primary circulars; contract-note reconciliation; full archive; designed regression with VIX and range controls; rerun robustness on the corrected panel; Scopus and Google Scholar search; public deployment after data-rights review.

**7.4 Major-project extension** (table 7.2, PROP s3): model-based pricing band (Leland; binomial with costs, Boyle–Vorst), implied-cost solver; minute data for synchronous legs and pass-through; Sensex box-spread replication; pre-registered Test B with placebo dates back to 2019. Say why it is a different method and result (no duplicate publication).

Examiner questions: What would you do with one more month? Which limitation matters most? Is the major project still worth doing if Test B fails?

## References

Marking: VERIFIED-IN-SOURCES = the project sources give a locator (URL, journal reference or circular number). TO CONFIRM = named in the sources only, cited from memory there, or needed but absent. In both cases the bibliographic details (title, volume, pages, year) have not been checked here. Retrieve and read each work before citing it; do not cite from this list.

**Indian parity and box-spread studies**
- Vipul (2008), *Journal of Futures Markets* 28(9), 889–910: Nifty put-call-futures parity net of costs. VERIFIED-IN-SOURCES (title TO CONFIRM)
- Vipul (2009), *Journal of Futures Markets* 29(6), 544–562: Nifty box-spread efficiency. VERIFIED-IN-SOURCES (title TO CONFIRM)
- Dixit, Singh and Vipul (2019), *Journal of Futures Markets*: short-selling rule and one side of parity. TO CONFIRM

**Transaction taxes and costs**
- Chou and Wang (2006), *Journal of Futures Markets* 26(12), 1195–1216. VERIFIED-IN-SOURCES (content TO CONFIRM)
- Slivka, Aggarwal and Sisodia (2012): simulated STT rates, stock-futures arbitrage. TO CONFIRM
- Li and Abdullah (2012), Springer link `10.1057/jdhf.2012.12`: implied transaction costs, Australia. VERIFIED-IN-SOURCES
- Battalio, Figlewski and Neal (2020), *Financial Analysts Journal* 76(1), 82–99. VERIFIED-IN-SOURCES
- Maheshwari and Kediya (2026), SSRN abstract 7696927. VERIFIED-IN-SOURCES
- SEBI retail F&O study (URL in PROP s13; year 2025 or 2026 TO CONFIRM). VERIFIED-IN-SOURCES

**Pricing theory (context)**
- Leland's option-pricing model with transaction costs; Boyle and Vorst (binomial with costs); Black-76; a textbook for parity and box spreads. All TO CONFIRM

**Statistical methods**
- Koenker and Bassett (1978); Andrews (2003); Bertrand, Duflo and Mullainathan (2004); Conley and Taber (2011); Politis and Romano (1994). TO CONFIRM (cited from memory in the proposal)
- References for Newey–West standard errors, the moving-block bootstrap and the Welch statistic: not named in the sources. TO CONFIRM

**Statute and exchange circulars**
- NSE/FATAX/56235 (Apr 2023), read in full. VERIFIED-IN-SOURCES
- NSE/FATAX/41919 (20 Aug 2019); Finance (No. 2) Act 2019, section 99. TO CONFIRM (wording and date not read as primary; Test A rests on it)
- NSE/FATAX/32385 (16 May 2016); NSE/FATAX/63809 (Sep 2024); NSE/FATAX/73524 (31 Mar 2026). TO CONFIRM (URLs given; not read as primary)
- NSE FA64232, FA/73061, FA75961 (transaction charges). TO CONFIRM
- The Act that introduced STT, the pre-2016 Finance Acts, the withdrawal of Section 88E in 2008. TO CONFIRM
- NSE equity-derivatives settlement-price page. VERIFIED-IN-SOURCES
- SEBI rules on education against advice and the May 2026 lagged-data circular. TO CONFIRM

**Secondary and press (use sparingly; prefer primary)**
- Zerodha bulletins 373933, 391488, 259741 and charges page (read 25 Nov 2026); Zerodha and Rupeezy accounts of the 2019 change; Business Standard (24 Mar 2023); Daijiworld report on futures turnover. VERIFIED-IN-SOURCES as locators only

**Data, software and policy**
- National Stock Exchange of India Ltd., daily F&O bhavcopy archive (both URL patterns). VERIFIED-IN-SOURCES
- FrictionBand repository, version 0.1.0 (`CITATION.cff`; URL and DOI TO CONFIRM)
- Python, pytest, Vite, React documentation. TO CONFIRM
- IEEE, Springer Nature and JOSS AI-use policies. VERIFIED-IN-SOURCES

## Appendices (5–7 pages)

- **A. Regime table**: all series from TOML with rate, payer, base, effective date, status and source (REG is the readable copy); the list of rows still to verify.
- **B. Command-line reference**: the six commands with arguments (README table); the two worked examples.
- **C. Reproduction steps**: install, `fb fetch`, `fb test-a`, `fb test-b`, `fb export`, `tools/make_figures.py`; expected row counts (437, 81); test command and counts; the robustness script and its seed.
- **D. Data-rights statement**: source line; no raw files redistributed; derived statistics and a download script only; NSE terms bar reproduction without permission; the per-expiry index-level point from LIM; the website notice.
- **E. AI-assistance statement**: tool name and version (placeholder in README); where used (code, tests, documentation drafts, analysis scripts, slide draft, this outline); what the author wrote and checked; figures script-generated; no AI author. Wording and placement per DTU and supervisor (TO CONFIRM).
- **F. File-format notes**: old format and UDiFF columns used; facts confirmed by opening files; units.
- **G. Planned design against as run**, and the literature-search log (optional).

## Open items before writing (all TO CONFIRM)

1. DTU report format, front-matter order, abstract limit, page count, similarity limit, AI policy, whether the publication rule covers the minor project.
2. Student, supervisor and department details; whether objectives may be reworded.
3. Re-run both test suites on the submission date and record the counts.
4. Rerun of the robustness file on the corrected open-interest panel.
5. Wording and date of NSE/FATAX/41919; all `secondary` and `unverified` rows; the GST base.
6. Whether a long future pays STT at final settlement; whether the 2026 exercise rate applies by exercise date; whether the opt-out facility covered index options through 2021.
7. How option closes are computed; old-format settle price for untraded strikes.
8. Start date of Nifty weekly options (11 Feb 2019, from memory).
9. Source of the "violations close in about two minutes" statement; every bibliographic detail in the reference list.
10. Scopus and Google Scholar search for the novelty statement.
11. AI tool name and version; repository URL and DOI; licence of the regime table.
