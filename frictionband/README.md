# FrictionBand

FrictionBand is a Python library and a static website about the statutory trading costs of India's NSE index derivatives. It does two things. It encodes Securities Transaction Tax (STT), exchange charges, the SEBI fee, the investor-protection levy, stamp duty and GST as a dated, source-cited regime table, and computes itemised statutory costs for any trade on any date the table covers. It also runs two model-free tests of whether side-specific STT is capitalised into prices, using free daily closing files from the exchange.

> Educational and research use only. Not investment advice.

## The idea

India's STT on derivatives is charged per side, not per trade: the option seller pays on premium, the option buyer pays on exercise, and only the seller of a future pays on traded value. If such a tax binds on prices, each no-arbitrage relation should be distorted in one specific direction, by an amount that can be computed from the statute alone. The distortion should appear or vanish on the exact date the rule changed, and two Indian rule changes allow that to be checked without a pricing model or a volatility estimate.

## Results so far

All figures below come from daily closing prices and open interest. Definitions are in [docs/methods.md](docs/methods.md); caveats are in [docs/limitations.md](docs/limitations.md).

### Test A: the September 2019 change in the exercise-tax base (main result)

Until 31 August 2019 an exercised option paid 0.125% of full contract value; from 1 September 2019 it paid 0.125% of intrinsic value. A box spread held to expiry was therefore worth up to two tax charges less than its payoff before the change, and about its payoff after.

Sample: 522 daily files, 437 index-expiries (261 Bank Nifty, 176 Nifty), 5 January 2017 to 30 December 2021.

Outcome 1 is the expiry-day box discount as a share of two old tax charges. A share of 1.0 would mean the tax was fully capitalised into price.

| Regime | Index | Expiries | Mean share | Median share | Share positive | Mean discount (points) |
|---|---|---|---|---|---|---|
| Taxed on contract value, no opt-out (to 30 Aug 2017) | Bank Nifty | 34 | 0.49 | 0.48 | 100% | 27.1 |
| | Nifty | 7 | 0.40 | 0.44 | 100% | 9.2 |
| Taxed on contract value, opt-out available (to 31 Aug 2019) | Bank Nifty | 105 | 0.47 | 0.43 | 100% | 31.3 |
| | Nifty | 47 | 0.51 | 0.48 | 100% | 14.2 |
| Taxed on intrinsic value (from 1 Sep 2019) | Bank Nifty | 122 | 0.09 | 0.03 | 70% | 6.2 |
| | Nifty | 122 | 0.04 | 0.02 | 68% | 1.1 |

| Summary | Before 1 Sep 2019 | After |
|---|---|---|
| Index-expiries | 193 | 244 |
| Mean share | 0.48 | 0.06 |
| Median share | 0.46 | 0.02 |
| Main window (Mar 2019 – Feb 2020), mean share | 0.49 (52 expiries) | 0.01 (52 expiries) |

Outcome 2 is the open interest left at the expiry close as a share of the previous day's. It uses no prices.

| Regime | Expiries | In-the-money strikes | Out-of-the-money strikes |
|---|---|---|---|
| Taxed on contract value, no opt-out | 41 | 0.16 | 1.74 |
| Taxed on contract value, opt-out available | 152 | 0.11 | 1.80 |
| Taxed on intrinsic value | 244 | 0.59 | 1.80 |

Placebo-date test (20 expiries each side of a break, 183 placebo break dates):

| Outcome | Shift at 1 Sep 2019 | Largest placebo shift | p-value |
|---|---|---|---|
| Box share | +0.495 | +0.10 (8 Apr 2021) | 0.0054 |
| Log gap between in-the-money and out-of-the-money retained open interest | −1.62 | −0.63 (17 Jan 2019) | 0.0054 |

How to read this. A price outcome and a quantity outcome both break on the tax date, in the predicted direction. About half of the statutory charge shows up in the closing price of the box. The p-value of 0.0054 is the smallest this test can return with 183 placebos, and only 6 of the placebo windows do not overlap, so 6 is the honest count of independent comparisons.

### Test B: the April 2026 rise in futures tax (suggestive only)

On 1 April 2026 the tax on selling a future rose from 0.02% to 0.05% of traded value, a change of 7.5 points at Nifty 25,000. Test B measures the daily gap between the Nifty future and the synthetic future implied by a call and a put at the same strike, scaled to Nifty 25,000.

