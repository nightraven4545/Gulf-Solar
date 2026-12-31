# Maintainer notes

How the project is built, what keeps it correct, and the problems already solved. Read it with `README.md` (the case) and `docs/model-guide.md` (the workbook, formula by formula).

## Data flow

```
data/*.csv                      tracker, sources, assumptions, capex evidence, yields,
                                milestones, value chain, US rates, deals, risks,
                                ratings, roadmap, routes, supply chain, dated forecasts,
                                government targets, Oman's energy mix and bulk tariff
  |
  |  src/nrep/fetch.py          PVGIS site and grid yields, KAPSARC project list     (make data)
  |  src/nrep/fetch.py images   Sentinel-2 plant views and Commons photos into      (make images)
  |                             web/public/img/, credits into data/images.csv
  v
src/nrep/simulate.py            seeded draws over the input ranges, writes data/uncertainty.csv   (make simulate)
  v
src/nrep/build_model.py         writes model/NREP_Tariff_LCOE_Model.xlsx, formulas only
  |
  |  LibreOffice, headless      recalculates so the file carries cached values      (make model)
  v
model/NREP_Tariff_LCOE_Model.xlsx
  |-- src/nrep/build_map.py     docs/map.png, docs/waterfall.png                      (make deck)
  |-- src/nrep/build_deck.py    deck/*.pptx, onepager/*.pptx, PDFs                    (make deck)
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
| `make images` | Renders the pinned Sentinel-2 scenes and fetches the Commons photos into `web/public/img/`, writes their credits to `data/images.csv` and the raw responses to `data/raw/` | Network access to Planetary Computer and Wikimedia Commons |
| `make simulate` | Reruns the 10,000 seeded draws behind the Uncertainty tab. Needed after any change to inputs, yields, tracker or capex evidence | uv |
| `make model` | Builds the workbook and recalculates it in LibreOffice | LibreOffice |
| `make deck` | Draws the map and the bridge picture, builds deck and one-pager, exports PDFs | LibreOffice |
| `make site` | Exports the web data, runs the calculator tests, builds `web/` | Node 22.18 or later |
| `make check` | Ruff and the Python tests | uv |

Run them in that order after any data change: `make simulate && make model && make deck && make site && make check`. `make images` is needed only when a scene or photo changes.

### Without make on Windows

Run the commands from Git Bash, with these settings:

- `PYTHONUTF8=1`. Without it Python on Windows reads and writes text files in the ANSI code page, which garbles the © in Commons credits and can fail on other characters.
- `UV_PROJECT_ENVIRONMENT` pointing outside OneDrive, for example `$LOCALAPPDATA/gulf-solar/.venv`. OneDrive syncs and locks files in a `.venv` inside the synced folder while uv writes them.
- `soffice.com`, not `soffice.exe`. The `.exe` opens a window and hangs from a shell; the `.com` console launcher runs headless and returns when the file is written.
- A separate LibreOffice profile through `-env:UserInstallation`, so the conversion does not collide with an open LibreOffice window or a locked default profile.

```
export PYTHONUTF8=1 UV_PROJECT_ENVIRONMENT="$LOCALAPPDATA/gulf-solar/.venv"
uv run python -m nrep.simulate
uv run python -m nrep.build_model
mkdir -p build
soffice.com -env:UserInstallation=file:///C:/Temp/lo-nrep --headless --calc --convert-to xlsx \
  --outdir build model/NREP_Tariff_LCOE_Model.xlsx
