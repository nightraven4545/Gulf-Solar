# Saudi solar tariffs: what drives a 1.1 ¢/kWh bid, and can Oman match it?

Live case page and calculator: https://gulf-solar-web.vercel.app

An outside-in case on public data. A Gulf utility (Oman's single buyer, Nama PWP) wants to know whether Saudi Arabia's record solar tariffs are replicable in its market: what drives a bid of about 1.1 US cents per kWh, and how sensitive is it to capital cost, capacity factor and financing?

## The answer

- **The record is real, but a tariff is not a cost.** Masdar won Najran (1.4 GW, October 2025) at 1.09682 ¢/kWh. Restated as a constant real price that is 0.86 ¢. IRENA's own 2025 average cost for Saudi solar is 4.0 ¢ and its global average is 4.4 ¢.
- **Saudi Arabia gets a bargain.** The 17.8 GW of solar now running frees about 208 kb/d of crude, 47% of 2025 direct burn. At a USD 86 Brent that oil is worth USD 6.3bn a year, against USD 0.74bn of tariffs: 8.5 dollars of oil for every dollar paid. At November's USD 100 Brent it is worth USD 7.4bn, and USD 9.3bn at April's USD 126 peak. It equals 7% of the 2.8 mb/d that bypass routes have carried in place of Hormuz flows since the war began.
- **About 60% of the gap is sunshine and cost, about a third is the return sponsors accept.** At the 2025 disclosed cost of USD 510/kWac, Najran returns 1.1% a year before leverage, below a 5.25% cost of debt. Bridging IRENA's USD 44/MWh to Najran's USD 8.6 (real), energy yield explains USD 12, accepted return 12, capex 9 and O&M 3.
- **The bid barely covers the cost of building and running the plant.** Najran costs about 1.00 ¢ before any return. The 1.10 ¢ bid leaves 0.09 ¢ for lenders, equity and tax, against 0.65 ¢ at a commercial hurdle. Even a 35-year life at a 3% WACC supports only USD 476/kWac, so the true build cost must be lower than disclosed or the sponsor earns elsewhere.
- **A bid made now costs more than Najran's.** Re-pricing Najran at its own 1.1% return for what has moved since October 2025 gives 1.18 ¢ for the next round: November module prices add 0.014 ¢, an assumed USD 10/kWac war-risk premium 0.015, the 2026 rise in long rates 0.025 and the Round 7 sites' weaker sun 0.026. With normal shipping through Hormuz it is 1.16 ¢; with the strait closed for the whole build, 1.21 ¢.
- **Oman can copy the design, not the returns, and still beat gas.** Oman has bought 2.5 GW of solar so far, in 500 MW lots on 15 to 20-year PPAs, from ACWA Power, EDF and KOWEPO, Sembcorp, Masdar and, in July 2026, EDF again. At commercial returns a 500 MW plant at Ibri needs about 2.35 ¢. Credit support, GW-scale tenders and 25-year PPAs bring that to about 1.83 ¢, worth about USD 122m a year on the solar in Nama PWP's 2031 plan. Both sit below the 2.9 ¢ fuel cost of gas-fired power at Oman's regulated gas price, and well below the 5.5 ¢ value of that gas exported as LNG. Oman's gas price is not published, but solar wins as long as gas costs more than USD 3.4/MMBtu (USD 2.6 with the design moves).
- **Oman pays for its credit rating, and pays four times Najran for power today.** On a GW-scale tender with a 25-year PPA, each Moody's notch between Saudi Arabia's Aa3 and Oman's Baa3 adds about 0.036 ¢. Saudi-grade credit support saves 0.215 ¢, about USD 50m a year on Oman's 2031 solar; a downgrade to Ba1 would add 0.042 ¢. Nama PWP paid 4.34 ¢/kWh on average for power in 2025, four times Najran's tariff and 2.4 times the 1.83 ¢ that tender needs. Oman's 2031 solar frees gas equal to 26% of its 2025 LNG exports, which load at Qalhat outside the strait. That gas is worth USD 1.55bn a year at an oil-linked price with Brent at USD 100, and USD 4.6bn at October's JKM spot price.

## Prediction: Saudi Round 7 (made 19 November 2026)

Round 7 bids for four PV sites closed on 13 September 2026, and SPPC has not announced the winners. If the winners accept the same returns Round 6 winners did, at the 2025 disclosed cost, the model expects these tariffs (US cents per kWh):

| Site | Region | MWac | Energy kWh/kWac | At Najran's return (1.1%) | At the Round 6 average (2.2%) | At the highest Round 6 return (4.2%) |
|---|---|---|---|---|---|---|
| Tabarjal II | Al Jouf | 1,400 | 3,181 | 1.12 | 1.23 | 1.46 |
| Mawqaq | Hail | 600 | 3,149 | 1.13 | 1.24 | 1.48 |
| Tathleeth | Aseer | 600 | 3,212 | 1.11 | 1.22 | 1.45 |
| South Al Ula | Madinah | 500 | 3,124 | 1.14 | 1.25 | 1.49 |

Weighted by capacity, the central case is 1.23 ¢. Awards above the range would mean costs rose or bidders wanted more; awards below it would mean sponsors accepted less than they did at Najran. The `Forecast` tab holds the calculation, and a model check confirms that the same formula reproduces Najran's own tariff.

![Tracked solar yield across Saudi Arabia and Oman, with awarded projects and Round 7 sites](docs/map.png)

![Bridge from IRENA's global average to Najran](docs/waterfall.png)

## What is here

| Path | What it is |
|---|---|
| `web/` | The case page and live tariff calculator (Next.js static export on Vercel): a full-width report with a sticky chapter bar, three headline numbers per chapter, waterfalls, price ladders, an arrow chart, a waffle and a risk heat grid, country flags, a MapLibre map of yield, projects and shipping and power routes, a deal explorer, Sentinel-2 views of the plants, and chapters on credit and risk, cost drivers and Hormuz scenarios, the regulation and tender roadmap, and trade and export value. `src/nrep/export_site.py` writes its data from the recalculated workbook, and a test checks that the calculator reproduces the workbook to nine decimal places |
| `model/NREP_Tariff_LCOE_Model.xlsx` | The model. 22 tabs, live formulas, no macros. Start on the Cover tab |
| `deck/NREP_Tariff_Replicability.pptx` and `.pdf` | 28 slides: 22 in three sections (what Saudi Arabia built, what the bids imply, what Oman can copy) plus a 6-slide appendix. Every number is read from the model |
| `onepager/NREP_onepager.pdf` | One-page summary |
| `docs/model-guide.md` | Tab-by-tab and formula-by-formula walkthrough, with a worked Najran example |
| `docs/maintainer-notes.md` | How the build fits together, what the checks and tests guard, how to make common changes, and problems already solved |
| `docs/map.png` | Resource map: PVGIS tracked yield on a 1° grid with awarded projects and Round 7 sites |
| `data/tracker.csv` | 44 rows: Saudi PV awards of 200 MW and above since 2018 from both buying tracks, with lead sponsor; the four Round 7 sites; Oman's five solar IPPs, Al Kamil I the latest; UAE and Qatar comparators |
| `data/capex_evidence.csv` | Disclosed project costs from ACWA Power and Masdar filings |
| `data/assumptions.csv` | 111 inputs, each tagged Reported, Derived or Assumed, with a low and high value and a source |
| `data/sources.csv` | 107 sources with URLs and access dates |
| `data/deals.csv` | Financial close, COD, EPC contractor, lenders and debt where disclosed, from public financial closes |
| `data/risks.csv`, `data/ratings.csv` | Who carries each PPA risk in Saudi Arabia and Oman, with the mechanism and source; the sovereign and buyer ratings behind them |
| `data/roadmap.csv` | Dated tender, regulation, credit, grid, storage and trade events; each quantity is an input ID, never typed into the event text |
| `data/routes.csv` | Crude, LNG and power routes for the map as lon/lat waypoints, with capacity linked to an input |
| `data/images.csv` | Every picture on the case page (Sentinel-2 plant views in `web/public/img/` and Wikimedia Commons photos) with its credit, licence and source URL |
| `data/milestones.csv`, `data/value_chain.csv`, `data/rates.csv` | Project milestones, named value-chain participants, US 10-year rates |
| `data/yield.csv`, `data/yield_grid.csv`, `data/raw/` | PVGIS site and grid yields and the raw API responses they came from |
| `src/nrep/` | Python that fetches public data, builds the workbook, map and deck, and checks them |
| `tests/` | 33 tests, including a check that every workbook output matches an independent calculation |

## Method

1. **Tariffs.** Each award is taken from the buyer's announcement as reported by the trade press or the winning developer, in US cents and, where published, halalas. Tariffs that sources disagree on, or that were never published, stay in the tracker but out of the analysis.
2. **Sunshine.** PVGIS 5.3 gives the yield of a single-axis tracker at each site and on a 1° grid for the map. One factor converts that to delivered AC energy per kWac. It is calibrated on Sakaka, a 300 MWac tracker plant whose 2022 output (932 GWh) GASTAT publishes.
3. **Cost.** Four views of capex: disclosed total investment per project (ACWA Power's FY2025 investor report, Masdar), IRENA's 2025 Saudi figure, a bottom-up build at October 2026 module prices, and the capex each tariff implies.
4. **Engine.** A closed-form after-tax levelised cost for every award gives the capex at which the tariff earns a 5.8% hurdle WACC, the project return at the disclosed cost, and the real-equivalent tariff. A single-asset project finance model adds sculpted debt and equity returns.
5. **Attribution.** A Shapley decomposition splits the gap between IRENA's global average and Najran across energy, capex, O&M and return. It averages each driver's effect over every order of change, so no ordering choice is hidden.
6. **Value chain.** Najran's required tariff is split into hardware, EPC and fees, O&M, return on capital and tax, each with named participants. A grid of plant life against WACC shows what has to be true for the bid to reach the disclosed cost.
7. **Impact.** Solar output, the heat rate of the oil plant it displaces and the energy in a barrel give crude freed, its value at World Bank Brent prices and the CO2 avoided, set against the tariffs paid.
8. **Oman.** The same engine runs on Ibri's yield, Oman's disclosed Ibri III cost and financing adjusted for Oman's sovereign risk (Damodaran, January 2026). A second Shapley split separates what Oman inherits from what its tender design controls, and Nama PWP's 2031 solar plan turns each cent saved into dollars a year. Dividing each Oman tariff by the gas plant's heat rate gives the gas price at which solar stops winning.
9. **Forecast.** The engine's closed form, run at each Round 7 site's yield and the returns Round 6 winners accepted, gives a dated range for the next awards.
10. **Credit and risk.** A matrix records who carries each of eight PPA risks in each market and how. A rating ladder re-prices Oman's GW-scale, 25-year case at every Moody's notch from Aa3 to Ba1, moving debt and equity costs with Damodaran's default spread for each rating.
11. **Cost drivers.** Najran's bid is re-priced at its own return one driver at a time: November module prices, a war-risk premium on capex, the 2026 rise in long rates and the Round 7 sites' sun. Three Hormuz cases change only the war-risk premium.
12. **Roadmap.** Tender, regulation, credit, grid, storage and trade events are dated and linked to inputs. A grid block tests Nama PWP's peak growth and what its 2031 solar plan means for capacity, curtailment and the GCCIA link.
13. **Trade.** Deal terms come from public financial closes. The crude and gas solar frees are valued at three oil prices and the JKM spot price, Nama PWP's 2025 annual report gives its average power cost, and the GCCIA link gets a ceiling value.

## Limits

- Yield rests on one calibration plant from 2020. Newer bifacial plants at higher DC/AC ratios probably produce more, which would raise the capex each tariff supports by about USD 40/kWac for every 10% of extra energy.
- Disclosed "total investment cost" may include development fees and EPC margins paid to sponsor affiliates. If so, the true build cost is lower and part of the sponsors' return sits outside the project company.
- No value is given to output after the 25-year PPA, except in the what-has-to-be-true grid, which assumes the PPA is extended at the same tariff.
- Debt margin, O&M cost and equity hurdle are assumptions with ranges; no public source gives them for Saudi solar.
- Oil displacement rests on one heat rate and an assumed 80% share of solar output displacing liquids. A saved barrel is valued at export prices; with Hormuz shut in 2026, that depends on room on the Red Sea route.
- Nama PWP does not publish its solar tariffs, so the Oman figures are estimates, not a back-test.
- PPA clause text is not public in either market, so the risk matrix follows typical Gulf IPP practice and rating reports, and each row that relies on them says so.
- The war-risk premium (`WAR_RISK`), the energy in a tonne of LNG (`MMBTU_PER_T_LNG`) and the GCCIA link's load factor (`LINK_LF`) are assumptions with ranges. The link's export value is a ceiling: no market or price for Oman's exported power exists yet.
- Al Sadawi's coordinates in `data/tracker.csv` are a provincial proxy (Al Hofuf), not the plant, so its yield and map point are off. They will be fixed with the next deck rebuild.
- Round 7 (3.1 GW) bids closed on 13 September 2026 and were unannounced as of 19 November 2026; the forecast above will be checked against the awards. South Al Ula's exact site is not published, so its yield uses open ground south of the town.

## Rebuild

Needs Python 3.12+ with `uv`, and LibreOffice for recalculation and PDF export.

```
make data     # pull PVGIS site and grid yields (and KAPSARC's project list) into data/
make images   # fetch Sentinel-2 plant views and Commons photos for the page; credits go to data/images.csv
make model    # build the workbook and recalculate it
make deck     # draw the map, then build the deck and one-pager from the recalculated workbook
make check    # lint and tests
make site     # export the web data, test the calculator and build the case page
```

On Windows without `make`, run the steps from Git Bash. Set `PYTHONUTF8=1` first, or Python reads and writes the CSVs in the Windows code page and garbles characters such as the © in image credits. Call LibreOffice as `soffice.com`, its console launcher, and move the recalculated file back:

```
export PYTHONUTF8=1
uv run python -m nrep.build_model
mkdir -p build
soffice.com --headless --calc --convert-to xlsx --outdir build model/NREP_Tariff_LCOE_Model.xlsx
mv build/NREP_Tariff_LCOE_Model.xlsx model/
uv run ruff check src tests && uv run pytest -q
```

The other targets run the commands listed in the `Makefile`, with `soffice.com` in place of `soffice`. `docs/maintainer-notes.md` explains the Windows details.

## Design notes for the web page

The page borrows working patterns from public energy-data sites, not their code or branding:

- Our World in Data's Grapher: each exhibit states its finding in the title and carries a source line, a table view and a CSV download.
- Ember's Electricity Data Explorer: a plain white layout with the headline number above the chart.
- The World Bank's Global Solar Atlas: the yellow-to-orange PVOUT scale for the yield map.
- Global Energy Monitor's Global Solar Power Tracker: filled markers for awarded plants, rings for sites still bidding.
- NREL's LCOE calculators: inputs grouped as cost, performance and finance, with the formula shown.
- Lazard's LCOE+ report: low-to-high range bars for the Round 7 forecast and the Oman cases.

The sticky chapter bar, the bento of headline figures and the map's filter chips follow patterns seen in 21st.dev's component gallery. They were rebuilt by hand in plain CSS; the page uses no component library and copies no component code.

Code is MIT licensed. Data files are compiled from the public sources listed in `data/sources.csv`; cite those sources when reusing figures. Country borders on the map are from Natural Earth (public domain). The base map is OpenFreeMap's Positron style with OpenStreetMap data, drawn with MapLibre GL JS (BSD-3-Clause); the map carries their attribution. Satellite views contain modified Copernicus Sentinel data 2026, rendered through Microsoft's Planetary Computer. Each Commons photo carries the credit and licence its uploader gave, listed in `data/images.csv`. Country flags are HatScripts' circle-flags and icons are Phosphor, both MIT licensed.
