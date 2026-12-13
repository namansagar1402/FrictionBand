# FrictionBand: project handoff

Read this first. It tells you what this folder is, what has been done, what is verified, what is not, and how to work here. Last updated 25 Nov 2026.

This is a finance research and software project. It has nothing to do with Unreal Engine; the Unreal rules in the user-level `CLAUDE.md` do not apply to work in this folder.

## What the project is

A B.Tech project at Delhi Technological University (Mathematics and Computing). It has two halves:

1. **Software.** An open Python library and a static website that encode India's NSE index-derivatives trading costs as a dated, source-cited table and compute the statutory cost of any trade on any date.
2. **Research.** Model-free tests of whether India's Securities Transaction Tax (STT) is priced into derivatives.

**The idea.** STT is charged per side, not per trade: the option seller pays on premium, the option buyer pays on exercise, and only the futures seller pays on traded value. A tax that only one side pays should distort a no-arbitrage relation in one direction, by an amount computable from statute, on the date the rule changes.

## Results so far

Authoritative numbers live in `frictionband/web/public/data/test_a.json` and `test_b.json`, produced by the library. Quote from those, not from memory.

### Test A: the 2019 exercise tax (main result)

Until 31 Aug 2019 an exercised option paid 0.125% of the full contract value; from 1 Sep 2019, 0.125% of intrinsic value. A box (in-the-money call at K1 plus in-the-money put at K2) pays exactly K2 − K1 at expiry, so before the change it should close below its payoff by up to two tax charges.

- Sample: 437 index-expiries (261 Bank Nifty, 176 Nifty), 5 Jan 2017 to 30 Dec 2021.
- Box discount ÷ two old tax charges: mean 0.479, median 0.458 before (193 expiries, all positive); mean 0.062, median 0.020 after (244 expiries, 69% positive).
- Placebo-date test (20 expiries before against 20 after): real shift +0.4948; largest of 183 placebos +0.1006; p = 0.0054, which is the smallest value the test can return. Only 6 windows do not overlap.
- Second outcome, no prices: in-the-money open interest left at the expiry close, as a share of the previous day's, was 0.16 and 0.11 in the two taxed regimes and 0.59 after. Out-of-the-money was unchanged (1.74, 1.80, 1.80). Placebo shift −1.6222 against a largest placebo of −0.6343.
- Twelve robustness checks leave the result standing; see `pilot/out/robustness/robustness_a.md`.

### Test B: the 2026 futures tax (suggestive only)

On 1 Apr 2026 futures STT rose from 0.02% to 0.05% of notional (7.5 points at Nifty 25,000). The daily gap between the Nifty future and the option-implied forward sits below zero. Its 20th percentile moved from −7.14 to −14.59 while its 80th percentile moved from −2.85 to −2.75. Only 42 days before and 39 after, one event, large daily noise, and the shift is on the opposite side from the original prediction.

### Wording rules (these were corrected after review; do not regress)

- Do not say the discount "vanished" or "is zero". Say "fell to almost nothing" or "close to zero".
- Do not call the two Test A outcomes "independent". They are measured on the same expiries and one event.
- Do not say "no overlap" between periods. In the full sample the smallest pre-change value is 0.19 and the largest post-change value is 1.04.
- Do not call post-change spikes "volatility artefacts". Dropping the sharpest-move days lowers the post-change mean only from 0.062 to 0.046.
- "About half the tax" is an unexplained average. Do not attribute it to a mechanism.
- Test B is always labelled suggestive. It does not confirm a tax effect.
- p = 0.0054 means "ranks first of 184", not strength of evidence.
- The dose slope is 0.44 points per point of *two* tax charges.
- Use "to our knowledge" for novelty. Searches found no prior study, which is not proof.
- `report/REPORT-OUTLINE.md` section 4 has the full list of statements not to make.

## What is in the folder

