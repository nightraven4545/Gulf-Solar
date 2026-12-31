# Model guide

This guide walks through `model/NREP_Tariff_LCOE_Model.xlsx` tab by tab. It explains what each calculation does and why it is built that way. If you can follow the Najran example in section 4 with a calculator, you can defend every number in the model.

## 1. What the model answers

Saudi Arabia has bought solar power at 1.0 to 1.8 US cents per kWh since 2021. IRENA puts the 2025 global average cost of utility solar at USD 44/MWh (4.4 cents), and its own Saudi average at USD 40/MWh. The model asks four things:

1. What would have to be true about cost, sunshine and financing for a bid like Najran (1.09682 cents, Masdar, October 2025) to earn a normal return?
2. How much of the gap to the global average comes from each of those?
3. If Oman's single buyer (Nama PWP) ran the same kind of tender, what tariff should it expect, and does that beat gas?
4. Do the answers hold up against a plant that has filed accounts, and how sure can we be?

## 2. Tab order and flow

`Inputs` → `Tracker` and `Yield` → `Engine` (with `Engine_CF`) → `Sensitivity`, `Bridge`, `Oman` → `Impact`, `Value_chain`, `Changes`, `Forecast`, then `Credit`, `Drivers`, `Roadmap`, `Trade`, `Backtest`, `Supply_chain`, `System`, `Uncertainty` and `Plans`. `Capex` collects cost evidence. `PF_Model` is a levered view of one project. `Checks` ties the tabs together. `Cover` shows the headline numbers and the combined check.

Colour code: blue text is an input or reported figure, green text is a link from another tab, black text is a calculation. Yellow fill marks an assumption with no direct source. Green fill marks an output.

## 3. Inputs

Every input sits on one row of `Inputs` with a base value, a low and a high, a unit, a type and a source ID from `Sources`. The type tells you how much weight it can bear:

- Reported: copied from a source (for example, the Najran tariff, IRENA's USD 667/kWdc global installed cost, Damodaran's country risk premiums).
- Derived: calculated from reported figures (for example, the 72 to 78% gearing seen in two financial closes, or Oman's O&M cost from Ibri II's accounts).
- Assumed: a judgement, with a range. The debt margin and equity hurdle are assumed because no public source gives them for Gulf projects.

Every input has a workbook name equal to its ID, so formulas read `=CAPEX` rather than `=Inputs!$D$7`. The `_LO` and `_HI` names point at the range ends. The derived block below the main inputs holds:

| Name | Formula | Value |
|---|---|---|
| YIELD_CAL | Mean of seven Saudi plants' yield factors, from `Yield` | 1.182 |
| OMN_YIELD_CAL | Midpoint of Ibri II and Manah II, from `Yield` | 1.227 |
| KD_KSA | December 2026 swap + margin: 4.70% + 1.25% | 5.95% |
| WACC_KSA | 75% × 5.95% × (1 − 10%) + 25% × 9% | 6.27% |
| KD_KSA_AWARD | December 2025 swap + margin: 3.75% + 1.25% | 5.00% |
| WACC_KSA_AWARD | The same weights at the award-date cost of debt | 5.63% |
| REAL_KSA | (1 + 5.63%) / (1 + 2.3%) − 1 | 3.25% |
| KD_OMN | KD_KSA + Oman default spread − Saudi default spread | 7.31% |
| OMN_HR_HHV | Gas plant heat rate × 1.114, on the higher heating value | 7.02 |
| KE_OMN | Equity hurdle + Oman country risk premium − Saudi premium | 11.07% |

### Two dated financing sets

A bid must be judged against the money of its day, and the next tender against today's.

- **Award-date set** (`KD_KSA_AWARD`, `WACC_KSA_AWARD`): the December 2025 swap, the nearest sourced rate to the October 2025 Round 6 awards. Used by `Engine`, `PF_Model`, `Sensitivity`, `Bridge` and `Value_chain`.
- **Priced today** (`KD_KSA`, `WACC_KSA`, `KD_OMN`): the 29 December 2026 swap. Used by `Oman`, `Credit` and the end of each `Drivers` bridge.

The equity hurdle is held at 9% at both dates.

### Why the yield factors matter

PVGIS gives the output of 1 kWp of modules on a single-axis tracker at each site, after temperature, angle and spectral losses but before soiling, inverter, clipping and availability. A tariff is paid per kWh delivered per kWac of plant. Dividing a plant's yearly output per kWac by its PVGIS yield gives a factor that covers the DC/AC ratio and all remaining losses.