On 81 trading days (42 in December 2025 – January 2026 and 39 from 9 April to 5 June 2026) the 20th percentile of the daily gap moved from −7.1 to −14.6 points, the median from −5.0 to −8.3, and the 80th percentile did not move (−2.85 to −2.75). The lower part of the distribution therefore shifted by about the statutory amount and the upper part did not.

This is not an established result. The shift is on the futures-cheap side, the opposite of the project's original prediction; it fits the statute only if a long future also bears the tax when it exits, which has not been confirmed. There is one event date, daily values swing by 10–20 points, the cross-strike spread roughly doubled after the change, and the only test statistic is a naive Welch t of about −3 that ignores serial correlation. Read it as a hypothesis for a pre-registered follow-up.

## Quick start

Requirements: Python 3.11 or later. The runtime uses only the standard library. Tests use pytest. The website needs Node.js and npm.

Install in editable mode and run the tests from the repository root:

```
python -m pip install -e ".[dev]"
python -m pytest
```

Without installing, put `src` on the path and call the module directly:

```
# bash
PYTHONPATH=src python -m frictionband.cli regimes --date 2019-08-29

# PowerShell
$env:PYTHONPATH = "src"; python -m frictionband.cli regimes --date 2019-08-29
```

### Itemised costs for one trade

Selling one Nifty option lot of 65 units at a premium of ₹150 on 15 November 2026, with a flat ₹20 brokerage:

```
fb costs --date 2026-11-15 --instrument option --side sell --price 150 --quantity 65 --brokerage 20
```

For reference, the rates in `config/regimes.toml` give these items by hand for a premium value of ₹9,750: STT ₹14.625 (0.15% of premium, seller), exchange charge about ₹3.46, SEBI fee about ₹0.01, GST about ₹4.23, and no stamp duty because stamp duty falls on the buyer. With brokerage that is about ₹27.70 excluding STT, which is the worked check stated in the project proposal.

The exercise-tax change can be seen by pricing the same exercise on either side of 1 September 2019 (see `fb costs --help` for how `--price` is used on the exercise side):

```
fb costs --date 2019-08-29 --instrument option --side exercise --price 10 --quantity 1 --settlement 11000 --strike 10990 --type call
fb costs --date 2019-09-05 --instrument option --side exercise --price 10 --quantity 1 --settlement 11000 --strike 10990 --type call
```

At 0.125% of contract value the first charge is 13.75 per unit on an option with 10 points of intrinsic value; at 0.125% of intrinsic value the second is 0.0125.

### Website

```
cd web
npm install
npm run dev        # local development server
npm run build      # static build in web/dist
npm run preview    # serve the static build locally
```

The site is static. Every chart reads the JSON files in `web/public/data/`, so it needs no server-side code.

### Regenerating results and figures

Raw exchange files are not in the repository. Download them first, then run the tests and the export. Directory names below are examples; everything under `data/` is git-ignored. Check `fb fetch --help` for the date format and the exact meaning of each day selector.

```
fb fetch old   data/raw/old   thursdays       2017-01-01 2021-12-31
fb fetch old   data/raw/old   prior_thursdays 2017-01-01 2021-12-31
fb fetch udiff data/raw/udiff weekdays        2025-12-01 2026-01-31
fb fetch udiff data/raw/udiff weekdays        2026-04-09 2026-06-05

fb test-a data/raw/old --cache data/cache --out reports
fb test-b data/raw/udiff --rate 0.055 --out reports
fb export data/raw/old data/raw/udiff web/public/data
python tools/make_figures.py
```

`tools/make_figures.py` writes the report figures to `reports/figures/`; see the script's header for its arguments. Because the runtime has no third-party dependencies, commands that read downloaded files can be run in Python's isolated mode (`python -I -m frictionband.cli ...`) once the package is installed; isolated mode ignores `PYTHONPATH`.

## Command-line interface

Invoke as `fb <command>` after `pip install -e .`, or as `python -m frictionband.cli <command>` from the repository root with `src` on the path.