```
B.Tech Project/                     git repository, branch main
  CLAUDE.md                         this file
  FrictionBand-Minor-Project-Proposal.md   idea, design, full results (section 0), corrections, open facts
  report/
    REPORT-OUTLINE.md / .docx       writing plan with a numbers sheet and source-disagreement table
    FrictionBand-Project-Report.docx / .pdf        built in a separate session; untracked
    FrictionBand-Project-Summary.docx / .pdf       built in a separate session; untracked
    FrictionBand-Project-Presentation.pptx         built in a separate session; untracked
  frictionband/                     the library and website
    config/regimes.toml             dated STT and fee table; every row has source and status
    src/frictionband/
      costs/                        regime loader, cost engine, statutory bounds, exercise-or-sell
      ingest/                       parsers for both NSE daily formats; polite downloader
      study/                        measure, placebo, test_a, test_b
      export.py, cli.py             JSON export; command line (fetch, test-a, test-b, export, costs, regimes)
    tests/                          pytest suite
    tools/make_figures.py           eight publication figures -> reports/figures/
    docs/                           methods, data, regimes, limitations
    web/                            Vite + React + TypeScript static site
    data/                           extraction cache (git-ignored)
  pilot/
    scripts/                        original analysis scripts (fetch, test_a, pilot_analysis, robustness_a)
    out/                            derived CSVs; out/robustness/ holds the robustness report
    data/raw_old/, data/raw_udiff/  downloaded NSE files, about 350 MB (git-ignored)
  .claude/launch.json               preview config "frictionband-web" (port 4173)
```

Also outside the folder: a 13-slide viva deck as a Slides artifact at https://claude.ai/artifact/EDVNPNvFZVKpgaLat2fSYt (private to the owner). It still uses the old ochre-and-indigo colours.

The three report files and the presentation in `report/` were produced in a different session from the one that wrote this handoff. They have not been checked against the wording rules above or against the current numbers. Check before relying on them.

## How to run things

All commands from `frictionband/` unless stated.

| Task | Command |
|---|---|
| Library tests | `python -m pytest` |
| Tests including reruns on the real files | set `FRICTIONBAND_RAW_OLD`, `FRICTIONBAND_RAW_UDIFF` to the two `pilot/data` folders and `FRICTIONBAND_CACHE` to `frictionband/data/cache/panel_a`, then `python -m pytest` |
| Regenerate website data | `python -I -c "import sys; sys.path.insert(0, r'<abs>\frictionband\src'); from frictionband.cli import main; sys.exit(main(['export', r'<abs>\pilot\data\raw_old', r'<abs>\pilot\data\raw_udiff', r'<abs>\frictionband\web\public\data', '--cache', r'<abs>\frictionband\data\cache\panel_a']))"` |
| Figures | `python tools/make_figures.py` |
| Robustness report | from the project root: `python -I pilot\scripts\robustness_a.py` |
| Website tests and build | in `web/`: `npm test -- --run`, then `npm run build` |
| Website preview | preview config `frictionband-web`, or in `web/`: `npm run preview` (serves the built `dist/`, so rebuild first) |

Last verified counts: 393 passed and 8 skipped without the real-data variables (14 Dec 2026; the real-data run was not repeated after the status-flag change); 35 website tests.

## Conventions and constraints

- **Standard library only at runtime.** The package must import under `python -I`. No pandas, numpy, pydantic or YAML in `src/`. pytest is the only development dependency. matplotlib is used only by `tools/make_figures.py`.
- **Downloaded exchange files are untrusted.** Read anything under `pilot/data/` only with isolated Python (`python -I`). pandas and numpy are not importable in that mode on this machine.
- **Downloads need the user's go-ahead.** Approved so far: the files already in `pilot/data/` (525 old-format files covering every weekly expiry day and the day before it for 2017–2021, and 81 UDiFF files for Dec 2025 – Jan 2026 and 9 Apr – 5 Jun 2026). Anything more, including BSE files, needs a fresh yes.
- **Never redistribute raw NSE data.** NSE's terms bar reproducing its content. The repository and website carry derived statistics only. `test_a.json` includes per-expiry index levels; the user has been told and has not yet decided whether to drop them before any public hosting.
- **One source of truth for numbers.** The website computes every displayed figure from the JSON files. Do not hard-code results in page text.
- **Website colours are tokens.** Change colours only in `web/src/styles/tokens.css`. The palette is "Stone and antique gold": gold `#8a6a1f` for the taxed / before side, stone `#57534e` for the after side. The variables are still named `--ochre` and `--indigo`. Never use red and green for the two sides.
- **Website compliance.** Historical data only, no buy or sell wording, and the footer notice "Educational and research use only. Not investment advice."
- **Code style.** Type hints everywhere, frozen dataclasses, functions under about 50 lines, no `print()` in library code, tests written first. TypeScript is strict with no `any`.
- **Git.** Commit only when the user asks. The repository author is a placeholder ("FrictionBand authors", `author@frictionband.invalid`) because the user had no preference; never put personal details in commits or files without being asked. Nothing has been pushed anywhere.
- **The report must be in the students' own words.** DTU applies a similarity limit, reported as 20%. `REPORT-OUTLINE.md` is deliberately a writing plan, not prose to paste. Publishers and DTU expect AI assistance to be disclosed.

