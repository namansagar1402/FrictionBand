# Limitations

This page collects every caveat and unverified fact recorded in the project proposal, together with points noticed while documenting the data. Read it before relying on any number in this repository.

The short version:

- Test A is a strong descriptive result from closing prices with one event date. It is not yet a publishable causal estimate.
- Test B is suggestive only, and its interpretation rests on a statutory point that has not been confirmed.
- The STT rows from 1 September 2019 onward were read in NSE circulars. The 2016 STT row and every non-STT charge come from secondary sources or memory.

## Measurement

### Closing prices are not tradeable quotes

- All prices are daily closes. The futures close is a volume-weighted average over the last half hour, and option closes are believed to be formed the same way. Legs are therefore not priced at the same instant.
- There is no bid or ask in either file format, and no free historical bid/ask source was found. True no-arbitrage bounds need synchronous quotes.
- How option close and settlement fields are computed is unverified. So is how the old format fills the settlement price for option strikes that did not trade.
- A strike that did not trade carries the previous day's close (confirmed in UDiFF). The scripts require traded volume on every leg and a positive close. The proposal also calls for a check that a close differs from the previous day's; the pilot scripts do not apply it.

### Test A

- **Thin, stale or bid-side prints.** Deep in-the-money closes can be thin, stale, bid-side prints. Published work on US options (Battalio, Figlewski and Neal, 2020) shows in-the-money bids below intrinsic value for liquidity reasons. The before/after contrast on the same strikes removes this only if liquidity was stable. Liquidity changed during the 2020–21 retail boom, which is why the main window is March 2019 to February 2020.
- **"About half the tax" is not explained.** The mean share of 0.48 is an average. The data do not yet show why price settled near the midpoint between what holders would accept and what writers would pay.
- **Sensitivity to leg depth.** The main band gives a pre-change share of 0.48. Nearer strikes give 0.32, and deeper, thinner strikes give 0.36 with much more noise. All three fall to about zero after the change.
- **Post-change spikes.** After the change the mean share is 0.06 but the median is 0.02. In the exported data 18 of the 244 post-change index-expiries exceed 0.25, on 14 dates, and the largest is 1.04. The proposal attributes such values to sharp-move expiries, names four dates (12 March 2020, 24 September 2020, 15 October 2020, 25 March 2021) and says they hit both indices on the same day. In the exported data both indices exceed 0.25 on three of those four dates and on 26 November 2020; on 12 March 2020 only Bank Nifty does, and the remaining nine dates involve one index only. The volatility explanation has not been tested against a volatility series.
- **Before and after overlap in the full sample.** The pilot (April 2019 – January 2020) showed no overlap between pre-change and post-change discounts. In the full sample the smallest pre-change share is 0.19 and the largest post-change share is 1.04, so the two distributions overlap in their tails.
- **Index level.** When the file has no settlement price for the expiring future, the index level is implied from the five nearest call-put pairs. The level does not enter the box discount itself, but it sets the leg filter and the denominator of the share.
- **Few early Nifty observations.** Nifty contributes 7 expiries before 31 August 2017 and 47 between then and the change, against 34 and 105 for Bank Nifty. The start date of Nifty weekly options (11 February 2019 in the proposal) was recalled from memory and is unverified.
- **No controls.** The proposal's design includes controls for India VIX and the day's range. The results do not use them.
- **September 2019 expiries are included.** The proposal's design drops them because a corporate-tax-cut rally fell on 20 September 2019 (not an expiry day). The results keep them.

### Test B

- **Noise.** Daily values swing by 10–20 points from one day to the next, against a predicted effect of 7.5 points. The cross-strike spread doubled after the change, from 1.5 to 3.2 points.
- **Time to expiry.** The gap is more negative at longer times to expiry. The tax alone does not explain that, and the comparison does not control for it.
- **Interest rate.** A fixed annual rate of 5.5% is assumed. The pilot result was unchanged at 4.5% and 6.5%.
- **Short window.** The sample is 42 days before and 39 days after, ending on 5 June 2026.
- **Confounds around the date.** The Budget announced the rise on 1 February 2026. A war and ceasefire ran from 28 February to 8 April 2026 and straddle the tax date, with India VIX moving from about 13.7 to 22.7. The period from 1 February to 8 April is excluded for that reason, which leaves a gap of more than two months between the two samples. NSE transaction charges were also revised on 1 March 2026.
- **Other changes inside the windows.** Intraday position limits and an F&O pre-open session were introduced between 1 October and 6 December 2025. The Nifty lot went from 75 to 65 on 30 December 2025. A closing auction from 3 August 2026 changes how closes form, so any extension must stop on 31 July 2026.
- **No migration is visible.** Nifty futures volume fell by about 9% per day and the futures-to-options volume ratio did not change. The 52% fall in index-futures turnover reported in the press is measured to October 2026 and lies outside the sample.
- **The band may bind only sometimes.** Published evidence finds that after-cost parity violations on Nifty close within about two minutes and that typical gaps are a few points.
- **Bounds are illustrative.** The statutory bounds are for an at-the-money pair at Nifty 25,000 with premiums of 400 and count statutory charges on each traded leg. GST, spreads, margin funding and brokerage are excluded.