- **Saudi Arabia: 1.182**, the mean of seven plants (1.124 to 1.243). The outputs are the plans published in December 2021, not meter readings; no metered output of a Saudi plant is public.
- **Oman: 1.227**, the midpoint of two plants on energy Nama PWP bought in 2025. Ibri II (1.294) was in its fourth full year. Manah II (1.160) is treated as a floor: Nama PWP dates its commercial operation to the second quarter of 2025, and per MWp it gave 8% less than Ibri II, so the year was probably not clean. Manah I is left out because it entered the market on 5 March 2025. The range runs from one plant to the other.

### Oman's O&M

Ibri II's audited accounts give revenue less operating profit before depreciation of USD 16.4 per kWac in 2024 and 17.6 in 2025. `OMN_OPEX` is 17.0 for a 500 MW plant, more than twice the USD 8 used at GW scale. The GW figure is supported by MBR Phase 5 (900 MW, Dubai), whose accounts give 6.6 on the same count. Oman's higher yield and higher O&M pull in opposite directions, so they were changed together.

### The PVGIS grid on Yield

Below the site table, `Yield` holds PVGIS's one-degree grid over Saudi Arabia and Oman, run with the same tracker settings as the sites: 198 samples, named `YIELD_GRID`. Eight named cells above it summarise the grid. Saudi samples run from 2,138 to 2,788 kWh/kWp and the best Omani sample is 2,692. Najran beats 88% of Saudi samples and Samtah 2%; Ibri beats 11% of Saudi samples and 23% of Omani ones. The statistics are `MINIFS`, `MAXIFS` and `COUNTIFS` over the grid, so they follow a refetch.

Nine Saudi sites have no PVGIS yield yet, because the service is offline until 4 January 2027. `Engine` skips them. Their tariffs still count in the average.

## 4. The engine, column by column (Najran row)

Each row asks: at what capex would this tariff earn exactly the hurdle WACC after tax? Every step is a column so it can be audited.

Notation: T tariff (USD/kWh), E year-1 energy (kWh/kWac), O year-1 O&M (USD/kWac), r WACC, n PPA years, d degradation, g O&M escalation, τ tax rate, D depreciation years.

**Present value of energy (columns N, O).** Energy falls by d each year, so year t produces E × (1 − d)^(t−1). Discounted, the sum of that series has a closed form. With q = (1 − d) / (1 + r):

PV factor = q × (1 − q^n) / ((1 − q) × (1 − d))

Najran: q = 0.996 / 1.05625 = 0.94296, PV factor = 12.775. Revenue PV per kWac is T × E × 12.775 = 0.0109682 × 3,171 × 12.775 = USD 444.3.

**Present value of O&M (columns P, Q).** Same formula with growth g instead of decline. q = 1.02 / 1.05625 = 0.96568, PV factor = 16.064, so O&M PV = 8 × 16.064 = USD 128.5.

**Tax shield (columns R, S).** Straight-line depreciation of capex C over D years saves τ × C / D a year. Its PV is τ × C × annuity(r, D) / D. Column S holds τ × annuity / D = 0.10 × 13.252 / 25 = 0.0530, so the shield is 5.3% of capex.

**Implied capex (column T).** After-tax value equals capex when:

C = (1 − τ) × (T × E × PV_energy − O × PV_O&M) / (1 − shield)

Najran: 0.9 × (444.3 − 128.5) / (1 − 0.0530) = USD 300/kWac.

**Required tariff at base capex (column U).** The same equation solved for T with C = USD 520:

T = (C × (1 − shield) + (1 − τ) × O × PV_O&M) / ((1 − τ) × E × PV_energy) = 1.67 cents.

So at disclosed costs and the financing of its own award date, a Najran-quality site needs about 1.67 cents. Masdar bid 1.10. At today's rates the same site needs 1.75 (`KSA_COMMERCIAL` on `Oman`).

**Disclosed capex and IRR (columns V to X).** Column V takes the project's own disclosed cost where one exists, else the average for its vintage year on `Capex` (USD 503/kWac for 2025; Najran's own cost is not published). Column X is the IRR of the cash flows on `Engine_CF` at that cost: 0.99% after tax, nominal, against a 5.00% cost of debt at the time.

**Real-equivalent tariff (columns Y to AA).** A flat 1.097 cents for 25 years is worth less each year in real terms. The constant real price with the same present value is 0.862 cents in year-0 money. That is the like-for-like figure to set against IRENA's real LCOE.

**Tariff at reference yield (column AB).** Tariff × E / average Saudi E. It removes the sunshine advantage so tariffs can be compared on cost and returns alone.

### Rebuild exercise

On a blank sheet, rebuild the Najran row from the inputs only: E, the two PV factors, the shield, implied capex and required tariff. You have it right when you hit 3,171 kWh, 12.775, 16.064, 0.0530, USD 300 and 1.668 cents. Then change CAPEX to 450 on `Inputs` and check that your required tariff moves the same way as `Engine!U` for Najran.

