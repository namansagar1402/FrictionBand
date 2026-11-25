# Data

All data used by FrictionBand are free daily files from the public archive of the National Stock Exchange of India Ltd. (www.nseindia.com). This document describes the two file formats, how files are fetched, what was actually downloaded, and what the data do not contain.

Raw files are never committed to the repository. The `data/` directory is git-ignored. See "Rights" at the end of this document.

## The two bhavcopy formats

NSE publishes one F&O "bhavcopy" per trading day: a zipped CSV with one row per listed contract. Two formats exist. UDiFF has been the only format since 8 July 2024. Test A (2017–2021) needs the old format; Test B (2025–2026) uses UDiFF.

The parsers are designed to detect the format from the file's header row, not from its date.

| | Old format | UDiFF |
|---|---|---|
| Used for | Test A | Test B |
| File name pattern | `fo{DD}{MON}{YYYY}bhav.csv.zip` | `BhavCopy_NSE_FO_0_0_0_{YYYYMMDD}_F_0000.csv.zip` |
| Trade date column | `TIMESTAMP` | `TradDt` |
| Date format in the file | `DD-MON-YYYY` | `YYYY-MM-DD` |
| Volume unit | Contracts (`CONTRACTS`) | Lots (`TtlTradgVol`) |
| Open interest | `OPEN_INT` | `OpnIntrst`, in units |
| Underlying price in the file | No | Yes, per the proposal; column name to be confirmed |
| Bid and ask | No | No |

### Old format

URL pattern:

```
https://nsearchives.nseindia.com/content/historical/DERIVATIVES/{YYYY}/{MON}/fo{DD}{MON}{YYYY}bhav.csv.zip
```

The archive was still served on 25 November 2026 (probed for 2018, 2019 and 2024 dates). The server rejects HEAD requests; use GET.

Columns, in file order:

| Column | Meaning as used here |
|---|---|
| `INSTRUMENT` | Contract class. `OPTIDX` is an index option, `FUTIDX` an index future |
| `SYMBOL` | Underlying. The study reads `BANKNIFTY` and `NIFTY` |
| `EXPIRY_DT` | Expiry date |
| `STRIKE_PR` | Strike price |
| `OPTION_TYP` | `CE` for a call, `PE` for a put |
| `OPEN`, `HIGH`, `LOW` | Not used by the study |
| `CLOSE` | Closing price. The price used for every option leg |
| `SETTLE_PR` | Settlement price. Used only for the expiring future |
| `CONTRACTS` | Contracts traded that day. Used for the volume filter |
| `VAL_INLAKH` | Not used by the study |
| `OPEN_INT` | Open interest. Used for the run-off outcome |
| `CHG_IN_OI` | Not used; the study compares `OPEN_INT` across two days' files instead |
| `TIMESTAMP` | Trade date |

There is no underlying-price column. Test A takes the index level from the expiring future's settlement price, or implies it from the option chain; see [methods.md](methods.md).

### UDiFF

URL pattern:

```
https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{YYYYMMDD}_F_0000.csv.zip
```

One file holds options, futures and the underlying price.

The study reads the columns below. The file contains further columns, including a settlement price; their names and meanings are not reproduced here and are to be confirmed against a file before use.

| Column | Meaning as used here |
|---|---|
| `TradDt` | Trade date |
| `TckrSymb` | Underlying. Test B reads `NIFTY` |
| `XpryDt` | Expiry date |
| `StrkPric` | Strike price |
| `OptnTp` | `CE` or `PE` for options. A row with any other value is treated as a future |
| `ClsPric` | Closing price. The price used for every leg and for the future |
| `TtlTradgVol` | Volume traded that day, in lots |
| `NewBrdLotQty` | Lot size in units. Units traded are lots times this value |
| `OpnIntrst` | Open interest, in units |

## Facts confirmed by opening files

These were checked on downloaded files during the pilot, not taken from documentation.

| Format | Fact | Consequence |
|---|---|---|
| Old | Columns are as documented above | |
| Old | Options that expire on the day show a settlement price of zero on expiry day | `SETTLE_PR` cannot be used for expiring options. The box statistic uses `CLOSE` and does not need a settlement price |
| Old | The expiring future's settlement price on expiry day is the final settlement price | It is used as the index level. Weekly expiries have no settlement price in the file, so for them the index level is implied from the chain |
| UDiFF | A strike that did not trade carries the previous day's close and a theoretical settlement price | Every leg must be filtered on traded volume |
| UDiFF | Volume is in lots; open interest is in units | Convert before comparing the two |