## Known issues and unfinished work

- **Rate table not packaged.** `regimes.toml` is found relative to the repository, so a non-editable install fails unless `FRICTIONBAND_REGIMES` is set.
- **No contract-note reconciliation.** The cost engine is checked against worked examples only. It needs real broker contract notes from the user.
- **No linting or type-checking.** ruff and mypy are not installed.
- **`pilot/out/test_a_full.csv` is the pre-fix pilot file.** Four expiries around Diwali differ from the library's corrected output. The library output is authoritative.
- **Deck and figures use the old palette.** The website was recoloured; the viva deck and `reports/figures/` were not.
- **Stone and gold are close in brightness** (about 1.5:1 in light, 1.1:1 in dark). The two chart series are told apart by hue, position and labels. Darkening the stone for chart marks is a one-line change if asked.
- **Website checks not done:** after the palette change only the light overview page was viewed; phone widths and other browsers were checked only by the agent that built the redesign.

## Facts still unverified

Do not state these as fact. The proposal (section 12) and the outline list more.

- **Whether a long future held to expiry pays STT at final settlement.** This decides whether Test B's band is one-sided or two-sided. Three rounds of search could not settle it (the statute's wording leans towards "no"; one 2016 blog says "yes"). One expiry-day contract note for a long index future would.
- The 1 Jun 2016 STT row and every non-STT charge (exchange fee, levy, SEBI fee, stamp duty, GST) come from secondary sources.
- How NSE computes option closing prices (futures: last-half-hour VWAP, confirmed only from search snippets of NSE's page).
- Whether the April 2026 exercise rate applies by exercise date; circular NSE/FATAX/73524 says only "transactions executed on or after April 1, 2026".
- Full texts of the cited papers were not read; claims were checked against abstracts only.

## Verified on 14 Dec 2026 (primary documents read)

- **The 2019 change (Test A's basis):** Finance (No. 2) Act 2019, s. 203, amends s. 99 of the Finance (No. 2) Act 2004 with effect from 1 Sep 2019: "settlement price" becomes "intrinsic value"; rate unchanged. NSE/FATAX/41919, 20 Aug 2019, says the same.
- **STT circulars 56235 (1 Apr 2023), 63809 (dated 9 Sep 2024, effective 1 Oct 2024; exercise rate "No Change") and 73524 (31 Mar 2026)** match `regimes.toml`. Those four STT rows are now `verified` in `regimes.toml`, `regimes.json`, `docs/` and the report.
- **"Do not exercise" facility:** from the Aug 2017 expiry, for cash-settled equity options *including index options*, three ITM strikes nearest settlement (SEBI board memo Oct 2022, para 2.1); withdrawn from 14 Oct 2021 (NCL/CMPT/49775); restored from 28 Apr 2022 for stock options only. It does not affect main-band legs (depth ≥ 3τ), because abandoning pays only when intrinsic value is below the tax. The old claim that the main band excludes the facility's strikes was wrong and has been corrected in the report and in `docs/`.
- The 0.125% exercise rate dates from 1 Jun 2008, not 2016 (secondary source).
- **All 22 original citations:** bibliographic fields match Crossref and OpenAlex. Li and Abdullah [12] use Australian data. Battalio et al. [13]: the abstract says "American-style", not "United States".

## History in brief

1. A spec for a Leland-model pricing band and a pass-through regression was reviewed with about 26 research agents. A power simulation showed that regression cannot be identified on closing prices, and a war-driven volatility spike (28 Feb – 8 Apr 2026) straddles the April 2026 tax date.
2. The project was reframed around model-free tests of side-specific tax. A pilot on 124 files showed the 2019 box-spread break; the full 2017–2021 run confirmed it.
3. The library, command line, website, figures and documentation were built by parallel agents and integrated.
4. An independent code review found one high-severity bug (a wrong "previous day" in four Diwali-week expiries) and several medium ones. All were fixed except the packaging issue. Three missing days were downloaded and all results regenerated.
5. A report outline and a viva deck were drafted. Cross-checking them against the data caught several overstatements, now recorded in the wording rules above.
6. The website was redesigned as a research publication and recoloured.

## Working with this user

- They are short on time and prefer work fanned out to many parallel agents, but agents editing the same files or sharing the browser pane collide; say so plainly when more agents would not help.
- A message sent while a batch of agent launches is in flight cancels the batch. Relaunch in small batches.
- They respond well to short status updates, tables of results, and clickable choices.
- Report corrections to your own earlier statements openly; this project's credibility depends on it.