## 5. Engine_CF

One row of annual cash flows per tariff: year 0 is minus the disclosed capex, and years 1 to n are EBITDA less tax on (EBITDA − depreciation). The IRR in column AP feeds `Engine!X`. Rows with no disclosed cost for the project or its vintage stay blank. The Checks tab rebuilds Najran's cash flows at the implied capex and confirms the IRR comes back to exactly the hurdle WACC, which proves the closed form and the cash flows agree.

## 6. PF_Model

Pick a project in C4. The model runs 35 annual columns per kWac.

1. CFADS is EBITDA less tax computed without interest.
2. Target debt service is CFADS / minimum DSCR during the tenor.
3. Debt capacity is the PV of that service at the award-date cost of debt. Debt raised is the lower of capacity and 80% of capex.
4. Actual service is the target scaled down if gearing binds. The balance rolls forward, interest is charged on the opening balance, and cash tax uses profit after interest.
5. Equity cash flow is EBITDA less debt service less cash tax.

Sculpting on CFADS before the interest tax shield avoids a circular reference. The shield then goes to equity.

For Najran at USD 503/kWac, the DSCR test supports 52% gearing, the project IRR is 1.0%, and equity IRR is −2.9%. A 1.0% unlevered return is below the 5.0% cost of debt, so leverage hurts.

## 7. Sensitivity

The top table recomputes Najran's required tariff with one input at a time at its low and high value. Swings, largest first: capex (1.49 to 2.01 cents), PPA length (1.53 at 35 years, 1.81 at 20), O&M (1.59 to 1.83), the yield factor (1.53 to 1.76), the equity hurdle, then the debt terms. The grid below shows required tariff for capex 350 to 650 against WACC 3% to 9%. Najran's 1.10 cents needs capex of USD 350/kWac at a WACC of about 4%; at USD 400 no WACC in the grid is low enough. Oman has its own tornado on `Uncertainty`.

## 8. Bridge (IRENA global average to Najran)

Both ends are put on IRENA's basis: per kWdc, real terms, no tax, no degradation, LCOE = (capex × capital recovery factor + O&M) / energy.

- End A uses IRENA's 2025 global figures (USD 667/kWdc, 16.5% capacity factor, USD 12.2/kWdc O&M). The model solves for the real return that turns them into USD 44/MWh: 5.84%.
- End B uses Najran's inputs divided by the DC/AC ratio. The model solves for the real return that turns them into Najran's real-equivalent tariff: −0.60%.

Four things differ between A and B: capex, energy, O&M, and the return (with life). Changing them one after another gives a different bar for each depending on the order. The Shapley table runs all 16 combinations and averages each driver's effect over every order, so the bars add up and no ordering choice is hidden. Result, USD/MWh: 44.0, then return −12.0, energy −11.4, capex −8.6, O&M −3.3, giving 8.6 real. Adding back the flat nominal basis (+2.4) gives Najran's 11.0.

About 57% of the gap is sunshine and capex (things a buyer can find or tender for), O&M is another 9%, and 34% is the return the sponsor accepted.

## 9. Oman

Same engine, priced today, two columns: a Najran-quality Saudi site at the Saudi hurdle (1.75 cents) and Ibri in Oman at Oman's hurdle (2.75 cents). Oman's financing adds the gap in sovereign default spread (Baa3 vs Aa3) to debt and the gap in country risk premium to equity. A 16-row Shapley table splits the 1.00-cent difference into resource (0.13), capex, O&M and scale (0.52), financing and tax (0.23) and contract tenor (0.13).

### Cases and moves

The cases are cumulative and run in the order Nama PWP controls them:

| Case | Cents | Step | USD m a year |
|---|---|---|---|
| 1. As today: 500 MW, 20-year PPA, Oman risk | 2.753 | | |
| 2. Plus GW-scale tenders | 2.212 | 0.541 | 122 |
| 3. Plus 25-year PPAs | 2.086 | 0.126 | 28 |
| 4. Plus multilateral credit cover, net of its fee | 1.996 | 0.090 | 20 |
| 5. Plus a Najran-style sponsor return | 1.196 | 0.800 | up to 181 |

- **Scale** cuts capex from USD 570 to 520 per kWac and O&M from USD 17 to 8. Two thirds of the step is O&M: with O&M left at 17 the case is 2.571 (`OMN_CASE2_CAPEX`). Nama PWP's 2026-2032 statement already plans ten 1 GW lots, so this move is under way.
- **Tests of the headline.** Two cells swap O&M between plant sizes; two on `Drivers` add today's module price and freight (USD 49/kWac), which the cases leave out.

