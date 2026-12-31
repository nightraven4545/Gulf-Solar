# Saudi Arabia's record solar tariffs, and what Oman can copy

**An LCOE and project-finance model of Saudi Arabia's 1.1 ¢/kWh solar bids, built from public data, with an interactive case page for Oman's single buyer, Nama PWP.**

[![Live case page](https://img.shields.io/badge/live-gulf--solar--web.vercel.app-c2780b)](https://gulf-solar-web.vercel.app)
[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-3a5fa8)](LICENSE)
[![Model: 27 tabs, 33 checks](https://img.shields.io/badge/model-27%20tabs%20%C2%B7%2033%20checks-1a9a8a)](model/NREP_Tariff_LCOE_Model.xlsx)
[![Python 3.12](https://img.shields.io/badge/python-3.12-1f2a36)](pyproject.toml)
[![Next.js static export](https://img.shields.io/badge/web-Next.js%20static%20export-1f2a36)](web/)

<p align="center">
  <a href="https://gulf-solar-web.vercel.app">
    <img src="docs/img/hero.jpg" width="100%" alt="Case page hero over a Sentinel-2 view of the Shuaibah solar plant: Najran at 1.09682 US cents per kWh, and the finding that Oman already got a Saudi-style thin return at its first large solar plant but lacks Saudi contract design">
  </a>
</p>

**[Open the live case page](https://gulf-solar-web.vercel.app)** · [Download the model (Excel)](model/NREP_Tariff_LCOE_Model.xlsx) · [Deck (PDF)](deck/NREP_Tariff_Replicability.pdf) · [One-pager](onepager/NREP_onepager.pdf) · [Model guide](docs/model-guide.md)

## TL;DR

**At its first large solar plant, Oman already got a Saudi-style thin return. What it lacks is Saudi contract design.** At commercial returns its solar costs slightly more than gas today, and 1 GW lots with 25-year contracts would make it clearly cheaper.

- **The thin return is already there.** Ibri II's owner files accounts. Its revenue over the energy Nama PWP bought implies 2.29 ¢/kWh, 38% below what a commercial return needs on that plant. It earns −1.1% a year over its 15-year contract; Saudi Arabia's Najran (1.4 GW, October 2025, 1.09682 ¢) earns 1.0% over 25.
- **The contract design is not.** Oman's solar needs 2.75 ¢ on today's terms (500 MW, 20 years) against 2.61 ¢ of gas fuel. 1 GW lots and 25-year contracts take it to 2.09 ¢, worth about USD 151m a year by 2031 (P10 to P90: 89 to 237). Nama PWP has already begun 1 GW lots; contract length alone, about USD 28m of it, is still open.
- **The weakest points.** The return finding rests on one plant awarded in 2019; over a 30-year life it earns 3.2%. The design's margin rests on large plants being cheap to run. If they save nothing on O&M the design still costs 2.46 ¢, and 2.56 ¢ once today's module price and freight are added, only just under gas.

## Key numbers

| Question | Answer | Where in the model |
|---|---|---|
| Lowest Saudi award since 2021 | 1.09682 ¢/kWh (Najran, October 2025); Shuaibah 1 was signed at 1.04 ¢ in April 2021 | `T_NAJRAN`, Tracker tab |
| Najran's return at the disclosed cost | 1.0% a year before leverage, against an assumed 5.0% cost of debt at award | `IRR_NAJRAN`, `KD_KSA_AWARD` |
| Najran's cost before any return | 1.03 ¢/kWh, so the bid leaves 0.07 ¢ for lenders, equity and tax | `VC_PRE_FIN`, `VC_LEFT` |
| Ibri II's implied price, and what it needed | 2.29 ¢ and 3.69 ¢ | `BT_REV_C`, `BT_MODEL_PPA` |
| Ibri II's return over 15 and 30 years | −1.1% and 3.2% | `BT_IRR_PPA`, `BT_IRR_LIFE` |
| Oman today, at commercial returns | 2.75 ¢ (P10 to P90: 2.67 to 3.25) | `OMN_CASE1` |
| Oman with 1 GW lots and 25-year contracts | 2.09 ¢ (2.01 to 2.45) | `OMN_CASE3` |
| The same if large plants save nothing on O&M | 2.46 ¢; 2.56 ¢ at today's module price and freight | `OMN_CASE3_OM`, `DRV_OMN3_NOW_OM` |
| Gas fuel at the regulated price | 2.61 ¢ (2.60 to 2.82) | `OMN_AVOIDED_GAS` |
| How often solar beats gas in 10,000 draws | 15% today, 99.5% with the design, 81% if large plants save nothing on O&M | Uncertainty tab |
| Curtailment the design can absorb | 20% before gas fuel is cheaper, 14% before the 2025 spot price is | System tab |
| Credit cover for Nama PWP | 0.22 ¢ before a fee, 0.09 ¢ after an illustrative one, about USD 20m a year | Credit tab |
| What a Saudi bid priced today needs | 1.30 ¢ (1.26 with normal shipping, 1.32 with Hormuz closed) | `DRV_R8_NOW`, Drivers tab |
| Round 7 forecast, made 19 November 2026 | 1.23 ¢; the same method overshot Round 6 by 7% | `RND7_MID_AVG`, Forecast and Backtest tabs |
| What Nama PWP paid for power in 2025 | 4.34 ¢/kWh, four times Najran's tariff | `NAMA_AVG_C`, Trade tab |
| Oil that installed Saudi solar would free | 167 kb/d (136 to 188), worth USD 5.0bn a year at USD 85 Brent, against USD 0.78bn of tariffs | Impact tab |

## A tour of the case page

The [live page](https://gulf-solar-web.vercel.app) runs as nine chapters. Each exhibit states its finding in the title and has a source line, a table view and a CSV download. Every number on it is read from the recalculated workbook.

<img src="docs/img/tiles.png" width="100%" alt="Headline tiles with ranges: Oman's solar today at 2.75 cents, gas fuel at 2.61 and the 1 GW, 25-year design at 2.09, each with its P10 to P90, and the yearly saving of USD 151m">

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/img/back-test.png" alt="Column chart: Ibri II's price of 2.29 cents, implied by filed accounts, against the 3.69 cents a commercial return needs over its contract, beside Najran at 1.10 against 1.67">
      <p><b>Oman already got the thin return.</b> Ibri II was paid 38% less than a commercial return needs, much as Najran was.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/img/oman-cases.png" alt="Dot chart of Oman's solar cost against a gas band at 2.61 cents: 2.75 today, 2.21 with 1 GW lots, 2.09 with 25-year contracts as well, 2.46 if large plants save no O&amp;M, and 2.56 with today's module price and freight added">
      <p><b>The design wins, with a caveat.</b> It stays under gas if large plants save nothing on O&amp;M, but only just once today's module price and freight are added.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/img/cost-stack.png" alt="Waterfall of Najran's required tariff: hardware, EPC and O&amp;M build to 1.03 cents before return; a commercial hurdle adds 0.64 cents, against the 1.10 cent bid">
      <p><b>The bid barely covers the plant.</b> Building and running Najran costs 1.03 ¢; the 1.10 ¢ bid leaves 0.07 ¢ for lenders, equity and tax.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/img/oil-value.png" alt="Arrow chart from tariffs paid to the value of oil freed by Saudi solar at three Brent prices, for the 17.8 GW installed fleet and the 36.5 GW contracted fleet">
      <p><b>Why Saudi Arabia buys.</b> Each dollar of tariff would free about 6.4 dollars of oil, falling to 5.3 as the fleet grows.</p>
    </td>
  </tr>
</table>

<img src="docs/img/value-chain.png" width="100%" alt="Value chain from polysilicon to grid, with plants, owners and country flags, and each step's share of the tariff Najran needs">

**The Gulf makes polysilicon and trackers today.** Wafers, cells and modules are only announced.

<img src="docs/img/map.jpg" width="100%" alt="Interactive map of tracked solar yield across Saudi Arabia and Oman, with utility solar projects sized by capacity, factories, crude and LNG export routes, the Strait of Hormuz and the planned GCC power link">

**Sunshine is strongest inland and in the north-west.** The map layers PVGIS tracked yield, every tendered plant, factories, export routes and the Hormuz chokepoint.

<img src="docs/img/from-space.jpg" width="100%" alt="Strip of Sentinel-2 satellite images of Gulf solar plants, among them Sakaka, Shuaibah, Sudair, Al Sadawi and Ibri II">

<p align="center"><img src="docs/img/phone.jpg" width="260" alt="The case page on a phone: the hero and headline figures in a single column"><br><sub>The page works at phone width too.</sub></p>

## FAQ

### Why are Saudi solar tariffs so low?
Three things, in about this order. Sponsors accept thin returns: Najran earns about 1.0% a year before leverage. The sites get strong sun. Disclosed build costs are low, about USD 503/kWac in 2025. Bridging IRENA's USD 44/MWh to Najran's USD 8.6 (real), accepted return explains USD 12, energy yield 11, capex 9 and O&M 3.

### Is 1.1 ¢/kWh a real cost?
No. It is a price, flat in nominal terms for 25 years. Restated as a constant real price it is 0.86 ¢. Najran costs about 1.03 ¢ to build and run before any return; at a commercial 5.6% hurdle it would need 1.67 ¢. Even a 35-year life at a 3% WACC supports only USD 460/kWac, so the true build cost must be lower than disclosed or the sponsor earns elsewhere in the value chain.

### Did Oman really get a thin return?
At one plant. Ibri II is the only Omani solar plant with filed accounts, and its price is implied by revenue over energy, not read from the contract. Over its 15-year contract it earns −1.1%, about 3 points under the US Treasury of its award date, as Najran does. If it runs 30 years at the same price, as its owner's depreciation implies, it earns 3.2%, and on that view Saudi returns are thinner.

### Can Oman match Saudi solar prices?
Not at commercial returns: even with Saudi-style lots and contracts it needs 2.09 ¢. What it can do is beat gas. Plant size and contract length account for 64% of the gap between an Omani and a Saudi plant at the same returns, and Nama PWP sets both. It has already begun 1 GW lots.

### Does Oman's solar beat gas?
On today's terms, narrowly not: 2.75 ¢ against 2.61 ¢ of fuel at the regulated price, and 2.93 ¢ at today's module price and freight. With 1 GW lots and 25-year contracts it does, at 2.09 ¢ (2.19 ¢ with those prices). This compares solar with fuel only. Solar does not replace the gas plant needed after dark; round-the-clock solar with storage ran at 5.4 to 8.2 ¢ in 2025.

### What does Oman's credit rating cost?
On a 1 GW tender with a 25-year contract, each Moody's notch between Saudi Arabia's Aa3 and Oman's Baa3 adds about 0.036 ¢. Closing all six saves 0.22 ¢ before a guarantor's fee and about 0.09 ¢ after an illustrative one, or USD 20m a year. The fee is the average on MIGA's portfolio, not a quote, and Oman's eligibility was not checked.

### What would a Saudi solar bid cost today?
About 1.30 ¢ for the next round, at Najran's own return. Since October 2025 higher long rates add 0.10 ¢, module prices 0.04 ¢, war-risk freight 0.03 ¢ and the Round 7 sites' weaker sun 0.03 ¢. The Strait of Hormuz matters less than rates: 1.26 ¢ with normal shipping, 1.32 ¢ if it stays closed for the whole build.

### What does solar free up for export?
The 17.8 GW of Saudi solar that KAPSARC counts as installed would free about 167 kb/d of crude and fuel oil in a full year, 17% of what Saudi Arabia burned in 2025. At USD 85 Brent that is worth USD 5.0bn, against USD 0.78bn of tariffs. Each new plant frees less than the last, because solar uses up the oil burned in daylight. That count appears to include every plant due in 2026, so some may not be running yet.

### What does the model forecast for Saudi Round 7?
1.23 ¢, weighted by capacity, if the winners accept the same returns Round 6 winners did. The table below gives each site's range. The same method, run on Round 6 from Round 5 returns, came out 7% too high, with an average miss of 9% per site.

### How do I rebuild the model?
See [Rebuild](#rebuild). It needs Python 3.12 with `uv` and LibreOffice for recalculation.

## Prediction: Saudi Round 7 (made 19 November 2026)

Round 7 bids for four PV sites closed on 13 September 2026, and SPPC had announced no winners by 31 December 2026. The forecast is frozen as made. If the winners accept the same returns Round 6 winners did, at the 2025 disclosed cost, the model expects these tariffs (US cents per kWh):

| Site | Region | MWac | Energy kWh/kWac | At Najran's return (1.1%) | At the Round 6 average (2.2%) | At the highest Round 6 return (4.2%) |
|---|---|---|---|---|---|---|
| Tabarjal II | Al Jouf | 1,400 | 3,181 | 1.12 | 1.23 | 1.46 |
| Mawqaq | Hail | 600 | 3,149 | 1.13 | 1.24 | 1.48 |
| Tathleeth | Aseer | 600 | 3,212 | 1.11 | 1.22 | 1.45 |
| South Al Ula | Madinah | 500 | 3,124 | 1.14 | 1.25 | 1.49 |

Weighted by capacity, the central case is 1.23 ¢. The `Forecast` tab holds this and later forecasts as a dated scorecard, including Oman's Al Kamil II (1.39 to 2.23 ¢, bids due in February 2027). Round 8 and Sinaw wait for yield data.

## What is here

| Path | What it is |
|---|---|
| `web/` | The case page and live tariff calculator (Next.js static export on Vercel). `src/nrep/export_site.py` writes its data from the recalculated workbook, and a test checks that the calculator reproduces the workbook to nine decimal places |
| `model/NREP_Tariff_LCOE_Model.xlsx` | The model. 27 tabs, live formulas, no macros. Start on the Cover tab |
| `deck/NREP_Tariff_Replicability.pptx` and `.pdf` | 29 slides: a summary, three sections (what Saudi Arabia built, what the bids imply, what it means for Oman) and a 3-slide appendix. Every number is read from the model |
| `onepager/NREP_onepager.pdf` | One-page summary |
| `docs/model-guide.md` | Tab-by-tab and formula-by-formula walkthrough, with a worked Najran example |
| `docs/maintainer-notes.md` | How the build fits together, what the checks and tests guard, how to make common changes, and problems already solved |
| `docs/map.png`, `docs/waterfall.png` | Resource map (PVGIS tracked yield on a 1° grid with awarded projects and Round 7 sites) and the IRENA-to-Najran bridge, as drawn for the deck |
| `docs/img/` | Screenshots of the live case page used in this README, and the social preview card |
| `data/tracker.csv` | 47 rows: Saudi PV awards of 200 MW and above since 2018 from both buying tracks, with lead sponsor; the Round 7 and Round 8 sites; Oman's five solar IPPs, Al Kamil I the latest; UAE and Qatar comparators |
| `data/capex_evidence.csv` | Disclosed project costs from ACWA Power and Masdar filings |
| `data/assumptions.csv` | 165 inputs, each tagged Reported, Derived or Assumed, with a low and high value and a source |
| `data/sources.csv` | 192 sources with URLs and access dates |
| `data/deals.csv` | Financial close, COD, EPC contractor, lenders and debt where disclosed, from public financial closes |
| `data/risks.csv`, `data/ratings.csv` | Who carries each PPA risk in Saudi Arabia and Oman, with the mechanism and source; the sovereign and buyer ratings behind them |
| `data/targets.csv`, `data/oman_energy_mix.csv`, `data/oman_bst_2026.csv` | 36 Saudi and Omani government targets with the latest actuals; Nama PWP's planned energy mix to 2032; Oman's 2026 bulk supply tariff by month and hour |
| `data/forecasts.csv`, `data/uncertainty.csv` | Dated forecasts, frozen once made; P10 to P90 of the headlines from 10,000 seeded draws |
| `data/supply_chain.csv` | Twelve steps from polysilicon to grid, with plants, owners, status and sources |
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
2. **Sunshine.** PVGIS 5.3 gives the yield of a single-axis tracker at each site and on a 1° grid for the map. One factor converts that to delivered AC energy per kWac. Saudi Arabia's is the average of seven plants' planned output; Oman's is the midpoint of what Nama PWP bought from Ibri II and Manah II in 2025.
3. **Cost.** Four views of capex: disclosed total investment per project (ACWA Power's FY2025 investor report, Masdar), IRENA's 2025 Saudi figure, a bottom-up build at December 2026 module prices, and the capex each tariff implies.
4. **Engine.** A closed-form after-tax levelised cost for every award gives the capex at which the tariff earns a 5.6% hurdle WACC, the project return at the disclosed cost, and the real-equivalent tariff. A single-asset project finance model adds sculpted debt and equity returns.
5. **Attribution.** A Shapley decomposition splits the gap between IRENA's global average and Najran across energy, capex, O&M and return. It averages each driver's effect over every order of change, so no ordering choice is hidden.
6. **Value chain.** Najran's required tariff is split into hardware, EPC and fees, O&M, return on capital and tax, each with named participants. A grid of plant life against WACC shows what has to be true for the bid to reach the disclosed cost.
7. **Impact.** Solar output, the heat rate of the oil plant it displaces and the energy in a barrel give the oil freed, its value and the CO2 avoided, set against the tariffs paid. The share of output that displaces oil falls as solar uses up the oil burned in daylight.
8. **Oman.** The same engine runs on Ibri's yield, Oman's disclosed Ibri III cost, O&M from Ibri II's accounts and financing adjusted for Oman's sovereign risk (Damodaran, January 2026). A second Shapley split separates what Oman inherits from what its tender design controls. Savings count only the 2031 solar not yet under contract. Four tests stress the result on O&M and on today's prices.
9. **Forecasts and back-tests.** The engine's closed form, run at each site's yield and the returns the last round's winners accepted, gives a dated range for the next awards. The same method is tested on Round 6, and the whole model on Ibri II's filed accounts.
10. **Credit and risk.** A matrix records who carries each of eight PPA risks in each market and how. A rating ladder re-prices Oman's GW-scale, 25-year case at every Moody's notch from Aa3 to Ba1, moving debt and equity costs with Damodaran's default spread for each rating. Credit cover is priced net of MIGA's average fee.
11. **Cost drivers.** Najran's bid is re-priced at its own return one driver at a time: module prices, war-risk freight, the rise in long rates and the Round 7 sites' sun, all from October 2025 to December 2026. Three Hormuz cases change only the freight.
12. **Roadmap.** Tender, regulation, credit, grid, storage and trade events are dated and linked to inputs. A grid block tests Nama PWP's peak growth and what its 2031 solar plan means for capacity, curtailment and the GCCIA link.
13. **Trade.** Deal terms come from public financial closes. The oil and gas solar frees are valued at three oil prices and the JKM spot price, Nama PWP's 2025 annual report gives its average power cost, and the GCCIA link gets a ceiling value.

14. **Uncertainty.** 10,000 seeded draws over the input ranges give P10 to P90 for each headline. Inputs are drawn independently.

## Limits

- The thin return rests on one Omani plant, awarded in 2019 and priced from its accounts. Nama PWP does not publish its solar tariffs.
- Most of the gain from scale is O&M falling from USD 17 to 8 per kWac, which rests on two plants in two countries. The 99.5% odds assume large plants run at USD 6 to 12; without that saving they are 81%.
- The base cases leave out today's module price and freight, which add about 0.1 ¢ to the design and 0.2 ¢ to today's terms.
- On Ibri II's yield alone, Oman's solar on today's terms ties with gas.
- Saudi yields rest on seven plants' planned output, not meter readings. No metered output for a Saudi plant was found.
- Al Sadawi's coordinates in `data/tracker.csv` are a provincial proxy about 440 km from the plant. Its yield feeds the fleet average behind the oil figures. Nearby grid points suggest the effect is under 1% of that plant's yield. PVGIS is offline until 4 January 2027, so this fix, the yields of nine Saudi sites and the Round 8 and Sinaw forecasts follow in v1.1.1.
- Sakaka and Rabigh may be placed about 28 km from the plants.
- Disclosed "total investment cost" may include development fees and EPC margins paid to sponsor affiliates. If so, the true build cost is lower and part of the sponsors' return sits outside the project company.
- Output after the contract counts only where a longer plant life is shown.
- Debt margin, equity hurdle and Saudi O&M are assumptions with ranges; no public source gives them for Saudi solar.
- Credit cover follows MIGA's average fee. It is an illustration, not a quote, and Oman's eligibility was not checked.
- Oil displacement assumes 80% of the first plant's output displaces oil and 45% of oil is burned in daylight. A saved barrel is valued at export prices, which depends on room on the Red Sea route.
- No curtailment forecast or hourly load is published for Oman, so the model shows how much curtailment solar can absorb and not how much there will be.
- PPA clause text is not public in either market, so the risk matrix follows typical Gulf IPP practice and rating reports, and each row that relies on them says so.
- The GCCIA link's export value is a ceiling: no market or price for Oman's exported power exists yet.

## Rebuild

Needs Python 3.12+ with `uv`, and LibreOffice for recalculation and PDF export.

```
make data     # pull PVGIS site and grid yields (and KAPSARC's project list) into data/
make images   # fetch Sentinel-2 views and Commons photos for the page; credits go to data/images.csv
make simulate # rerun the seeded draws after any input change
make model    # build the workbook and recalculate it
make deck     # draw the map, then build the deck and one-pager from the recalculated workbook
make check    # lint and tests
make site     # export the web data, test the calculator and build the case page
```

On Windows without `make`, run the steps from Git Bash. Set `PYTHONUTF8=1` first, or Python reads and writes the CSVs in the Windows code page and garbles characters such as the © in image credits. Call LibreOffice as `soffice.com`, its console launcher, and move the recalculated file back:

```
export PYTHONUTF8=1
uv run python -m nrep.simulate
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
| War-risk premium | Extra module freight per kWac while Gulf shipping is disrupted; no insurance rate for module cargo was found |
| Harvey ball | A filled, half-filled or empty circle showing whether a party carries, shares or does not carry a risk |

## Design notes for the web page

The page borrows working patterns from public energy-data sites, not their code or branding:

- Our World in Data's Grapher: each exhibit states its finding in the title and carries a source line, a table view and a CSV download.
- Ember's Electricity Data Explorer: a plain white layout with the headline number above the chart.
- The World Bank's Global Solar Atlas: the yellow-to-orange PVOUT scale for the yield map.
- Global Energy Monitor's Global Solar Power Tracker: filled markers for awarded plants, rings for sites still bidding.
- NREL's LCOE calculators: inputs grouped as cost, performance and finance, with the formula shown.
- Lazard's LCOE+ report: low-to-high range bars for the forecasts.

The sticky chapter bar, the bento of headline figures and the map's filter chips follow patterns seen in 21st.dev's component gallery. They were rebuilt by hand in plain CSS; the page uses no component library and copies no component code.

## Authors

Built by two equal contributors:

- **Shreshtha** ([@nightraven4545](https://github.com/nightraven4545))
- **Anklesh** ([@DogInfantry](https://github.com/DogInfantry))

To cite this work, use GitHub's "Cite this repository" button or [CITATION.cff](CITATION.cff).

## Licence and credits

Code and documentation are licensed under the [Apache License 2.0](LICENSE). Data files are compiled from the public sources listed in `data/sources.csv`; cite those sources when reusing figures.

Country borders on the map are from Natural Earth (public domain). The base map is OpenFreeMap's Positron style with OpenStreetMap data, drawn with MapLibre GL JS (BSD-3-Clause); the map carries their attribution. Satellite views contain modified Copernicus Sentinel data 2026, rendered through Microsoft's Planetary Computer. Each Commons photo carries the credit and licence its uploader gave, listed in `data/images.csv`. Country flags are HatScripts' circle-flags and icons are Phosphor, both MIT licensed.
