# Saudi Arabia's record solar tariffs, and what Oman can copy

**An LCOE and project-finance model of Saudi Arabia's 1.1 ¢/kWh solar bids, built from public data, with an interactive case page for Oman's single buyer, Nama PWP.**

[![Live case page](https://img.shields.io/badge/live-gulf--solar--web.vercel.app-c2780b)](https://gulf-solar-web.vercel.app)
[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-3a5fa8)](LICENSE)
[![Model: 22 tabs, 25 checks](https://img.shields.io/badge/model-22%20tabs%20%C2%B7%2025%20checks-1a9a8a)](model/NREP_Tariff_LCOE_Model.xlsx)
[![Python 3.12](https://img.shields.io/badge/python-3.12-1f2a36)](pyproject.toml)
[![Next.js static export](https://img.shields.io/badge/web-Next.js%20static%20export-1f2a36)](web/)

<p align="center">
  <a href="https://gulf-solar-web.vercel.app">
    <img src="docs/img/hero.jpg" width="100%" alt="Case page hero: Najran solar PV, 1.4 GW, awarded October 2025 at 1.09682 US cents per kWh, over a Sentinel-2 satellite view of the Shuaibah solar plant, asking whether Oman can buy solar power as cheaply as Saudi Arabia">
  </a>
</p>

**[Open the live case page](https://gulf-solar-web.vercel.app)** · [Download the model (Excel)](model/NREP_Tariff_LCOE_Model.xlsx) · [Deck (PDF)](deck/NREP_Tariff_Replicability.pdf) · [One-pager](onepager/NREP_onepager.pdf) · [Model guide](docs/model-guide.md)

## TL;DR

- **The bid is real, but a tariff is not a cost.** Masdar won Najran (1.4 GW, October 2025) at 1.09682 ¢/kWh, flat for 25 years. That is 0.86 ¢ in constant real terms, against IRENA's 2025 average cost of 4.0 ¢ for Saudi solar and 4.4 ¢ worldwide.
- **The bid barely covers the cost of building and running the plant.** Najran costs about 1.00 ¢ before any return, so the bid leaves 0.09 ¢ for lenders, equity and tax, against 0.65 ¢ at a commercial hurdle. About 58% of the gap to IRENA's average is sunshine and capex, 9% is O&M and about a third is the low return sponsors accept.
- **Oman can copy the design, not the returns, and still beat gas.** At commercial returns a 500 MW plant at Ibri needs about 2.35 ¢. Credit support, GW-scale tenders and 25-year PPAs bring that to about 1.83 ¢, below the 2.9 ¢ fuel cost of gas power at Oman's regulated price and the 5.5 ¢ value of that gas as LNG.

## Key numbers

| Question | Answer | Where in the model |
|---|---|---|
| Lowest Saudi award since 2021 | 1.09682 ¢/kWh (Najran, October 2025); Shuaibah 1 was signed at 1.04 ¢ in April 2021 | `T_NAJRAN`, Tracker tab |
| Range of Saudi awards in 2025 | 1.10 to 1.51 ¢ across 9 awards | Engine tab |
| Najran's return at the disclosed cost | 1.1% a year, unlevered, against 5.25% cost of debt | `IRR_NAJRAN`, `KD_KSA` |
| Cost before any return | 1.00 ¢/kWh | Value_chain tab |
| What a bid priced today needs | 1.18 ¢ (1.16 with normal shipping, 1.21 with Hormuz closed) | `DRV_R8_NOW`, Drivers tab |
| Round 7 forecast, capacity-weighted | 1.23 ¢ | `RND7_MID_AVG`, Forecast tab |
| Oman today and with Saudi-style design | 2.35 ¢ and 1.83 ¢ | `OMN_CASE1`, `OMN_CASE3` |
| Cost of each Moody's notch for Oman | 0.036 ¢; Saudi-grade support saves 0.215 ¢, about USD 50m a year | Credit tab |
| What Nama PWP paid for power in 2025 | 4.34 ¢/kWh, four times Najran's tariff | `NAMA_AVG_C`, Trade tab |
| Oil freed by Saudi solar | 208 kb/d, worth USD 6.3bn a year at USD 86 Brent, against USD 0.74bn of tariffs | Impact tab |

## A tour of the case page

The [live page](https://gulf-solar-web.vercel.app) runs as nine chapters. Each exhibit states its finding in the title and has a source line, a table view and a CSV download. Every number on it is read from the recalculated workbook.

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/img/cost-stack.png" alt="Vertical waterfall of Najran's required tariff: modules, trackers, inverters, balance of system, EPC and O&amp;M build to 1.00 cents before return; a commercial hurdle adds 0.65 cents, against the 1.10 cent bid">
      <p><b>The bid barely covers the plant.</b> Hardware, EPC and O&amp;M come to 1.00 ¢; the 1.10 ¢ bid leaves 0.09 ¢ for lenders, equity and tax.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/img/price-ladder.png" alt="Price ladder in US cents per kWh with flags: Najran tariff 1.10, Oman solar with Saudi-style design 1.83, Oman solar today 2.35, gas fuel cost 2.90 and Nama PWP's average purchase cost 4.34">
      <p><b>Oman pays four times Najran.</b> Nama PWP's average purchase cost of 4.34 ¢ sits far above what Oman's solar could cost.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/img/oil-value.png" alt="Arrow chart from tariffs paid to the value of crude freed by Saudi solar at Brent USD 86, 100 and 126, for the 17.8 GW operating fleet and the 34.5 GW contracted fleet">
      <p><b>Saudi Arabia gets a bargain.</b> Every dollar of tariff frees about 8.5 dollars of crude for export.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/img/hormuz-waffle.png" alt="Waffle chart of 100 squares: crude freed by Saudi solar is 7.4% of the oil that bypass routes carry in place of Strait of Hormuz flows">
      <p><b>Solar against Hormuz.</b> The crude Saudi solar frees equals 7% of what bypass routes carry in place of Hormuz flows.</p>
    </td>
  </tr>
</table>

<img src="docs/img/risk-grid.png" width="100%" alt="Risk heat grid with Harvey balls: who carries volume, price, buyer payment, curtailment, FX, change in law, construction and termination risk in Saudi and Omani solar PPAs, by buyer, sponsor, lenders and government">

**The contracts allocate risk the same way.** Oman's PPAs put each of the eight main risks with the same party as Saudi Arabia's; what differs is the credit of the buyer and the state behind it.

<img src="docs/img/map.jpg" width="100%" alt="Interactive MapLibre map of tracked solar yield across Saudi Arabia and Oman, with utility solar projects sized by capacity, crude and LNG export routes, the Strait of Hormuz and the planned GCC power link">

**Sunshine is strongest inland and in the north-west.** The map layers PVGIS tracked yield, the utility solar projects whose sites are known, export routes and the Hormuz chokepoint.

<img src="docs/img/from-space.jpg" width="100%" alt="Strip of Sentinel-2 satellite images of six Gulf solar plants: Sakaka, Shuaibah, Sudair, Al Sadawi, Ibri II and Manah I">

<p align="center"><img src="docs/img/phone.jpg" width="260" alt="The case page on a phone: the hero and headline figures in a single column"><br><sub>The page works at phone width too.</sub></p>

## FAQ

### Why are Saudi solar tariffs so low?
Three things, in about this order. The sites get strong sun: a single-axis tracker in Saudi Arabia delivers far more energy per kW than IRENA's global average plant. Disclosed build costs are low, about USD 510/kWac in 2025. And sponsors accept thin returns: Najran earns about 1.1% a year before leverage. Bridging IRENA's USD 44/MWh to Najran's USD 8.6 (real), energy yield explains USD 12, accepted return 12, capex 9 and O&M 3.

### Is 1.1 ¢/kWh a real cost?
No. It is a price, flat in nominal terms for 25 years. Restated as a constant real price it is 0.86 ¢. Najran costs about 1.00 ¢ to build and run before any return; at a commercial 5.8% hurdle it would need 1.65 ¢. Even a 35-year life at a 3% WACC supports only USD 476/kWac, so the true build cost must be lower than disclosed or the sponsor earns elsewhere in the value chain.

### What would a Saudi solar bid cost today?
About 1.18 ¢ for the next round, at Najran's own return. Since October 2025, November module prices add 0.014 ¢, an assumed USD 10/kWac war-risk premium 0.015 ¢, the 2026 rise in long rates 0.025 ¢ and the Round 7 sites' weaker sun 0.026 ¢.

### How does the Strait of Hormuz affect solar bids?
Only a little. The model adds a war-risk premium to delivered capex: with normal shipping the bid is 1.16 ¢, and with the strait closed for the whole build it is 1.21 ¢. The bigger link runs the other way: the crude Saudi solar frees equals 7% of the 2.8 mb/d that bypass routes have carried in place of Hormuz flows.

### Can Oman match Saudi solar prices?
It can copy the design but not the returns. Oman has bought 2.5 GW of solar so far, in 500 MW lots on 15 to 20-year PPAs, from ACWA Power, EDF and KOWEPO, Sembcorp, Masdar and, in July 2026, EDF again. At commercial returns a 500 MW plant at Ibri needs about 2.35 ¢; credit support, GW-scale tenders and 25-year PPAs bring that to about 1.83 ¢, worth about USD 122m a year on the solar in Nama PWP's 2031 plan. Oman's gas price is not published, but solar wins as long as gas costs more than USD 3.4/MMBtu (USD 2.6 with the design moves).

### What does Oman's credit rating cost?
On a GW-scale tender with a 25-year PPA, each Moody's notch between Saudi Arabia's Aa3 and Oman's Baa3 adds about 0.036 ¢. Saudi-grade credit support saves 0.215 ¢, about USD 50m a year on Oman's 2031 solar; a downgrade to Ba1 would add 0.042 ¢.

### What does solar free up for export?
The 17.8 GW of Saudi solar now running frees about 208 kb/d of crude, 47% of 2025 direct burn. At a USD 86 Brent that oil is worth USD 6.3bn a year, against USD 0.74bn of tariffs; at November's USD 100 Brent it is worth USD 7.4bn, and USD 9.3bn at April's USD 126 peak. Oman's 2031 solar frees gas equal to 26% of its 2025 LNG exports, worth USD 1.55bn a year at an oil-linked price with Brent at USD 100 and USD 4.6bn at October's JKM spot price.

### What does the model forecast for Saudi Round 7?
1.23 ¢, weighted by capacity, if the winners accept the same returns Round 6 winners did. The table below gives each site's range. Awards above it would mean costs rose or bidders wanted more; awards below it would mean sponsors accepted less than they did at Najran.

### How do I rebuild the model?
See [Rebuild](#rebuild). It needs Python 3.12 with `uv` and LibreOffice for recalculation.

## Prediction: Saudi Round 7 (made 19 November 2026)

Round 7 bids for four PV sites closed on 13 September 2026, and SPPC has not announced the winners. If the winners accept the same returns Round 6 winners did, at the 2025 disclosed cost, the model expects these tariffs (US cents per kWh):

| Site | Region | MWac | Energy kWh/kWac | At Najran's return (1.1%) | At the Round 6 average (2.2%) | At the highest Round 6 return (4.2%) |
|---|---|---|---|---|---|---|
| Tabarjal II | Al Jouf | 1,400 | 3,181 | 1.12 | 1.23 | 1.46 |
| Mawqaq | Hail | 600 | 3,149 | 1.13 | 1.24 | 1.48 |
| Tathleeth | Aseer | 600 | 3,212 | 1.11 | 1.22 | 1.45 |
| South Al Ula | Madinah | 500 | 3,124 | 1.14 | 1.25 | 1.49 |

Weighted by capacity, the central case is 1.23 ¢. The `Forecast` tab holds the calculation, and a model check confirms that the same formula reproduces Najran's own tariff.

## What is here

| Path | What it is |
|---|---|
| `web/` | The case page and live tariff calculator (Next.js static export on Vercel): a full-width report with a sticky chapter bar, three headline numbers per chapter, waterfalls, price ladders, an arrow chart, a waffle and a risk heat grid, country flags, a MapLibre map of yield, projects and shipping and power routes, a deal explorer, Sentinel-2 views of the plants, and chapters on credit and risk, cost drivers and Hormuz scenarios, the regulation and tender roadmap, and trade and export value. `src/nrep/export_site.py` writes its data from the recalculated workbook, and a test checks that the calculator reproduces the workbook to nine decimal places |
| `model/NREP_Tariff_LCOE_Model.xlsx` | The model. 22 tabs, live formulas, no macros. Start on the Cover tab |
| `deck/NREP_Tariff_Replicability.pptx` and `.pdf` | 28 slides: 22 in three sections (what Saudi Arabia built, what the bids imply, what Oman can copy) plus a 6-slide appendix. Every number is read from the model |
| `onepager/NREP_onepager.pdf` | One-page summary |
| `docs/model-guide.md` | Tab-by-tab and formula-by-formula walkthrough, with a worked Najran example |
| `docs/maintainer-notes.md` | How the build fits together, what the checks and tests guard, how to make common changes, and problems already solved |
| `docs/map.png`, `docs/waterfall.png` | Resource map (PVGIS tracked yield on a 1° grid with awarded projects and Round 7 sites) and the IRENA-to-Najran bridge, as drawn for the deck |
| `docs/img/` | Screenshots of the live case page used in this README, and the social preview card |
| `data/tracker.csv` | 44 rows: Saudi PV awards of 200 MW and above since 2018 from both buying tracks, with lead sponsor; the four Round 7 sites; Oman's five solar IPPs, Al Kamil I the latest; UAE and Qatar comparators |
| `data/capex_evidence.csv` | Disclosed project costs from ACWA Power and Masdar filings |
| `data/assumptions.csv` | 111 inputs, each tagged Reported, Derived or Assumed, with a low and high value and a source |
| `data/sources.csv` | 107 sources with URLs and access dates |
| `data/deals.csv` | Financial close, COD, EPC contractor, lenders and debt where disclosed, from public financial closes |
| `data/risks.csv`, `data/ratings.csv` | Who carries each PPA risk in Saudi Arabia and Oman, with the mechanism and source; the sovereign and buyer ratings behind them |
| `data/roadmap.csv` | Dated tender, regulation, credit, grid, storage and trade events; each quantity is an input ID, never typed into the event text |
| `data/routes.csv` | Crude, LNG and power routes for the map as lon/lat waypoints, with capacity linked to an input |
| `data/sponsors.csv` | Each lead sponsor's home country, for the flags on the case page |
| `data/images.csv` | Every picture on the case page (Sentinel-2 views in `web/public/img/` and Wikimedia Commons photos) with its credit, licence and source URL |
| `data/milestones.csv`, `data/value_chain.csv`, `data/rates.csv` | Project milestones, named value-chain participants, US 10-year rates |
| `data/yield.csv`, `data/yield_grid.csv`, `data/raw/` | PVGIS site and grid yields and the raw API responses they came from |
| `src/nrep/` | Python that fetches public data, builds the workbook, map and deck, exports the web data and checks them |
| `tests/` | Tests, including a check that every workbook output matches an independent calculation |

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
make images   # fetch Sentinel-2 views and Commons photos for the page; credits go to data/images.csv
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
uv run ruff check src tests && uv run python -m pytest -q
```

The other targets run the commands listed in the `Makefile`, with `soffice.com` in place of `soffice`. `docs/maintainer-notes.md` explains the Windows details.

## Glossary

| Term | Meaning |
|---|---|
| LCOE | Levelised cost of electricity: the flat price per kWh that repays a plant's capex and operating cost at a given return over its life |
| PPA | Power purchase agreement: the long-term contract under which a buyer pays the project a tariff for each kWh |
| IPP | Independent power producer: a privately financed project company that sells power under a PPA |
| SPPC | Saudi Power Procurement Company, the buyer in Saudi Arabia's open solar rounds (NREP) |
| NREP | Saudi Arabia's National Renewable Energy Program, run through SPPC's tender rounds |
| PIF track | Solar projects developed with the Public Investment Fund, mostly with ACWA Power, outside the open rounds |
| Nama PWP | Nama Power and Water Procurement Company, Oman's single buyer of power |
| WACC | Weighted average cost of capital: the blended return lenders and equity need |
| kWac, kWdc | Plant capacity measured at the grid connection (AC) or at the panels (DC) |
| Shapley bridge | A split of a gap between two cases that averages each driver's effect over every order of change |
| War-risk premium | Extra capex per kWac for shipping and insurance while Gulf shipping is disrupted; an assumption with a range |
| Harvey ball | A filled, half-filled or empty circle showing whether a party carries, shares or does not carry a risk |

## Design notes for the web page

The page borrows working patterns from public energy-data sites, not their code or branding:

- Our World in Data's Grapher: each exhibit states its finding in the title and carries a source line, a table view and a CSV download.
- Ember's Electricity Data Explorer: a plain white layout with the headline number above the chart.
- The World Bank's Global Solar Atlas: the yellow-to-orange PVOUT scale for the yield map.
- Global Energy Monitor's Global Solar Power Tracker: filled markers for awarded plants, rings for sites still bidding.
- NREL's LCOE calculators: inputs grouped as cost, performance and finance, with the formula shown.
- Lazard's LCOE+ report: low-to-high range bars for the Round 7 forecast.

The sticky chapter bar, the bento of headline figures and the map's filter chips follow patterns seen in 21st.dev's component gallery. They were rebuilt by hand in plain CSS; the page uses no component library and copies no component code.

## Authors

Built by two equal contributors:

- **Shreshtha** ([@nightraven4545](https://github.com/nightraven4545))
- **Anklesh** ([@DogInfantry](https://github.com/DogInfantry))

To cite this work, use GitHub's "Cite this repository" button or [CITATION.cff](CITATION.cff).

## Licence and credits

Code and documentation are licensed under the [Apache License 2.0](LICENSE). Data files are compiled from the public sources listed in `data/sources.csv`; cite those sources when reusing figures.

Country borders on the map are from Natural Earth (public domain). The base map is OpenFreeMap's Positron style with OpenStreetMap data, drawn with MapLibre GL JS (BSD-3-Clause); the map carries their attribution. Satellite views contain modified Copernicus Sentinel data 2026, rendered through Microsoft's Planetary Computer. Each Commons photo carries the credit and licence its uploader gave, listed in `data/images.csv`. Country flags are HatScripts' circle-flags and icons are Phosphor, both MIT licensed.
