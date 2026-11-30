# Maintainer notes

How the project is built, what keeps it correct, and the problems already solved. Read it with `README.md` (the case) and `docs/model-guide.md` (the workbook, formula by formula).

## Data flow

```
data/*.csv                      tracker, sources, assumptions, capex evidence, yields,
                                milestones, value chain, US rates
  |
  |  src/nrep/fetch.py          PVGIS site and grid yields, KAPSARC project list     (make data)
  v
src/nrep/build_model.py         writes model/NREP_Tariff_LCOE_Model.xlsx, formulas only
  |
  |  LibreOffice, headless      recalculates so the file carries cached values      (make model)
  v
model/NREP_Tariff_LCOE_Model.xlsx
  |-- src/nrep/build_map.py     docs/map.png                                          (make deck)
  |-- src/nrep/build_deck.py    deck/*.pptx, onepager/*.pptx, PDFs, docs/waterfall.png (make deck)
  '-- src/nrep/export_site.py   web/public/data/case.json, map.json, downloads/       (make site)
        |
        v
web/                            Next.js static export of the case page and calculator
```

One rule holds everywhere: every number on a slide or on the web page is read from the recalculated workbook, through the `Model` class in `src/nrep/build_deck.py` or through `export_site.py`. Nothing is typed in twice.

## Make targets

| Target | What it does | Needs |
|---|---|---|
| `make data` | Fetches PVGIS yields for every tracker coordinate and the 1° grid, and a dated KAPSARC snapshot | Network access to PVGIS and KAPSARC |
| `make model` | Builds the workbook and recalculates it in LibreOffice | LibreOffice |
| `make deck` | Draws the map, builds deck and one-pager, exports PDFs, crops the bridge exhibit to `docs/waterfall.png` | LibreOffice, poppler (`pdftoppm`) |
| `make site` | Exports the web data, runs the calculator tests, builds `web/` | Node 22.18 or later |
| `make check` | Ruff and the Python tests | uv |

Run them in that order after any data change: `make model && make deck && make site && make check`.

## What keeps it correct

- **Workbook checks.** The Checks tab holds 25 tests (rows 5 to 19 and 24 to 33; row 20 stays blank for the deck's counter), combined in `ALL_CHECKS` (Checks!C21, shown on Cover C22) and counted in `N_CHECKS`. They cover engine and cash-flow parity, both bridges reconciling, the project-finance covenants, the value-chain stack summing to the required tariff, the forecast formula reproducing Najran's tariff, and no error values on the calculation tabs.
- **Python tests (`tests/`, 33).**
  - The committed workbook's formulas equal a fresh build, cell by cell.
  - The calculation tabs contain no hardcoded numbers outside an allowed list.
  - `src/nrep/lcoe.py` independently reproduces the Cover outputs, the Oman case, the impact chain, the cost before financing, the breakeven gas price and every Round 7 forecast cell.
  - The deck has the expected slide count and no "None" or "nan" text.
  - Every source ID referenced in the data exists in `data/sources.csv`.
- **Web tests (`npm --prefix web test`, 5).** `web/lib/lcoe.ts` is a port of `lcoe.py`. The test checks that each calculator preset and each Round 7 forecast cell equals the workbook to nine decimal places.

## Common changes

- **Add an award.**
  1. Add a row to `data/tracker.csv`. A row with `in_analysis` = Y needs a tariff and source IDs. Coordinates drive the yield.
  2. Add any new sources to `data/sources.csv`.
  3. Fetch yields with `uv run python -c "from nrep.fetch import fetch_yields; fetch_yields()"`.
  4. Rebuild.

  Prefer `fetch_yields()` over `make data` unless the KAPSARC snapshot is meant to be refreshed, since `make data` writes a new dated file each time.
- **Add an input.** Add a row to `data/assumptions.csv`. Its ID becomes a workbook name, with `_LO` and `_HI` names for the range. Rows in the Credit, Drivers, Roadmap and Trade sections are written below the Derived block, so adding one never moves an existing cell.
- **Known moves.** Appending a tracker row shifts the sponsor league at the foot of `Tracker` down one row; its names move with it and keep their values.
- **Add a slide.** Add it in `build()` in `src/nrep/build_deck.py`. Then update the slide count in `tests/test_deck.py`, and check the page number in the Makefile's `pdftoppm` line that crops the bridge exhibit (currently page 15).
- **Change the web page.** Data comes from `src/nrep/export_site.py`, copy and layout from `web/app/page.tsx`, charts from `web/components/`. Rebuild with `make site`.

## Problems already solved

- **LibreOffice drops XY line series.** If a series is shorter than a later one in the same chart, LibreOffice does not draw it. The timeline chart pads each series to equal length by repeating its last point.
- **`MINIFS` and `MAXIFS`** must be written as `_xlfn.MINIFS` and `_xlfn.MAXIFS` from openpyxl, or Excel shows `#NAME?`.
- **Observable Plot's types.** The package exports only `dist/plot.js`, which has no types. `web/lib/plot.ts` re-exports the runtime typed with the declarations Plot ships in `src/`, through the `plot-types` path in `web/tsconfig.json`. `web/types/plot.d.ts` covers the bare import.
- **Map cells need clockwise rings.** d3-geo reads an anticlockwise ring as the whole globe minus the square, which paints the entire clip area one colour.
- **Map lattice.** The web map draws a half-degree lattice in which each point takes its nearest PVGIS sample. This fills coasts and the one empty PVGIS cell without inventing values. All statistics use the 198 real samples.
- **Line endings.** `data/yield.csv` and `data/yield_grid.csv` use CRLF (written by Python's csv module); the other CSVs use LF. Keep each file's style when editing, or diffs fill with noise.
- **Sponsor order.** The sponsor league sorts by GW with the name as a tiebreak. Without it, two sponsors tied at 0.7 GW swapped order between builds.
- **South Al Ula.** The site's exact location is not published. The town sits in terrain PVGIS shades (2,445 kWh/kWp), so the tracker uses open ground about 20 km south (2,584), flagged as approximate.
- **npm and Vitest 4.** Vitest 4's optional peer set crashes npm's resolver, and every Vitest 3 release carries published advisories. The web tests use Node's built-in runner instead, so `web/` has no test dependency.
- **Next.js advisories.** Next.js refuses to build on a release with a published advisory (16.4.4 was blocked; 16.4.6 builds). Run `npm audit` in `web/` when bumping versions.

## Deployment

- Vercel builds `web/` only: root directory `web`, framework Next.js, static export (`output: "export"`), production branch `main`. Every push to `main` redeploys.
- Generated data and downloads under `web/public/` are committed, so the build needs no Python or LibreOffice.
- Web versions are pinned exactly in `web/package.json` (with `web/package-lock.json`); Python versions are locked in `uv.lock`.