| Test (gas fuel is 2.61) | Cents | Cell |
|---|---|---|
| Case 3, if O&M stays at USD 17 | 2.457 | `OMN_CASE3_OM` |
| Case 1, if O&M were already USD 8 | 2.394 | `OMN_CASE1_OM` |
| Case 1, at today's module price and freight | 2.931 | `DRV_OMN1_NOW` |
| Case 3, at today's prices and with O&M still USD 17 | 2.564 | `DRV_OMN3_NOW_OM` |

- So the design survives either test alone and only just survives both together. Add Manah II's weaker yield as well and it loses to gas.
- **Credit** is a separate step because Nama PWP cannot grant it to itself. Moody's rates it level with Oman, so a state guarantee adds nothing. The instrument here is multilateral cover of the buyer's payments. Its fee, 0.92% a year, is MIGA's premium income over average exposure in the year to June 2024, charged on both debt and equity. Free cover would save 0.215 cents; after the fee 0.090 is left; at a fee of 1.56% nothing is left (`CR_FEE_MAX`).
- **Savings** count only solar not yet under PPA. Five 500 MW plants already hold contracts, about 7.5 of the 30.1 TWh planned for 2031, which leaves 22.6 TWh. If the tenders already out (Sinaw and Al Kamil II) also keep their terms, the first three moves are worth USD 137m, not 171m.
- Each move is the step between two cases, so they add up. A check tests it in cents and in dollars.

### What solar has to beat

| Benchmark | Cents | Basis |
|---|---|---|
| Spot price, 2025 average | 2.41 | OMR 9.274/MWh, all hours, not midday |
| Gas fuel, regulated price | 2.61 | USD 4.15 × 6.3 MMBtu/MWh |
| The same gas at the price industry pays | 3.80 | USD 5.41 × 7.02 |
| The same gas as LNG | 5.40 | Brent-linked netback × 7.02 |

Heating values: the 6.3 heat rate comes from a listed generator's gas bill, and implies the lower heating value. LNG and industrial gas are sold on the higher one, so those lines and all gas volumes use 6.3 × 1.114 = 7.02. The fuel cost paid is the same on either basis.

At commercial returns, Oman's solar on today's terms costs 0.14 cents more than the fuel of a gas plant. Gas would have to cost USD 4.37/MMBtu, not 4.15, for the two to match. With scale and tenor the threshold is USD 3.31.

## 10. Impact

This tab answers why Saudi Arabia accepts the deal. Each MWh of solar lets an oil-fired plant burn less, and the oil can be exported.

- Output: GW × average Saudi energy per kWac (3,030 kWh) gives 53.9 TWh a year for the 17.8 GW KAPSARC counts as installed in August 2026 and 110.6 TWh for the 36.5 GW of utility PV contracted. These are full-year rates. KAPSARC's count equals the official end-2025 solar fleet (11.9 GW) plus all 5.9 GW due in 2026, so some of it may not be running yet. Saudi renewables actually generated 24.7 TWh in 2025, when most of the fleet was not yet complete.
- Oil displaced: the first plants displace oil with 80% of their output (assumed). The share then falls as solar uses up the oil burned in daylight. That pool is 2025's 991 kb/d of crude and fuel oil, plus the 93 kb/d that 2025's renewables had already displaced, times 45% for daylight hours (assumed): 488 kb/d. With full displacement F and pool P, oil freed is P × (1 − exp(−0.8 × F / P)).
- Result: 167 kb/d for the installed fleet, 17% of 2025 oil burn, and 281 kb/d for the contracted fleet, 28%. The average share is 65% and then 54%; the next plant after that would displace oil with only 34% of its output.
- Value: barrels × (Brent USD 85 less a USD 3 discount) = USD 5.0bn a year against USD 0.78bn of tariffs, or 6.4 dollars of oil per dollar of tariff. For the contracted fleet the ratio falls to 5.3.
- Two outside checks. SaudiEnergy says 226 TWh a year of renewables would displace 1.04 mb/d by 2030; on that arithmetic the contracted fleet would free 509 kb/d, an upper bound that counts every MWh as oil. And SaudiEnergy plans zero oil burn by 2030: once gas conversions finish, solar saves gas instead, about 861 million MMBtu a year.

This is a saving against what would have been burned. It is not a fall in recorded burn, which rose slightly in the first eight months of 2026 (S214).

The Oman block takes solar output from Nama PWP's 7-Year Statement (23.7 TWh in 2030, 30.1 TWh in 2031). The gas saved in 2031 is 211 million MMBtu, worth USD 786m at the regulated price and USD 1,624m at the LNG netback.

## 11. Value_chain

Three blocks.