### Power

The power simulation used assumed, not fitted, noise. It found that with last-trade-quality prices Test B has no usable power, and that with volume-weighted closes and a band that binds often it detects a full-size effect about 90% of the time with six months each side. The current Test B sample is about two months each side.

## Inference

- **One event per test.** Each test has a single event date. No amount of data on either side changes that.
- **Six independent comparisons.** The Test A placebo test ranks the real shift against 183 placebo shifts, but adjacent placebo windows share most of their expiries. Only 6 windows do not overlap.
- **The p-value is at its floor.** p = 0.0054 is 1/184, the smallest value the test can return. It says the real date ranks first; it does not measure how far ahead it is.
- **Naive statistics.** The Welch statistics printed by the scripts treat expiries or days as independent and ignore serial correlation. They are descriptive only. Ordinary clustered standard errors are not valid with one event date and serially correlated observations.
- **Two outcomes, one sample.** The price outcome and the open-interest outcome are measured on the same expiries. The open-interest outcome uses no prices, so it is free of the closing-price problems, but it is not a second event.
- **The opt-out regime.** The shift at 31 August 2017 is +0.04, which matches the expectation that the "do not exercise" facility does not matter for deep strikes. The facility covered index options from that date until 13 October 2021, so it was also in force for most of the post-change period.
- **Test B was not predicted.** The proposal predicted a shift on the futures-rich side. The data show a shift on the futures-cheap side, as an internal review had warned. The current reading was formed after seeing the data and must be treated as a hypothesis until it is tested on pre-registered terms.
- **Test B has no placebo inference yet.** The naive t on means is about −3. A placebo-date ranking needs data back to 2019 to give at least ten non-overlapping windows; that has not been done.
- **The October 2024 rise is not a dose-response test.** It is about 1.9 points, is declared underpowered in advance, and coincided with an exchange-fee change. It can serve as a sign check only.
- **Design versus implementation.** Several items in the proposal's design were not run as designed. They are listed at the end of [methods.md](methods.md).
- **Novelty.** Three searches and a scripted database search (OpenAlex, Crossref, arXiv) found no study of either test. That is not proof of absence. The search should be repeated on Scopus and Google Scholar and the log kept.
- **Method references.** The method references in the proposal (Koenker and Bassett 1978; Andrews 2003; Bertrand, Duflo and Mullainathan 2004; Conley and Taber 2011; Politis and Romano 1994) were cited from memory. Bertrand, Duflo and Mullainathan and Conley and Taber, the two the report cites, were checked against Crossref on 14 December 2026; the others must be confirmed before use.

### Wording to avoid

- "Tax incidence" without qualification.
- "Immune to volatility". Say "robust to the volatility level".
- That the October 2024 rise is a dose-response test.
- That the tool prices "any" option. Limit claims to liquid, near-the-money contracts.

## Statutory facts

### Open questions that decide interpretation

| Question | Why it matters |
|---|---|
| Does a long future held to expiry pay STT at final settlement? | Decides whether Test B's band is one-sided or two-sided. The statute charges the "sale of a futures"; no source found says whether settlement counts as a sale. Under one answer the futures-cheap bound is about −2.2 before and −2.5 after; under the other about −7.2 and −15.0 |
| Does the April 2026 exercise rate apply by exercise date? | Affects costs for options open across 1 April 2026. NSE/FATAX/73524 says only "transactions executed on or after April 1, 2026" |

