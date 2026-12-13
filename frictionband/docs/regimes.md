# Cost regimes

This is a readable copy of `config/regimes.toml`, the dated rate table for NSE index futures and index options. The TOML file is the authority; if this page and the file disagree, the file is what the code uses.

## How the table works

- The table covers dates from 1 June 2016.
- Each charge is a separate series. A row applies from its effective date until the day before the next row of the same series.
- Rates in the file are fractions of the stated base (0.0005 means 0.05%). They are shown here as percentages.
- Every row carries a source and a status flag.
- The exercise-tax base is a field of its own, not just a rate, because the September 2019 change was a change of base and not of rate.

## Status flags

| Flag | Meaning |
|---|---|
| `verified` | Read in a primary document that this project could open |
| `secondary` | Taken from a broker bulletin or another secondary source |
| `unverified` | Recalled or inferred. Confirm against the circular before relying on it |

Four rows are `verified`: the STT rows effective 1 September 2019, 1 April 2023, 1 October 2024 and 1 April 2026, each read in its NSE circular on 14 December 2026.

## Who pays what

| Charge | Paid by | Base |
|---|---|---|
| STT on option sale | Option seller | Premium |
| STT on option exercise | Option buyer, when an in-the-money option is exercised | Settlement price × quantity until 31 August 2019; intrinsic value from 1 September 2019 |
| STT on futures sale | Futures seller | Traded value |
| Exchange transaction charge | Both sides | Traded value (futures), premium (options) |
| Investor-protection levy | Both sides | Traded value (futures), premium (options) |
| SEBI turnover fee | Both sides | Traded value (futures), premium (options) |
| Stamp duty | Buyer only | Traded value (futures), premium (options) |
| Service tax, then GST | Not stated in the table; it is levied on other charges | Brokerage plus the charges listed under "Service tax and GST" below |

STT is charged on every sale, including a sale that closes a long position.

## Securities Transaction Tax

| Effective from | Option sale (seller, on premium) | Option exercise (buyer) | Exercise base | Futures sale (seller, on traded value) | Status | Source |
|---|---|---|---|---|---|---|
| 1 Jun 2016 | 0.05% | 0.125% | Settlement (full contract value) | 0.01% | secondary | NSE/FATAX/32385 (16 May 2016), as cited in NSE/FATAX/56235 |
| 1 Sep 2019 | 0.05% | 0.125% | Intrinsic value | 0.01% | verified | NSE/FATAX/41919 (20 Aug 2019), `https://archives.nseindia.com/content/circulars/FATAX41919.pdf`; Finance (No. 2) Act 2019, s. 203, amending s. 99 of the Finance (No. 2) Act 2004 |
| 1 Apr 2023 | 0.0625% | 0.125% | Intrinsic value | 0.0125% | verified | NSE/FATAX/56235 (1 Apr 2023), `https://archives.nseindia.com/content/circulars/FATAX56235.pdf` |
| 1 Oct 2024 | 0.10% | 0.125% | Intrinsic value | 0.02% | verified | NSE/FATAX/63809 (9 Sep 2024), `https://archives.nseindia.com/content/circulars/FATAX63809.pdf`; exercise rate stated as no change |
| 1 Apr 2026 | 0.15% | 0.15% | Intrinsic value | 0.05% | verified | NSE/FATAX/73524 (31 Mar 2026), `https://archives.nseindia.com/content/circulars/FATAX73524.pdf` |

"Settlement" means settlement price × quantity. "Intrinsic value" means (settlement price − strike) × quantity on the in-the-money side.

The two rows the tests rely on are 1 September 2019 (Test A: the base changes, the rate does not) and 1 April 2026 (Test B: the futures rate rises from 0.02% to 0.05%).

## NSE exchange transaction charge

Both sides pay. Futures are charged on traded value and options on premium. Before 1 October 2024 NSE used volume slabs; the rows before that date are the top-slab rates that a retail client paid, and the lower slabs were not retrieved.

| Effective from | Futures (of traded value) | Options (of premium) | Status | Source |
|---|---|---|---|---|
| 1 Jun 2016 | 0.0019% | 0.05% | unverified | Recalled retail slab; slab table not retrieved |
| 1 Jan 2021 | 0.002% | 0.053% | unverified | 6% increase reported by Business Standard (24 Mar 2023); exact percentages not retrieved |
| 1 Apr 2023 | 0.0019% | 0.05% | secondary | Zerodha bulletin 373933 |
| 1 Apr 2024 | 0.00188% | 0.0495% | secondary | Zerodha bulletin 373933 |
| 1 Oct 2024 | 0.00173% | 0.03503% | secondary | Zerodha bulletin 391488 (NSE FA64232) |
| 1 Mar 2026 | 0.00183% | 0.03553% | secondary | zerodha.com/charges read 25 Nov 2026; NSE circular FA/73061 not opened |