The cost stack splits Najran's required tariff at base capex (1.67 cents) into who earns it. Lifetime energy is the degraded output over 25 years (75,590 kWh/kWac) and lifetime O&M is USD 256/kWac. Capex (USD 520) is split by the bottom-up shares on `Capex`, so modules are 0.20 cents, trackers 0.13, inverters 0.06, balance of system and freight 0.14, EPC and fees 0.17, and O&M 0.34. Together these give the cost before any return: 1.03 cents, undiscounted. The return on capital (0.57) is the pre-tax tariff at the hurdle WACC less that cost, and tax (0.07) is the required tariff less the pre-tax one. The stack sums to the Engine's required tariff. Najran's 1.10-cent bid leaves 0.07 cents for capital and tax.

The what-has-to-be-true grid recomputes the capex Najran's tariff supports for lives of 25, 30 and 35 years and WACCs from 3% to 7%. The best cell, 35 years at 3%, supports USD 460/kWac. Cells that reach the USD 503 disclosed cost turn green; none do. The grid holds the yield factor at 1.182 and O&M at USD 8. Lives beyond 25 years assume the PPA is extended at the same tariff.

The timeline lists dated milestones for Sakaka, Sudair, Al Sadawi, Najran and Ibri III, with a month index (`=VALUE(LEFT(D,4))*12+VALUE(MID(D,6,2))`) and months since each project's first milestone (`MINIFS`).

## 12. Changes and the sponsor league

`Changes` lays out 2018 to 2026 by year: the US 10-year Treasury average (a proxy for SAR swap rates under the peg), the average Saudi PV tariff awarded (`AVERAGEIFS` on `Engine`), the average disclosed cost by vintage and the number of awards. Rates rose from 1.45% in 2021 to 4.29% in 2025 while disclosed cost fell from USD 744 to 503/kWac. Below sit the delivery block (19.3 GW installed, 23.9 under development, 20.6 tendered, against a 130 GW target and a 74.2 GW forecast, so a 55.8 GW gap) and the storage block.

The sponsor league sits at the foot of `Tracker`. `SUMIFS` adds MW and MW × tariff over awards, which gives each sponsor's GW and MW-weighted tariff. ACWA Power has 27.41 GW at 1.447 cents, Masdar 5.4 GW at 1.347, against 1.439 for the whole programme.

## 13. Forecast and scorecard

A forecast is only worth something if it cannot be edited later. `data/forecasts.csv` holds each one with its date, energy, cost and returns; the scorecard at the foot of the tab reads it. Fill in `actual`, `winner` and `status` when an award appears, and the tab works out the error and whether it fell inside the range.

| Made | Site | Low | Mid | High |
|---|---|---|---|---|
| 19 November 2026 | Round 7, four sites, 3.1 GW | 1.11 to 1.14 | 1.23 by MW | 1.45 to 1.49 |
| 31 December 2026 | Al Kamil II, Oman, 1 GW | 1.39 | 1.81 | 2.23 |
| 31 December 2026 | East Al-Amoah and Tumair (Round 8), Sinaw (Oman) | waiting for PVGIS yields | | |

- **Round 7** uses Najran's, the average and the highest Round 6 return. No award had been found by 31 December 2026. The block above the scorecard reruns the method on today's inputs. It gives almost the same answer, because the inputs that set the forecast also set the returns it reuses. It is not the forecast.
- **Al Kamil II** cannot use Saudi returns. Low is Ibri II's return over a 30-year life (3.2%). Mid adds the rise in the US 10-year Treasury since Ibri II's 2019 award (6.1%). High is a commercial return over a 20-year contract.
- Nama PWP has never published a solar tariff, so each Oman row says what would score it: the owner's filed revenue over Nama PWP's yearly purchases, as done for Ibri II.

South Al Ula's site is not published. The town itself sits in terrain PVGIS shades (2,445 kWh/kWp), so the tracker uses open ground about 20 km south (2,584), flagged as approximate.

## 14. Credit

Who carries each risk, and what the buyer's rating is worth.

- The risk matrix lists eight risks for each market (volume, price, curtailment, FX, change in law, termination, buyer payment, construction). Each party cell says `Carries` (bears the loss), `Shares` or nothing, with the mechanism in plain words. Where PPA clauses are not public the row says "typical Gulf IPP practice" and cites the closest public source.
- The ratings table holds the sovereign and buyer ratings as text.
- The ladder re-prices Oman case 3 (GW-scale tender, 25-year PPA) at every Moody's notch from Aa3 to Ba1. Debt costs `KD_KSA + DS_x - DS_KSA`; equity costs `EQ_HURDLE + (DS_x - DS_KSA) * (CRP_OMN - CRP_KSA) / (DS_OMN - DS_KSA)`. At Baa3 that is case 3 exactly (2.086 cents); at Aa3 it is what free cover would give (1.871). Between the ends, equity moves in proportion to the default spread.
- Results: Saudi-grade credit is worth 0.215 cents before a fee (`CR_SUPPORT`) and 0.090 after it (`CR_SUPPORT_NET`). One notch costs 0.036 cents on average (`CR_PER_NOTCH`). A downgrade to Ba1 would add 0.042 cents (`CR_DOWNGRADE`).