Still unconfirmed: how the old format fills `SETTLE_PR` for option strikes that did not trade, and exactly how option close and settlement fields are computed. See [limitations.md](limitations.md).

## How closing prices are formed

The futures close is the volume-weighted price of the last half hour of trading, and a future that did not trade gets a theoretical price. This was checked on NSE's settlement-price page. Option closes are believed to follow the same rule, with stale or theoretical values for strikes that did not trade; this is unverified.

A close is therefore an average over half an hour. The call and the put in a pair, or the future and the options, are not priced at the same instant.

## Download etiquette

The files come from a public server that is not designed for bulk scraping. The fetcher (`fb fetch`) is specified to follow these rules, and anyone fetching by other means should too.

- One request every few seconds.
- A browser-like User-Agent.
- GET requests only.
- A SHA-256 manifest of everything downloaded.
- Never re-fetch a file that is already held. Treat the raw directory as an immutable cache.

Downloaded files are untrusted input. The runtime uses only the Python standard library so that the code that reads them can be run in isolated mode (`python -I`).

## What was actually downloaded

| Sample | Format | Files | Days covered | Rows produced |
|---|---|---|---|---|
| Pilot, Test A | Old | 43 | Expiry days, April 2019 – January 2020 | 42 expiries per index (22 before the change, 20 after) |
| Full sample, Test A | Old | 522 | Every weekly expiry day and the trading day before it, January 2017 – December 2021 | 437 index-expiries on 261 expiry dates: 261 Bank Nifty, 176 Nifty; first 5 January 2017, last 30 December 2021 |
| Test B | UDiFF | 81 | Daily, December 2025 – January 2026 and 9 April – 5 June 2026 | 81 daily values: 42 before 1 April 2026 (1 December 2025 to 30 January 2026), 39 after |

The pilot's 43 old-format files fall inside the date range of the full sample, so the file counts are not additive.

In the full Test A sample, 414 of the 437 index-expiries fall on a Thursday, 22 on a Wednesday and 1 on a Tuesday. Days to expiry in the Test B sample range from 8 to 42 calendar days.

The complete archives have not been downloaded. The proposal estimates about 1,240 old-format files for 2017–2021 and about 715 UDiFF files for 2024–2026, roughly 1.5–2.5 GB zipped and under 1 GB once filtered to Nifty and Bank Nifty rows. These are estimates, not measurements.

## What is not in the data

- **No bid or ask.** Neither format carries quotes. No free historical bid/ask source was found.
- **No intraday prices.** One close per contract per day. Closes are half-hour averages, so legs are not synchronous.
- **No underlying price in the old format.**
- **No final settlement price for weekly expiries in the old format.** NSE publishes a separate settlement-price file (`https://nsearchives.nseindia.com/archives/nsccl/sett/FOSett_prce_{DDMMYYYY}.csv`); the file exists but its contents have not been inspected and it is not used.
- **No interest rate.** Test B uses a fixed annual rate (default 5.5%). The proposal notes that a 1% error in the rate moves the gap by at most 0.2 points.
- **No volatility index.** India VIX is listed in the proposal as a control but is not used by the current code.

Other sources named in the proposal and not used by the current code: daily index closes (`https://nsearchives.nseindia.com/content/indices/ind_close_all_{DDMMYYYY}.csv`, probed for 2017 and 2018 dates), the 91-day Treasury-bill yield, BSE Sensex derivatives files (URL responds; content unverified) and GIFT Nifty files (free access unverified).

## Breaks in the data itself

- A closing auction introduced on 3 August 2026 changed how closing prices form. Test B's post-change window should stop on 31 July 2026.
- A further change to settlement windows and to how NSE disseminates files is scheduled around 7 December 2026. Archive paths may move; download before then.
- Listed contracts changed during the sample periods: one weekly expiry per exchange and larger contracts from 20 November 2024, the NSE expiry day moved to Tuesday on 1 September 2025, and the Nifty lot went from 75 to 65 on 30 December 2025. The pilot scripts read expiry dates, and in UDiFF the lot size, from the files themselves.

## Rights

Source: National Stock Exchange of India Ltd. (www.nseindia.com), daily F&O bhavcopy archive.

NSE's terms of use bar reproducing or distributing its content without written permission. This repository therefore contains no raw exchange files. It contains a download script and derived statistics: per-expiry and per-day values computed from the files, and summaries of them.

NSE's separate research data-sharing policy could not be read, and the exact redistribution terms are unverified. See the data-rights section of [limitations.md](limitations.md).
