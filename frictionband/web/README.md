# FrictionBand website

Static research site for the FrictionBand project: one-sided footprints of India's
Securities Transaction Tax in index-option and index-futures prices.

Educational and research use only. Not investment advice. Derived statistics only; data source: NSE.

## Run

Needs Node 22 or newer (built and tested with Node 24).

```bash
npm install
npm run dev              # development server with hot reload
npm test -- --run        # unit tests (cost engine, data-shape guards, statistics)
npm run build            # type-check, then build into dist/
npm run preview -- --port 4173 --strictPort    # serve the built site
```

## Demo offline

`dist/` is self-contained: fonts are bundled, there is no CDN, and the only requests are
to its own `data/*.json` files. Build once while online (`npm install` needs the network),
then the laptop can be offline.

1. `npm run build`
2. `npm run preview -- --port 4173 --strictPort`
3. Open `http://localhost:4173/?present=1#/` — `?present=1` scales type and charts by 125% for a projector.

Any static file server works, from any folder or sub-path, because asset URLs are relative
and routing uses the URL hash. For example, with no Node at all:

```bash
cd dist && python -m http.server 4173
```

Opening `dist/index.html` straight from disk (`file://`) does not work: browsers block
module scripts and `fetch` on `file://` pages. Use one of the servers above.

Put `?present=1` before the `#` so it survives moving between pages. The theme follows the
system setting; the button in the header overrides it and the choice is remembered.

## Pages

| Route | What it shows |
|---|---|
| `#/` | The principle, the headline numbers, one chart of the 2019 break |
| `#/evidence` | Test A in full (series, regime table, placebo histograms, open interest) and Test B, labelled suggestive |
| `#/costs` | Statutory cost calculator, comparison with the previous regime, the pre-2019 exercise trap |
| `#/methods` | Definitions, filters, placebo procedure, limits, regime table with sources, notices |

## Data

The site reads four files at runtime with relative `fetch("data/…")` calls:
`public/data/test_a.json`, `test_b.json`, `regimes.json`, `meta.json`. They are produced by the
analysis pipeline and are not edited here. To update the site, replace the files and rebuild
(or drop new files into `dist/data/`).

Every file is shape-checked on load (`src/data/guards.ts`). If a file is missing or has the
wrong shape, the page says which file and which field, instead of rendering blank.

## Layout

```
src/
  app/        theme and presentation-mode settings
  data/       types, runtime guards, the single loader, data context
  lib/        costs.ts (pure cost engine), stats, dates, formatting
  charts/     ECharts setup, shared chart parts, one file per chart
  components/ page frame (header, footer), page header band and panels, stat cards,
              figure + legend, tables, form controls, on-this-page navigation
  pages/      Overview, Evidence, Costs, Methods and their sections
  styles/     tokens.css (colours, type, spacing) and plain CSS
```

Colours are defined once in `src/styles/tokens.css`; charts read the same custom properties.
Ochre marks the taxed / before-change side and indigo the untaxed / after-change side, everywhere.