## 15. Drivers

Najran's bid re-priced for what has moved between its October 2025 award and December 2026, one driver at a time, from its own return (0.99%) and the 2025 disclosed cost:

| Step | Change (cents) | Tariff (cents) |
|---|---|---|
| Najran as bid | | 1.097 |
| Module price: OPIS, USD 0.089 to 0.109/W, USD 26/kWac | +0.039 | 1.136 |
| Extra module freight since the war (USD 23/kWac) | +0.035 | 1.171 |
| Long rates: US 10-year, October 2025 to December 2026, +0.93 points, weighted by gearing and tax | +0.095 | 1.267 |
| Round 7 sun, MW-weighted | +0.029 | 1.295 (`DRV_R8_NOW`) |

The module step uses one index at both dates, but the benchmark's module class changed from above 600 W to below 655 W in between, so part of the step may be a change of product. InfoLink points the same way (a memo row).

The Oman bridge starts from the same GW-scale, 25-year tender at 2025 cost and the December 2025 swap (1.935 cents) and ends at 2.193 (`DRV_OMN_NOW`). A check confirms it ends on today's cost of debt. It is above case 3 because it carries the war freight, which the cases leave out. The Hormuz rows change only the freight premium: 1.256 cents with open shipping, 1.295 with partial disruption, 1.316 with the strait closed for the whole build.

The bridge is cumulative: each row keeps every change above it and adds one more, so the steps sum to the end value. The order is fixed, so each step's size depends on the steps before it.

## 16. Roadmap

A dated list of tender, regulation, credit, grid, storage and trade events. Event text carries no numbers; each quantity links to an input (`value_id`). The `ASOF` row (31 December 2026) is the analysis cut-off. Column H turns each date into a month index, the same index the Value_chain timeline uses.

The grid block recomputes Nama PWP's 8.8% peak growth from the 2025 and 2032 peaks (8.75%). Solar is 33% of national demand in 2031: 30.1 of 92.1 TWh, main grid plus Dhofar, because the plan's solar line covers the whole country. At the Omani yield that output needs about 10.0 GW of solar, 73% of the main grid's 2031 peak, so midday surplus and curtailment become real without storage or export. The GCCIA link's 1,200 MW is 9% of that peak.

## 17. Trade

- Deals: financial close, COD, months from award to close, debt per kWac, EPC and lenders, from public closes. Debt is shown only where it is disclosed for one project. A check confirms no close precedes its award.
- Oil: the oil Saudi solar frees is worth USD 5.0bn a year at the base Brent (equal to `Impact`), 5.7bn at November's average and 7.5bn at the April peak. It equals 6% of the oil that bypass routes moved during the closure.
- Gas: Oman's 2031 solar frees 211 million MMBtu, 34% of 2025 LNG exports (`TR_LNG_SHARE`). That gas is worth USD 1.14bn a year at the price Omani industry pays, 1.62bn at the oil-linked netback and 3.86bn at JKM on 18 December 2026 (USD 20.8). The LNG values need liquefaction capacity Oman does not have spare: it exported 11.9 Mt in 2025 from plants rated at 10.4.
- Nama PWP paid 4.34 cents/kWh on average for MIS power in 2025 (`NAMA_AVG_C`). That average includes capacity and night supply, so it is not a like-for-like rival to a solar tariff.
- Hydrom's awarded hydrogen projects need 34.8 GW of renewables, 2.5 times Oman's 2031 peak.
- The GCCIA link at an assumed 50% load factor would carry 5.3 TWh a year; at the LNG-netback fuel cost that is a ceiling of USD 284m, since no export market or price for the power exists yet.
- The routes block holds the map's shipping and power routes with links to their capacities.

## 18. Backtest

The only place the model meets a filed result.

**Ibri II's implied price.** Its owner's audited 2025 revenue (SAR 135.8m) over the energy Nama PWP bought (1,579 GWh) is 2.29 cents. This is an implied price, not the contract tariff. ACWA Power reports the plant as an operating lease, so no principal is netted off, but the revenue may be straight-lined and may include small non-energy items.

**The model against it.** At Ibri II's own cost (USD 844/kWac), output, O&M and filed cost of debt (5.6%), commercial returns need 3.69 cents over the 15-year contract, or 2.99 over 30 years. The implied price is 38% and 23% below. So Oman already paid well under commercial cost once, and the hurdle-based cases on `Oman` are what bidders should need, not what they will bid.

**Returns side by side** (unlevered, after tax):