| Command | Purpose |
|---|---|
| `fb fetch <old\|udiff> <out_dir> <weekdays\|thursdays\|prior_thursdays> <start> <end>` | Polite download of NSE daily F&O files in either format |
| `fb test-a <raw_old_dir> [--cache DIR] [--out DIR]` | Run Test A, print the summary, write the per-expiry CSV |
| `fb test-b <raw_udiff_dir> [--rate 0.055] [--out DIR]` | Run Test B at the given annual interest rate |
| `fb export <raw_old_dir> <raw_udiff_dir> <web_data_dir>` | Regenerate the website's JSON files |
| `fb costs --date YYYY-MM-DD --instrument option\|future --side buy\|sell\|exercise --price P --quantity Q [--brokerage B] [--settlement S --strike K --type call\|put]` | Itemised statutory costs for one trade |
| `fb regimes [--date YYYY-MM-DD]` | Print the rates in force |

## Repository layout

```
frictionband/
  config/regimes.toml        dated rate table, one source and status flag per row
  src/frictionband/
    costs/                   regime loader, cost engine, statutory bounds
    ingest/                  bhavcopy parsers for both NSE file formats, polite fetcher
    study/                   measure, placebo, test_a, test_b
    export.py                writes the website's JSON files
    cli.py                   the fb command
  tests/                     pytest suite
  tools/make_figures.py      figure script
  reports/figures/           generated figures
  web/                       Vite + React static site; reads web/public/data/*.json
  data/                      raw files and caches (git-ignored)
  docs/                      methods, data, regimes, limitations
```

## Documentation

| File | Contents |
|---|---|
| [docs/methods.md](docs/methods.md) | Definitions of both statistics, filters, placebo-date inference, how to read each outcome |
| [docs/data.md](docs/data.md) | The two NSE file formats, URL patterns, download etiquette, sample sizes, what the data lack |
| [docs/regimes.md](docs/regimes.md) | Every row of the rate table with rate, payer, base, source and status |
| [docs/limitations.md](docs/limitations.md) | Caveats and unverified facts, and what would strengthen the result |

## Data and licensing of data

Source: National Stock Exchange of India Ltd. (www.nseindia.com), daily F&O bhavcopy archive.

Raw exchange files are not redistributed in this repository. It contains derived statistics and a download script only. NSE's terms of use bar reproducing or distributing its content without written permission; anyone who downloads files with `fb fetch` is responsible for complying with those terms. See [docs/data.md](docs/data.md) and the data-rights section of [docs/limitations.md](docs/limitations.md).

## Status and limitations

Version 0.1.0. This is research software from a student project and the results are preliminary.

- Prices are daily closes, which are half-hour averages, not synchronous tradeable quotes. There is no bid/ask data.
- Each test has a single event date. Test A has six non-overlapping placebo windows.
- Four rows of the regime table (the STT rows from September 2019 onward) have been read in primary circulars; every other row carries a `secondary` or `unverified` flag.
- Whether a long future held to expiry pays STT at final settlement is not confirmed, and Test B's interpretation depends on it.
- The cost engine has not yet been reconciled against real broker contract notes.

The full list is in [docs/limitations.md](docs/limitations.md). Read it before relying on any number here.

## AI-assistance disclosure

An AI coding assistant was used to write code, documentation drafts and analysis scripts for this project.

- Tool and version: **[TO BE FILLED IN BY THE AUTHOR: assistant name and version]**
- Where it was used: source code, tests, documentation drafts, analysis scripts.
- The author reviewed all content and is responsible for all of it. No AI system is listed as an author.
- Every figure is generated by scripts in this repository from data; no generative-AI images are used.

## Website notice

The website carries this fixed notice: "Educational and research use only. Not investment advice." Its design rules are: historical dates only, at least 30 days behind the market; derived statistics, not raw exchange files; no buy or sell wording, price targets or return claims.

## How to cite

Citation metadata is in [CITATION.cff](CITATION.cff). In plain text:

> FrictionBand authors (2026). FrictionBand: a dated cost-regime engine and model-free tests of side-specific transaction taxes in Indian index derivatives. Version 0.1.0. Repository URL and DOI: to be confirmed.

## Licence

Code is released under the MIT licence; see [LICENSE](LICENSE). The project proposal suggests releasing the regime table as data under CC BY 4.0; that is to be confirmed, and until it is the MIT licence in this repository is the only licence granted. The licence does not cover NSE's data, which remains subject to NSE's own terms.