Settled on 14 December 2026 from primary documents: the wording and date of NSE/FATAX/41919 (Test A's base change, also in s. 203 of the Finance (No. 2) Act 2019), and the scope and end date of the "do not exercise" facility (see the Regimes section of [methods.md](methods.md)).

### The regime table

- Four rows are `verified`: the STT rows effective 1 September 2019, 1 April 2023, 1 October 2024 and 1 April 2026. Every other row is `secondary` or `unverified`. The list is in [regimes.md](regimes.md).
- No non-STT charge was read from an NSE primary document. The NSE circular PDFs timed out when the table was compiled.
- Before October 2024 NSE used volume slabs. Only the top-slab retail rate is encoded; the slab table was not retrieved.
- Whether NSE circular FA75961 is a further revision of transaction charges is unknown.
- The start date of the ₹10 per crore SEBI fee is not confirmed.
- Stamp duty before 1 July 2020 varied by the client's state and is set to zero.
- The base for GST is stated differently in the regime file and in the proposal (with or without the investor-protection levy).
- STT rows before June 2016 rest on a secondary table, are unverified against the Finance Acts, and are not in the table.
- That trades on IFSC exchanges in foreign currency are outside STT comes from a secondary source.

### The cost engine

- No reconciliation of the engine against real broker contract notes is recorded. The proposal sets a target of at least five notes reconciling to within ₹0.01 per line.
- The only numerical check recorded so far is the proposal's worked example: selling one Nifty lot of 65 units on 15 November 2026 at ₹20 brokerage costs about ₹27.70 excluding STT for an option at ₹150 premium, and about ₹60.61 excluding STT for a future at 25,000.
- Brokerage, bid-ask spreads and margin funding are not statutory and are outside the table. Brokerage can be passed in; the others are not modelled.

## Data rights

- **Source.** National Stock Exchange of India Ltd. (www.nseindia.com), daily F&O bhavcopy archive.
- **No raw files.** NSE's terms of use bar reproducing or distributing its content without written permission. The repository holds a download script and derived statistics only.
- **Terms not fully read.** NSE's redistribution terms are unverified, and its separate research data-sharing policy could not be read.
- **Per-expiry index levels.** The exported website data include, for each expiry, the index level used by Test A. For some expiries that level is the exchange's final settlement price. Whether publishing it is consistent with "derived statistics only" should be reviewed before the site is made public.
- **Lagged data.** The website is designed to show historical dates only, at least 30 days behind the market, in line with SEBI's 2025–26 rules separating education from advice. Those rules were read from secondary sources, and SEBI's May 2026 circular on lagged data is unverified.
- **Archive stability.** A change to settlement windows and to how NSE disseminates files is scheduled around 7 December 2026. Archive paths may move.
- **Other venues.** The BSE derivatives bhavcopy URL responds but its content is unverified. Free access to GIFT Nifty (NSE IX) daily files is unverified.
- **Notice.** Educational and research use only. Not investment advice.

## Project administration and publication

These unverified items from the proposal do not affect the results but affect how they can be used.

- Whether the university's publication rule applies to the minor project, its current similarity limit, and whether it has an AI policy.
- Indexing of every candidate journal and conference.
- The AI-assistance disclosure in the README has a placeholder for the tool name and version that the author must fill in.

## What would strengthen the result

| Step | What it addresses |
|---|---|
| Synchronous quotes: minute candles or better for the option legs and the future | Replaces half-hour average closes with prices taken at the same instant; allows true bounds and a bid-side check on deep in-the-money legs. The proposal names paid minute-data sources; no free historical bid/ask exists |
| The full archive: all old-format files for 2017–2021 and UDiFF files back through earlier tax regimes | More placebo windows. For Test B, data back to 2019 is needed for at least ten non-overlapping windows, and the 1 October 2024 and 1 April 2025 dates become sign and no-change checks |
| A contract-note reconciliation: real broker contract notes compared line by line with the engine | Validates the regime table in use, and one note for a long future held to expiry settles the statutory question behind Test B |
| Reading the remaining primary circulars: the 2016 STT circular and NSE's circulars on the other charges | Moves the remaining regime rows from `secondary` to `verified` |
| The designed regression for Test A, with volatility and range controls | Tests the volatility explanation for post-change spikes and for any residual pre-change variation |
| Pre-registering Test B as a two-sided band with the box spread as placebo | Turns a reading formed after the data into a testable prediction. The box has no futures leg, so a futures-tax effect should not appear in it |
| A Sensex box-spread replication | An out-of-sample check on Test A. Sensex options are taxed like NSE's, so this is a replication, not a control |
| Extending Test B's quantity evidence to October 2026 | Checks the reported fall in index-futures turnover, which lies outside the current window |
| Repeating the prior-work search on Scopus and Google Scholar | Supports or corrects the novelty claim |