| Plant | Contract only | Extended to 30 years | US 10-year in the award year |
|---|---|---|---|
| Ibri II (2019) | −1.1% over 15 years | 3.2% | 2.1% |
| Najran (2025) | 1.0% over 25 years | 1.8% | 4.1% |

Over the contract alone, both sit about 3 points under the US 10-year Treasury of their award date. Over 30 years Ibri II is 1.1 points above it and Najran 2.2 points below. The 30-year life is not arbitrary: the owner's yearly depreciation implies 30 to 32 years, about twice the contract. Nobody has promised a price after the contract. In 2025 operating profit covered interest plus debt repaid only 1.08 times.

**Round 6 from Round 5.** The Round 7 method applied one round earlier: Round 5's average return (1.6%), each Round 6 site's sun, and the cost known then. It overshoots the MW-weighted result by 7%, with an average site error of 9% and a worst miss of 18% (Najran). With the 2025 cost, known only later, it undershoots by 4%, with an average site error of 10%.

**Does design still matter at thin returns?** At Ibri II's 30-year return the next Omani plant prices at 1.88 cents at 500 MW and 1.38 at GW scale. Raising that return with the Treasury since 2019 gives 2.32 and 1.79. Scale is worth about 0.5 cents either way.

## 19. Supply_chain

Twelve steps from polysilicon to grid, with plant, owner, GW a year, status, date and share of what Najran needs at commercial returns. Each cost line on `Value_chain` appears once, and a check confirms the shares sum to 100%. Announced plants are counted apart from operating ones: the Gulf makes polysilicon (up to 40 GW a year at Sohar, still ramping up) and trackers (23 GW a year in Jeddah) today, while wafers (20 GW), cells and modules (16 GW) are announced with no start found. No inverter plant was found.

## 20. System

Delivered cost is tariff / (1 − curtailment), since the buyer pays for output it cannot use. The table runs from 0 to 40% beside gas fuel, the spot price, industrial gas and LNG. Today's terms are already dearer than gas fuel at zero curtailment. With scale and tenor solar stays cheaper than gas fuel up to 20% curtailment and cheaper than the 2025 spot price up to 14%. No curtailment forecast is made, because Nama PWP publishes none and no hourly load data was found.

Solar saves fuel in daylight; it does not replace the gas plant needed at night. IRENA puts round-the-clock solar with storage at 5.4 to 8.2 cents in the best regions, at least twice the gas fuel cost. Dubai's MBR Phase 7 bid 2.485 cents for solar with six-hour batteries, which shifts evening supply but is not firm.

## 21. Uncertainty

`src/nrep/simulate.py` draws every ranged input 10,000 times from a triangular distribution over its low, base and high, with a fixed seed, and runs each draw through the functions in `lcoe.py`. It writes `data/uncertainty.csv`, which the tab loads. Column C is the live base value; a check fails if the simulation was run on older inputs. Rerun with `make simulate` after any input change.

| Headline | Base | P10 | P50 | P90 |
|---|---|---|---|---|
| Najran's return over its contract | 1.0% | −0.4% | 0.6% | 1.5% |
| Ibri II over 15 years | −1.1% | −1.1% | −0.8% | −0.4% |
| Ibri II over 30 years | 3.2% | 3.0% | 3.4% | 3.8% |
| Oman today (cents) | 2.75 | 2.67 | 2.92 | 3.25 |
| Oman with scale and tenor | 2.09 | 2.01 | 2.21 | 2.45 |
| Scale and tenor, if large plants save nothing on O&M | 2.46 | 2.32 | 2.52 | 2.76 |
| Scale and tenor with credit cover, net of its fee | 2.00 | 1.93 | 2.12 | 2.36 |
| Gas fuel cost | 2.61 | 2.60 | 2.69 | 2.82 |
| Gas less Oman today | −0.14 | −0.57 | −0.22 | +0.05 |
| Gas less Oman with scale and tenor | +0.53 | +0.24 | +0.49 | +0.72 |
| Saving from scale and tenor (USD m a year) | 151 | 89 | 158 | 237 |
| Oil freed by the installed Saudi fleet (kb/d) | 167 | 136 | 164 | 188 |

Oman today beats gas fuel in 15% of draws; with scale and tenor, in 99.5%. The 99.5% draws large-plant O&M between USD 6 and 12; if O&M stays at the 500 MW level the share is 81% (`UNC_MARGIN3_OM`). Najran's return never reaches its award-date cost of debt.

- Inputs are drawn independently. Module prices move Omani and Saudi capex together, so the saving's true range is probably narrower than shown.
- Contract length and lot size are choices, not uncertainties, so they are not drawn.
- The low and high corners set every input to the end that lowers, or raises, that output at once. They are limits, not forecasts.
- Medians sit away from the base because several ranges are lopsided, Omani capex most of all (520 to 770 around 570).