## Investor Protection Fund Trust levy

Both sides pay. Futures are charged on traded value and options on premium.

| Effective from | Futures | Options | In rupees | Status | Source |
|---|---|---|---|---|---|
| 1 Jun 2016 | 0.0000001% | 0.0000001% | ₹0.01 per crore | secondary | Business Standard (24 Mar 2023) |
| 1 Apr 2023 | 0.0001% | 0.0005% | ₹10 per crore of value; ₹50 per crore of premium | secondary | Business Standard (24 Mar 2023) |
| 1 Mar 2026 | 0.0000001% | 0.0000001% | ₹0.01 per crore | secondary | zerodha.com/charges read 25 Nov 2026 |

According to the proposal, the March 2026 change folded the old levy into the exchange transaction charge, so the total outflow did not change.

## SEBI turnover fee

Both sides pay, on traded value (futures) or premium (options).

| Effective from | Rate | In rupees | Status | Source |
|---|---|---|---|---|
| 1 Jun 2016 | 0.00015% | ₹15 per crore | unverified | Recalled |
| 1 Jun 2019 | 0.0001% | ₹10 per crore | secondary | zerodha.com/charges read 25 Nov 2026; start date not confirmed |

## Stamp duty

The buyer pays. Futures are charged on traded value and options on premium.

| Effective from | Futures | Options | Status | Source |
|---|---|---|---|---|
| 1 Jun 2016 | 0 (not modelled) | 0 (not modelled) | unverified | Varied by the client's state before 1 July 2020 |
| 1 Jul 2020 | 0.002% | 0.003% | secondary | Uniform stamp duty from 1 July 2020; Zerodha bulletin 259741 |

The zero before July 2020 is a modelling gap, not a statement that no duty was due.

## Service tax and GST

| Effective from | Rate | Status | Source |
|---|---|---|---|
| 1 Jun 2016 | 15% | unverified | Service tax with cesses before GST, recalled |
| 1 Jul 2017 | 18% | secondary | GST at 18%; zerodha.com/charges read 25 Nov 2026 |

The base is to be confirmed. The comment in `config/regimes.toml` says the tax is charged on brokerage plus the exchange transaction charge, the SEBI fee and the investor-protection levy. The proposal's charges table lists brokerage, the transaction charge and the SEBI fee only. The two differ by the tax rate times the levy.

## Rows still to be verified against primary circulars

Every row except the four `verified` STT rows. In order of importance to the results:

| Series | Row | What to check |
|---|---|---|
| STT | 1 Apr 2026 | Rates confirmed in NSE/FATAX/73524. Still open: whether the 0.15% exercise rate applies by exercise date; the circular says only "transactions executed on or after April 1, 2026" |
| STT | 1 Jun 2016 | NSE/FATAX/32385 itself (currently known only as cited in a later circular) |
| Exchange charge | 1 Jun 2016 and 1 Jan 2021 | Both recalled. The pre-October-2024 slab table was not retrieved; the 2021 percentages are not exact |
| Exchange charge | 1 Apr 2023, 1 Apr 2024, 1 Oct 2024 | NSE's own circulars (currently from broker bulletins) |
| Exchange charge | 1 Mar 2026 | NSE circular FA/73061, and whether NSE circular FA75961 is a further revision |
| Investor-protection levy | All three rows | NSE's own circulars |
| SEBI fee | 1 Jun 2016 | Rate (recalled) |
| SEBI fee | 1 Jun 2019 | Start date |
| Stamp duty | Before 1 Jul 2020 | State-wise duty is not modelled |
| Stamp duty | 1 Jul 2020 | Primary notification |
| Service tax and GST | Both rows | Rate before July 2017 (recalled); the base in both periods |

None of the non-STT charges was read from an NSE primary document: when the table was compiled the NSE circular PDFs timed out.

## Outside the table

- **Before 1 June 2016.** The proposal lists earlier STT rows (from 1 June 2008 and 1 June 2013); a secondary source dates the 0.125% exercise rate to 1 June 2008. They rest on a secondary table, are unverified against the Finance Acts, and are not in the regime file.
- **Final settlement of a long future.** The statute charges the sale of a future. Whether final cash settlement of a long future held to expiry counts as a sale has not been established. The table encodes the sale only.
- **IFSC exchanges.** Trades on IFSC exchanges in foreign currency are outside STT according to a secondary source. They are not modelled.
- **Brokerage.** Brokerage is an input to the cost engine, not a row in the table.

## Licence of the table

To be confirmed. The proposal suggests CC BY 4.0 for the regime table; the repository currently carries the MIT licence only.