mv build/NREP_Tariff_LCOE_Model.xlsx model/
uv run ruff check src tests && uv run python -m pytest -q
```

The deck, site and images targets are the Makefile lines run one by one, with the same `soffice.com` call where LibreOffice appears. A fresh profile prints "parser error : Document is empty" on its first run; the conversion still succeeds.

## What keeps it correct

- **Workbook checks.** The Checks tab holds 33 tests (rows 5 to 19 and 24 to 41), combined in `ALL_CHECKS` (Checks!C21, shown at the foot of the Cover's headline list) and counted in `N_CHECKS`. They cover engine and cash-flow parity, both bridges reconciling, the project-finance covenants, the value-chain stack summing to the required tariff, the forecast formula reproducing Najran's tariff, the credit ladder's ends and slope, the drivers bridge and Hormuz case, trade against impact, a carrier for every risk, Oman's peak growth, deal dates, the falling liquids share, the back-test, break-even curtailment, supply-chain shares, a stale-simulation check, Oman's moves adding up, and no error values on the calculation tabs.
- **Python tests (`tests/`, 63).**
  - The committed workbook's formulas equal a fresh build, cell by cell.
  - The calculation tabs contain no hardcoded numbers outside an allowed list.
  - `src/nrep/lcoe.py` independently reproduces the Cover outputs, the Oman case, the impact chain, the cost before financing, the breakeven gas price, every Round 7 forecast cell, every credit-ladder rung, the drivers bridge end, Nama PWP's average cost, the LNG share, Oman's cases, moves and four stress tests, Ibri II's implied price and returns, Round 6 predicted from Round 5, the curtailment curve and gas-parity capex.
  - Rerunning the simulation reproduces `data/uncertainty.csv` exactly.
  - Frozen forecasts keep their values and match the inputs stored with them.
  - The figures quoted in `docs/model-guide.md` and the README's key numbers equal the workbook.
  - Excel can accept every defined name. It rejects the whole file if one reads as a cell or a row, such as `R7_X`; LibreOffice does not mind.
  - The approved headline still follows from the numbers, and the retired one is gone from the page, README, deck and `llms.txt`.
  - `N_CHECKS` is 33, so a check cannot be dropped silently.
  - The shipped deck and one-pager are what the workbook builds now, with the right counts, slide count, sources and no "None" or "nan" text.
  - Every source ID referenced in the data exists in `data/sources.csv`.
  - Deal close dates match `data/milestones.csv`, every roadmap `value_id` and route `capacity_id` is an input, category columns use their allowed words, and roadmap and route text carries no quantities.
- **Web tests (`npm --prefix web test`, 7).** `web/lib/lcoe.ts` is a port of `lcoe.py`. The test checks that each calculator preset, each cell of the Round 7 method on today's inputs and each credit-ladder rung equals the workbook to nine decimal places.

## Common changes

- **Add an award.**
  1. Add a row to `data/tracker.csv`. A row with `in_analysis` = Y needs a tariff and source IDs. Coordinates drive the yield.
  2. Add any new sources to `data/sources.csv`.
  3. Fetch yields with `uv run python -c "from nrep.fetch import fetch_yields; fetch_yields()"`.
  4. Rebuild.

  Prefer `fetch_yields()` over `make data` unless the KAPSARC snapshot is meant to be refreshed, since `make data` writes a new dated file each time.
- **Score a forecast.** Fill in `actual`, `winner` and `status` in `data/forecasts.csv`. Never change `low`, `mid`, `high` or `made`; tests hold them.
- **Fill a pending forecast (Round 8, Sinaw).** Add coordinates and yields, rebuild, copy the site's energy, cost, returns and results into its row, set `made` to that day and `status` to open, and update the test that lists pending rows.
- **Add an input.** Add a row to `data/assumptions.csv`. Its ID becomes a workbook name, with `_LO` and `_HI` names for the range. Rows in the Credit, Drivers, Roadmap and Trade sections are written below the Derived block, so adding one never moves an existing cell.
- **Add a picture.** Add a scene to `SCENES` or a Commons file page to `COMMONS` in `src/nrep/fetch.py`, run `make images`, then `make site`. A scene whose subject is a tracker ID also shows in that plant's map popup.
- **Add a slide.** Add it in `build()` in `src/nrep/build_deck.py`. Then update the slide count in `tests/test_deck.py` and in the README.
- **Name a cell.** Never start a name with R or C and a digit, and never make it look like a cell (AB12). Excel then refuses to open the workbook.
- **Change the web page.** Data comes from `src/nrep/export_site.py`, copy and layout from `web/app/page.tsx`, charts from `web/components/`. Rebuild with `make site`.

## Problems already solved

- **Excel refused the workbook.** Every version from 19 November 2026 to v1.0.0 carried names starting `R7_` or `R8_`, which Excel reads as rows. They now start `RND7_` and `RND8_`, and a test guards it. Open the file in Microsoft Excel before a release; LibreOffice and openpyxl accept what Excel rejects.
- **LibreOffice drops XY line series.** If a series is shorter than a later one in the same chart, LibreOffice does not draw it. The timeline chart pads each series to equal length by repeating its last point.
- **`MINIFS` and `MAXIFS`** must be written as `_xlfn.MINIFS` and `_xlfn.MAXIFS` from openpyxl, or Excel shows `#NAME?`.
- **Observable Plot's types.** The package exports only `dist/plot.js`, which has no types. `web/lib/plot.ts` re-exports the runtime typed with the declarations Plot ships in `src/`, through the `plot-types` path in `web/tsconfig.json`. `web/types/plot.d.ts` covers the bare import.
- **Map lattice.** The web map draws a half-degree lattice in which each point takes its nearest PVGIS sample. This fills coasts and the one empty PVGIS cell without inventing values. All statistics use the 198 real samples.
- **Line endings.** `data/yield.csv` and `data/yield_grid.csv` use CRLF (written by Python's csv module); the other CSVs use LF. Keep each file's style when editing, or diffs fill with noise.
- **Sponsor order.** The sponsor league sorts by GW with the name as a tiebreak. Without it, two sponsors tied at 0.7 GW swapped order between builds.
- **South Al Ula.** The site's exact location is not published. The town sits in terrain PVGIS shades (2,445 kWh/kWp), so the tracker uses open ground about 20 km south (2,584), flagged as approximate.
- **npm and Vitest 4.** Vitest 4's optional peer set crashes npm's resolver, and every Vitest 3 release carries published advisories. The web tests use Node's built-in runner instead, so `web/` has no test dependency.
- **Next.js advisories.** Next.js refuses to build on a release with a published advisory (16.4.4 was blocked; 16.4.6 builds). Run `npm audit` in `web/` when bumping versions.
- **MapLibre 6 worker under a static export.** MapLibre 6 is ESM-only and looks for its worker beside its own file, which the bundler moves. `web/components/GulfMap.tsx` calls `setWorkerUrl` with `new URL("maplibre-gl/dist/maplibre-gl-worker.mjs", import.meta.url)`, so the bundler emits the worker and returns its URL. MapLibre 6 also draws only with WebGL2; without it, or without the OpenFreeMap style, the map falls back to the World Bank PVOUT image and the project table.
- **Sentinel-2 crops.** `fetch.py` renders each crop through Planetary Computer's `item/bbox` endpoint from the red, green and blue bands (B04, B03, B02) with its own stretch. The ready-made `visual` asset clips bright sand to flat yellow. Scenes are pinned by STAC item ID, so a rerun gives the same pictures, and the fetch stops if a crop's corners fall outside the scene footprint.
- **Commons credits.** The credit line is the file's `Attribution` field where the uploader gave one, otherwise `Artist`, followed by the licence and "via Wikimedia Commons". A file whose licence is not CC BY, CC BY-SA, CC0 or public domain is skipped and any old copy deleted. Photos are resized only, never cropped or edited.
- **Sponsor league moves.** Appending a tracker row shifts the sponsor league at the foot of `Tracker` down one row. Its names (`SPONSOR_TABLE`, `KSA_PV_AWARDED_GW`, `AVG_TARIFF_KSA`) move with it, so read it by name, never by cell address.
- **Checks!A20 stays blank.** The deck counts checks from row 5 down to the first blank cell in column A. Text in A20 would run the count into the summary rows, so new checks start at row 24 under their own heading.

## Deployment

- Vercel builds `web/` only (project `gulf-solar-web`): root directory `web`, framework Next.js, static export (`output: "export"`), production branch `main`. Every push to `main` redeploys.
- Generated data and downloads under `web/public/` are committed, so the build needs no Python or LibreOffice.
- Web versions are pinned exactly in `web/package.json` (with `web/package-lock.json`); Python versions are locked in `uv.lock`.