The live tornado below shows Omani capex as the largest single swing: 2.57 to 3.48 cents on today's terms. Solar on today's terms only matches gas fuel at USD 532/kWac (`OMN_PARITY_CAPEX1`); with scale and tenor it still does at USD 676.

## 22. Plans

Three tables of government plans, read from `data/targets.csv`, `data/oman_energy_mix.csv` and `data/oman_bst_2026.csv`.

- **Targets** (`TARGETS`): 36 Saudi and Omani targets with the latest actual. Pace needed = (target - actual) / years left; pace achieved = (actual - base) / years between them. Each row says whether its figures come from the document or the press.
- **Energy mix** (`OMN_MIX`): Nama PWP's planned TWh by source. It prints a 30% renewables share for 2030, but that leaves out round-the-clock solar, wind and battery projects. With them the same figures give 44%. The 2028 and 2029 shares already include them.
- **Bulk tariff** (`OMN_BST`): the 2026 price distributors pay, by month and time band. Its shape follows marginal cost but its level is scaled to recover costs, so do not compare it directly with a solar tariff.

## 23. Checks

Thirty-three tests, all of which must show TRUE. Rows 5 to 19: engine and cash-flow parity, sensitivity base equals the engine, both bridges reconcile and sum, the PF debt is repaid and respects its covenants, every analysed tariff is present, the value-chain stack sums to the required tariff, there are no error values on the engine, impact, value-chain and changes tabs, and the forecast formula reproduces Najran's tariff. Row 20 stays blank because the deck counts checks from row 5 down to the first blank cell in column A. Rows 21 and 22 hold the combined result (`ALL_CHECKS`) and the count (`N_CHECKS`); `Cover` shows the combined result.

| Row | Test |
|---|---|
| 24 | The credit ladder at Aa3 equals Oman case 4 with free cover, and at Baa3 case 3 |
| 25 | The ladder at Baa3 uses `KD_OMN` and `KE_OMN` |
| 26 | The ladder tariff rises at every notch |
| 27 | The drivers bridge starts at Najran's awarded tariff |
| 28 | Oman's drivers bridge ends on today's cost of debt |
| 29 | The partial-disruption Hormuz case equals the bridge end |
| 30 | Trade's oil value at the base Brent equals `Impact`, for both fleets |
| 31 | Every risk has at least one party that carries it, in each market |
| 32 | Oman's peak growth recomputes within 0.1 point of the reported rate |
| 33 | No financial close precedes its award |
| 34 | The liquids share falls as the Saudi fleet grows, and oil freed stays under the daylight ceiling |
| 35 | Najran's contract return on `Backtest` equals the Engine's |
| 36 | Delivered cost meets gas fuel exactly at the break-even curtailment |
| 37 | Supply-chain shares cover Najran's whole cost once |
| 38 | The simulation's base values equal the live ones |
| 39 | Every simulated P10 to P90 range lies inside its corners |
| 40 | Oman's moves add up to the whole step, in cents and in dollars |
| 41 | No error values on `Forecast` and the tabs from `Credit` onwards |

## 24. Known limits

- The Omani back-test is one plant, awarded in 2019. Its price is implied from accounts, and its O&M may include fees paid to the sponsor's own company.
- The fall in O&M from USD 17 to 8 at GW scale rests on two plants in two countries. It is two thirds of the scale step.
- Al Sadawi is about 440 km out of place in `data/tracker.csv`, so its yield belongs to another place. It feeds the average Saudi yield behind the oil figures. The nearest grid point to the true site gives 2,380 kWh/kWp against the 2,390 used, so the effect is small. The PVGIS service is offline until 4 January 2027; the fix follows in v1.1.1.
- Saudi yields rest on planned output, not meter readings. Omani yields rest on one full year from each of two plants, one of them probably not clean.
- No merchant tail after the PPA in the engine. `Backtest` shows what 30 years would add.
- Disclosed "total investment cost" may include development fees and EPC margins paid to sponsor affiliates. If so, the true build cost is lower, and part of the return sits outside the project company.
- Tax is a single blended rate. The real mix of 20% corporate tax and 2.5% Zakat depends on each consortium's ownership.
- Debt margin and equity hurdle are assumptions with ranges, not observed terms.
- The guarantee fee is a portfolio average, not a quote for Oman, and Oman's eligibility for that cover was not checked.
- The liquids share (80% for the first plant) and the daylight share (45%) are assumed. A saved barrel is valued at export prices, which depends on room at Yanbu.
- PPA clause text is not public, so the risk matrix follows typical Gulf IPP practice and rating reports, not the contracts.
- No curtailment forecast, no hourly load, and no firm capacity value.
