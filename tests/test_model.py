"""The workbook must be what build_model writes, and its recalculated numbers must match lcoe.py."""

import csv
import itertools
import re
from pathlib import Path
from statistics import mean

import pytest
from openpyxl import load_workbook

from nrep import build_model
from nrep.lcoe import implied_capex, irr, lcoe, project_cash_flows, project_finance, real_from_flat
from nrep.simulate import HEADER, simulate

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "model" / "NREP_Tariff_LCOE_Model.xlsx"
A = {r["id"]: float(r["value"]) for r in csv.DictReader((ROOT / "data" / "assumptions.csv").read_text().splitlines())}
PVGIS = {p: float(r["yield_kwh_kwp_yr"]) for r in csv.DictReader((ROOT / "data" / "yield.csv").read_text().splitlines())
         for p in r["projects"].split(";")}
MW = {r["id"]: float(r["mw_ac"]) for r in csv.DictReader((ROOT / "data" / "tracker.csv").read_text().splitlines())}
factor = lambda plant, gwh: gwh * 1e3 / MW[plant] / PVGIS[plant]
CAL = mean([factor("SAKAKA", A["SAKAKA_GWH"])] + [factor(p, A[f"PLAN_GWH_{p}"]) for p in (
    "SUDAIR", "ARRASS1", "SHUAIBAH1", "JEDDAH", "RABIGH1", "QURAYYAT")])
OMN_CAL = mean(factor(p, A[f"{p}_GWH_2025"]) for p in ("IBRI2", "MANAH2"))
KD = A["BASE_RATE"] + A["MARGIN"]  # priced today: Oman and the next tenders
KD_AWARD = A["SWAP10_DEC25"] + A["MARGIN"]  # award date: Najran and the other bids already made
WACC = A["GEAR_WACC"] * KD_AWARD * (1 - A["TAX_KSA"]) + (1 - A["GEAR_WACC"]) * A["EQ_HURDLE"]
KSA = {"opex": A["OPEX"], "years": 25, "degr": A["DEGR"], "opex_esc": A["OPEX_ESC"], "tax": A["TAX_KSA"],
       "dep_years": 25}
NAJRAN_T, NAJRAN_E = 0.0109682, PVGIS["NAJRAN"] * CAL
CAPEX_2025 = mean(float(r["total_cost"]) / (A["FX_SAR"] if r["currency"] == "SAR m" else 1) * 1000 / float(r["mw_ac"])
                  for r in csv.DictReader((ROOT / "data" / "capex_evidence.csv").read_text().splitlines())
                  if r["country"] == "KSA" and r["vintage"] == "2025")


@pytest.fixture(scope="module")
def values():
    wb = load_workbook(MODEL, data_only=True)
    if wb["Cover"]["C6"].value is None:
        pytest.skip("model has no cached values; run `make model`")
    return wb


def norm(f):
    return re.sub(r"[\s']", "", f)


def test_committed_model_matches_build(tmp_path):
    fresh = load_workbook(build_model.build(tmp_path / "m.xlsx"))
    shipped = load_workbook(MODEL)
    for ws in fresh.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    assert norm(shipped[ws.title][c.coordinate].value) == norm(c.value), (ws.title, c.coordinate)


def test_excel_accepts_every_defined_name():
    """Excel rejects the whole file if one name can be read as a cell (AB12) or a row or column (R7_X). LibreOffice does not mind."""
    names = load_workbook(MODEL).defined_names
    assert not [n for n in names if re.match(r"(?i)[rc]\d|[rc]{1,2}$|[a-z]{1,3}\d+$", n)]


def test_no_hardcoded_numbers_in_calc_tabs():
    allowed = {"0", "0.01", "0.00001", "1", "2", "3", "4", "6", "8", "10", "12", "100", "365", "1000", "8760", "1000000", "2024", "2025",
               "0.000001", "0.001"}
    wb = load_workbook(MODEL)
    for name in ("Engine", "Engine_CF", "PF_Model", "Bridge", "Oman", "Capex", "Checks", "Impact", "Value_chain",
                 "Changes", "Forecast", "Credit", "Drivers", "Roadmap", "Trade", "Backtest", "System", "Supply_chain"):  # Uncertainty holds simulated inputs
        for row in wb[name].iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    body = re.sub(r"\$?[A-Z]{1,3}\$?\d+|[A-Za-z_]+\d*", "", c.value)
                    for lit in re.findall(r"\d+\.?\d*", body):
                        assert lit in allowed, (name, c.coordinate, c.value)


def test_all_checks_pass(values):
    assert named(values, "ALL_CHECKS").value is True


def test_najran_outputs_match_reference(values):
    cover = values["Cover"]
    assert cover["C6"].value == pytest.approx(1.09682)
    assert cover["C7"].value == pytest.approx(100 * real_from_flat(NAJRAN_T, WACC, A["US_CPI"], 25, A["DEGR"]))
    assert cover["C8"].value == pytest.approx(WACC)
    assert cover["C9"].value == pytest.approx(implied_capex(NAJRAN_T, NAJRAN_E, rate=WACC, **KSA))
    assert cover["C10"].value == pytest.approx(CAPEX_2025)
    flows = project_cash_flows(NAJRAN_T, CAPEX_2025, NAJRAN_E, **KSA)
    assert cover["C11"].value == pytest.approx(irr(flows), abs=1e-7)


def test_pf_equity_irr_matches_reference(values):
    pf = project_finance(NAJRAN_T, CAPEX_2025, NAJRAN_E, debt_rate=KD_AWARD, tenor=int(A["TENOR"]),
                         dscr=A["DSCR"], gear_max=A["GEAR_MAX"], **KSA)
    assert values["Cover"]["C12"].value == pytest.approx(pf["equity_irr"], abs=1e-7)


def oman_commercial():
    kd = KD + A["DS_OMN"] - A["DS_KSA"]
    ke = A["EQ_HURDLE"] + A["CRP_OMN"] - A["CRP_KSA"]
    w = A["GEAR_WACC"] * kd * (1 - A["TAX_OMN"]) + (1 - A["GEAR_WACC"]) * ke
    n = int(A["OMN_PPA"])
    return lcoe(A["OMN_CAPEX"], PVGIS["IBRI3"] * OMN_CAL, A["OMN_OPEX"], w, n, A["DEGR"], A["OPEX_ESC"], A["TAX_OMN"], n)


def test_oman_commercial_tariff_matches_reference(values):
    assert values["Cover"]["C14"].value == pytest.approx(100 * oman_commercial())


def test_oman_breakeven_gas_price(values):
    # USc/kWh x 10 = USD/MWh; / MMBtu per MWh = USD/MMBtu
    assert values["Cover"]["C20"].value == pytest.approx(100 * oman_commercial() * 10 / A["OMN_HR"])


def test_round7_forecast_matches_reference(values):
    tracker = list(csv.DictReader((ROOT / "data" / "tracker.csv").read_text().splitlines()))
    r6 = [t for t in tracker if t["round"] == "R6" and t["in_analysis"] == "Y"]
    accepted = {t["id"]: irr(project_cash_flows(float(t["tariff_usc"]) / 100, CAPEX_2025, PVGIS[t["id"]] * CAL, **KSA))
                for t in r6}
    mw = {t["id"]: float(t["mw_ac"]) for t in r6}
    rates = {"Low": accepted["NAJRAN"], "Mid": sum(mw[k] * v for k, v in accepted.items()) / sum(mw.values()),
             "High": max(accepted.values())}
    got = {(r[0], r[4]): r[13] for r in values["Forecast"].iter_rows(min_row=10, values_only=True) if r[0] and r[4]}
    sites = [t["id"] for t in tracker if t["round"] == "R7" and t["id"] in PVGIS]
    assert len(sites) == 4
    for sid in sites:
        for case, rate in rates.items():
            ref = lcoe(CAPEX_2025, PVGIS[sid] * CAL, rate=rate, **KSA)
            assert got[(sid, case)] == pytest.approx(100 * ref, abs=1e-5), (sid, case)
    assert got[("NAJRAN", "Najran")] == pytest.approx(100 * NAJRAN_T, abs=1e-6)


def test_impact_matches_reference(values):
    tracker = list(csv.DictReader((ROOT / "data" / "tracker.csv").read_text().splitlines()))
    e_ksa = [PVGIS[t["id"]] * CAL for t in tracker
             if t["in_analysis"] == "Y" and t["country"] == "KSA" and t["id"] in PVGIS]
    twh = A["KSA_SOLAR_INSTALLED"] * (sum(e_ksa) / len(e_ksa)) / 1000
    # Independent of the closed form: add the fleet in small steps, each meeting the oil still burned in daylight.
    per_twh = A["HR_OIL"] / A["BBL_MMBTU"] * 1000 / 365
    pool = (A["KSA_OIL_BURN_2025"] + A["KSA_RE_TWH_2025"] * per_twh * A["LIQ_SHARE"]) * A["DAY_SHARE"]
    kbd, n = 0.0, 100_000
    for _ in range(n):
        kbd += twh / n * per_twh * A["LIQ_SHARE"] * (1 - kbd / pool)
    assert named(values, "IMP_OP_KBD").value == pytest.approx(kbd, rel=1e-4)


def test_cost_before_financing_matches_reference(values):
    n, d, g = 25, A["DEGR"], A["OPEX_ESC"]
    energy = NAJRAN_E * (1 - (1 - d) ** n) / d
    om = A["OPEX"] * ((1 + g) ** n - 1) / g
    assert values["Cover"]["C19"].value == pytest.approx(100 * (A["CAPEX"] + om) / energy)


def named(wb, name):
    sheet, ref = wb.defined_names[name].attr_text.replace("$", "").replace("'", "").split("!")
    return wb[sheet][ref]


def test_credit_ladder_matches_reference(values):
    # Oman case 3 (2025-26 capex, 25-yr PPA, Ibri sun) re-priced at each rating's default spread.
    spreads = [A["DS_KSA"], A["DS_A1"], A["DS_A2"], A["DS_A3"], A["DS_BAA1"], A["DS_BAA2"], A["DS_OMN"], A["DS_BA1"]]
    ratio = (A["CRP_OMN"] - A["CRP_KSA"]) / (A["DS_OMN"] - A["DS_KSA"])
    rows = named(values, "CR_LADDER")
    assert len(rows) == len(spreads)
    for row, ds in zip(rows, spreads):
        kd, ke = KD + ds - A["DS_KSA"], A["EQ_HURDLE"] + (ds - A["DS_KSA"]) * ratio
        w = A["GEAR_WACC"] * kd * (1 - A["TAX_OMN"]) + (1 - A["GEAR_WACC"]) * ke
        ref = lcoe(A["CAPEX"], PVGIS["IBRI3"] * OMN_CAL, A["OPEX"], w, 25, A["DEGR"], A["OPEX_ESC"], A["TAX_OMN"], 25)
        assert row[16].value == pytest.approx(100 * ref, rel=1e-9), row[0].value
    assert rows[6][6].value == pytest.approx(KD + A["DS_OMN"] - A["DS_KSA"])


def test_drivers_bridge_end_matches_reference(values):
    tracker = list(csv.DictReader((ROOT / "data" / "tracker.csv").read_text().splitlines()))
    r7 = [t for t in tracker if t["round"] == "R7" and t["id"] in PVGIS]
    e_r7 = sum(float(t["mw_ac"]) * PVGIS[t["id"]] * CAL for t in r7) / sum(float(t["mw_ac"]) for t in r7)
    rate = irr(project_cash_flows(NAJRAN_T, CAPEX_2025, NAJRAN_E, **KSA))
    rate += (A["UST10_DEC26"] - A["UST10_OCT25"]) * (A["GEAR_WACC"] * (1 - A["TAX_KSA"]) + 1 - A["GEAR_WACC"])
    capex = CAPEX_2025 + (A["MODULE_PRICE"] - A["MOD_OCT25_OPIS"]) * 1000 * A["DCAC"] + A["WAR_RISK"]
    assert named(values, "DRV_R8_NOW").value == pytest.approx(100 * lcoe(capex, e_r7, rate=rate, **KSA), abs=1e-7)


def test_nama_cost_and_lng_share_match_reference(values):
    assert named(values, "NAMA_AVG_C").value == pytest.approx(100 * A["NAMA_COST_OMR_M"] / A["FX_OMR"] / A["NAMA_GWH_2025"])
    share = A["OMN_SOLAR_TWH_2031"] * A["OMN_HR"] * A["GAS_HHV"] / (A["OMN_LNG_MT_2025"] * A["MMBTU_PER_T_LNG"])
    assert named(values, "TR_LNG_SHARE").value == pytest.approx(share)


def test_oman_moves_match_reference_and_skip_contracted_solar(values):
    e = PVGIS["IBRI3"] * OMN_CAL
    spread, crp, fee = A["DS_OMN"] - A["DS_KSA"], A["CRP_OMN"] - A["CRP_KSA"], A["GUAR_FEE"]

    def tariff(capex, opex, years, debt_add, equity_add):
        w = A["GEAR_WACC"] * (KD + debt_add) * (1 - A["TAX_OMN"]) + (1 - A["GEAR_WACC"]) * (A["EQ_HURDLE"] + equity_add)
        return 100 * lcoe(capex, e, opex, w, years, A["DEGR"], A["OPEX_ESC"], A["TAX_OMN"], years)

    ref = [tariff(A["OMN_CAPEX"], A["OMN_OPEX"], 20, spread, crp), tariff(A["CAPEX"], A["OPEX"], 20, spread, crp),
           tariff(A["CAPEX"], A["OPEX"], 25, spread, crp), tariff(A["CAPEX"], A["OPEX"], 25, fee, fee)]
    assert [named(values, f"OMN_CASE{i}").value for i in (1, 2, 3, 4)] == pytest.approx(ref)
    prices = (A["MODULE_PRICE"] - A["MOD_OCT25_OPIS"]) * 1000 * A["DCAC"] + A["WAR_RISK"]
    tests = {"OMN_CASE3_OM": (A["CAPEX"], A["OMN_OPEX"], 25), "OMN_CASE1_OM": (A["OMN_CAPEX"], A["OPEX"], 20),
             "DRV_OMN1_NOW": (A["OMN_CAPEX"] + prices, A["OMN_OPEX"], 20),
             "DRV_OMN3_NOW_OM": (named(values, "CX_DISCLOSED_2025").value + prices, A["OMN_OPEX"], 25)}
    for name, inputs in tests.items():
        assert named(values, name).value == pytest.approx(tariff(*inputs, spread, crp)), name
    open_twh = A["OMN_SOLAR_TWH_2031"] - A["OMN_CONTRACTED_GW"] * e / 1000
    assert [r[2].value for r in named(values, "OMN_MOVES")][:3] == pytest.approx(
        [(a - b) * open_twh * 10 for a, b in itertools.pairwise(ref)])
    # At the break-even fee the cover saves nothing
    x = named(values, "CR_FEE_MAX").value
    assert tariff(A["CAPEX"], A["OPEX"], 25, x, x) == pytest.approx(ref[2])


def test_ibri2_back_test_matches_reference(values):
    price = A["IBRI2_REV_2025"] / A["FX_SAR"] / A["IBRI2_GWH_2025"]
    e, capex = A["IBRI2_GWH_2025"] * 1000 / MW["IBRI2"], A["IBRI2_COST_USDM"] * 1000 / MW["IBRI2"]
    assert named(values, "BT_REV_C").value == pytest.approx(100 * price)
    for name, years in (("BT_IRR_PPA", 15), ("BT_IRR_LIFE", int(A["IBRI2_LIFE"]))):
        flows = project_cash_flows(price, capex, e, A["OMN_OPEX"], years, A["DEGR"], A["OPEX_ESC"], A["TAX_OMN"], years)
        assert named(values, name).value == pytest.approx(irr(flows), abs=1e-7)
    life = {"degr": A["DEGR"], "opex_esc": A["OPEX_ESC"], "tax": A["TAX_OMN"], "years": 30}
    for name, capex_, opex in (("BT_THIN_500", "OMN_CAPEX", "OMN_OPEX"), ("BT_THIN_GW", "CAPEX", "OPEX")):
        ref = lcoe(A[capex_], PVGIS["IBRI3"] * OMN_CAL, A[opex], irr(flows), **life)
        assert named(values, name).value == pytest.approx(100 * ref, abs=1e-6)
    kd = A["IBRI2_FIN_2025"] / mean([A["IBRI2_DEBT_2024"], A["IBRI2_DEBT_2025"]])
    ke = A["EQ_HURDLE"] + A["CRP_OMN"] - A["CRP_KSA"]
    w = A["GEAR_WACC"] * kd * (1 - A["TAX_OMN"]) + (1 - A["GEAR_WACC"]) * ke
    ref = lcoe(capex, e, A["OMN_OPEX"], w, 15, A["DEGR"], A["OPEX_ESC"], A["TAX_OMN"], 15)
    assert named(values, "BT_MODEL_PPA").value == pytest.approx(100 * ref)
    # The two years of accounts bracket the O&M input
    om = [(A[f"IBRI2_REV_{y}"] - A[f"IBRI2_EBITDA_{y}"]) / A["FX_SAR"] * 1000 / MW["IBRI2"] for y in (2024, 2025)]
    assert om[0] < A["OMN_OPEX"] < om[1] and A["OMN_OPEX"] == pytest.approx(mean(om), abs=0.1)


def test_round6_back_test_matches_reference(values):
    tracker = list(csv.DictReader((ROOT / "data" / "tracker.csv").read_text().splitlines()))
    ev = [r for r in csv.DictReader((ROOT / "data" / "capex_evidence.csv").read_text().splitlines()) if r["country"] == "KSA"]
    cost = lambda r: float(r["total_cost"]) / (A["FX_SAR"] if r["currency"] == "SAR m" else 1) * 1000 / float(r["mw_ac"])
    own, avg24 = {r["id"]: cost(r) for r in ev}, mean(cost(r) for r in ev if r["vintage"] == "2024")
    usc = lambda t: float(t["tariff_usc"]) if t["tariff_usc"] else float(t["tariff_halala"]) / A["FX_SAR"]
    r5 = [t for t in tracker if t["round"] == "R5" and t["in_analysis"] == "Y"]
    rate = sum(MW[t["id"]] * irr(project_cash_flows(usc(t) / 100, own.get(t["id"], avg24), PVGIS[t["id"]] * CAL, **KSA))
               for t in r5) / sum(MW[t["id"]] for t in r5)
    assert named(values, "BT_R5_RATE").value == pytest.approx(rate, abs=1e-7)
    r6 = [t for t in tracker if t["round"] == "R6" and t["in_analysis"] == "Y"]
    weigh = lambda f: sum(MW[t["id"]] * f(t) for t in r6) / sum(MW[t["id"]] for t in r6)
    predicted = weigh(lambda t: 100 * lcoe(avg24, PVGIS[t["id"]] * CAL, rate=rate, **KSA))
    assert named(values, "BT_R6_ERR").value == pytest.approx(predicted / weigh(usc) - 1, abs=1e-6)


def test_uncertainty_file_reproduces():
    fresh, _ = simulate()
    with (ROOT / "data" / "uncertainty.csv").open(newline="") as f:
        shipped = list(csv.reader(f))
    assert shipped == [HEADER, *fresh]


def test_oman_gas_parity_capex_matches_reference(values):
    kd, ke = KD + A["DS_OMN"] - A["DS_KSA"], A["EQ_HURDLE"] + A["CRP_OMN"] - A["CRP_KSA"]
    w = A["GEAR_WACC"] * kd * (1 - A["TAX_OMN"]) + (1 - A["GEAR_WACC"]) * ke
    ref = implied_capex(A["OMN_GAS"] * A["OMN_HR"] / 1000, PVGIS["IBRI3"] * OMN_CAL, A["OMN_OPEX"], w, 20, A["DEGR"],
                        A["OPEX_ESC"], A["TAX_OMN"], 20)
    assert named(values, "OMN_PARITY_CAPEX1").value == pytest.approx(ref)


def test_curtailment_curve_matches_reference(values):
    c1, gas = 100 * oman_commercial(), A["OMN_GAS"] * A["OMN_HR"] / 10
    c3 = named(values, "OMN_CASE3").value  # held to lcoe.py by the moves test
    rows = named(values, "SYS_CURVE")
    assert [r[0].value for r in rows] == pytest.approx([0.05 * i for i in range(9)])
    for r in rows:
        # Paying for all output but using a share is the same as a plant with that share of the energy
        assert (r[1].value, r[2].value) == pytest.approx((c1 / (1 - r[0].value), c3 / (1 - r[0].value)))
    assert named(values, "SYS_BREAKEVEN")[0][1].value == pytest.approx(max(0, 1 - c1 / gas))
    assert named(values, "SYS_BE_GAS3").value == pytest.approx(1 - c3 / gas)
    assert named(values, "OMN_SPOT").value == pytest.approx(A["OMN_SMP_2025"] / A["FX_OMR"] / 10)


def test_frozen_forecasts_match_their_stored_inputs():
    # Each row carries the energy, cost and returns it was made with, so it can be checked after the live inputs move on.
    for f in csv.DictReader((ROOT / "data" / "forecasts.csv").read_text().splitlines()):
        if f["round"] in ("R7", "R8") and f["low"]:
            for case in ("low", "mid", "high"):
                ref = lcoe(float(f["capex"]), float(f["energy"]), rate=float(f[f"ret_{case}"]), **KSA)
                assert float(f[case]) == pytest.approx(100 * ref, abs=2e-5), (f["site"], case)
        if f["site"] == "ALKAMIL2":  # low and mid over a 30-year life, high over the 20-year contract
            for case, years in (("low", 30), ("mid", 30), ("high", 20)):
                ref = lcoe(float(f["capex"]), float(f["energy"]), A["OPEX"], float(f[f"ret_{case}"]), years, A["DEGR"],
                           A["OPEX_ESC"], A["TAX_OMN"], years)
                assert float(f[case]) == pytest.approx(100 * ref, abs=2e-5), case


def test_yield_factors_sit_in_their_stated_ranges(values):
    for name, ref, rng in (("YIELD_CAL", CAL, "YIELD_CAL_RANGE"), ("OMN_YIELD_CAL", OMN_CAL, "OMN_YIELD_RANGE")):
        assert named(values, name).value == pytest.approx(ref)
        assert A[rng] == pytest.approx(ref, abs=5e-4)  # the range row quotes the same point value


def test_model_guide_quotes_the_workbook(values):
    guide = (ROOT / "docs" / "model-guide.md").read_text(encoding="utf-8")
    v = lambda n: named(values, n).value
    moves = named(values, "OMN_MOVES")
    for text in (f"| 1. As today: 500 MW, 20-year PPA, Oman risk | {v('OMN_CASE1'):.3f} |",
                 f"| 2. Plus GW-scale tenders | {v('OMN_CASE2'):.3f} | {moves[0][1].value:.3f} | {moves[0][2].value:.0f} |",
                 f"| 3. Plus 25-year PPAs | {v('OMN_CASE3'):.3f} | {moves[1][1].value:.3f} | {moves[1][2].value:.0f} |",
                 f"net of its fee | {v('OMN_CASE4'):.3f} | {moves[2][1].value:.3f} | {moves[2][2].value:.0f} |",
                 f"is {v('BT_REV_C'):.2f} cents. This is an implied price", f"USD {v('IMPL_NAJRAN'):.0f}/kWac",
                 f"{v('IRR_NAJRAN'):.2%} after tax", f"{v('DRV_R8_NOW'):.3f} (`DRV_R8_NOW`)", f"{v('IMP_OP_KBD'):.0f} kb/d for the installed fleet",
                 f"beats gas fuel in {named(values, 'UNC_MARGIN1')[0][6].value:.0%} of draws",
                 f"in {named(values, 'UNC_MARGIN3')[0][6].value:.1%}", f"USD {v('OMN_PARITY_CAPEX1'):.0f}/kWac",
                 f"the share is {named(values, 'UNC_MARGIN3_OM')[0][6].value:.0%} (",
                 *(f"| {v(n):.3f} | `{n}` |" for n in ("OMN_CASE3_OM", "OMN_CASE1_OM", "DRV_OMN1_NOW", "DRV_OMN3_NOW_OM"))):
        assert text in guide, text


def test_readme_quotes_the_workbook(values):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    v = lambda n: named(values, n).value
    unc = lambda n: [c.value for c in named(values, f"UNC_{n}")[0]]
    count = lambda f: len(list(csv.DictReader((ROOT / "data" / f).read_text(encoding="utf-8").splitlines())))
    for text in (f"| {v('IRR_NAJRAN'):.1%} a year before leverage, against an assumed {v('KD_KSA_AWARD'):.1%} cost",
                 f"| {v('VC_PRE_FIN'):.2f} ¢/kWh, so the bid leaves {v('VC_LEFT'):.2f} ¢", f"| {v('BT_REV_C'):.2f} ¢ and {v('BT_MODEL_PPA'):.2f} ¢ |",
                 f"| {v('BT_IRR_PPA'):.1%} and {v('BT_IRR_LIFE'):.1%} |".replace("-", "−"),
                 f"| {v('OMN_CASE1'):.2f} ¢ (P10 to P90: {unc('OMN_CASE1')[1]:.2f} to {unc('OMN_CASE1')[3]:.2f}) |",
                 f"| {v('OMN_CASE3'):.2f} ¢ ({unc('OMN_CASE3')[1]:.2f} to {unc('OMN_CASE3')[3]:.2f}) |",
                 f"| {v('OMN_CASE3_OM'):.2f} ¢; {v('DRV_OMN3_NOW_OM'):.2f} ¢ at today's", f"| {v('OMN_AVOIDED_GAS'):.2f} ¢ ({unc('GAS')[1]:.2f} to {unc('GAS')[3]:.2f}) |",
                 f"| {unc('MARGIN1')[6]:.0%} today, {unc('MARGIN3')[6]:.1%} with the design, {unc('MARGIN3_OM')[6]:.0%} if",
                 f"USD {unc('SAVE_DESIGN')[0]:.0f}m a year by 2031 (P10 to P90: {unc('SAVE_DESIGN')[1]:.0f} to {unc('SAVE_DESIGN')[3]:.0f})",
                 f"| {v('DRV_R8_NOW'):.2f} ¢ (", f"| {v('IMP_OP_KBD'):.0f} kb/d ({unc('KBD')[1]:.0f} to {unc('KBD')[3]:.0f}), worth USD {v('IMP_OP_VALUE'):.1f}bn",
                 f"{len(values.sheetnames)} tabs, {v('N_CHECKS')} checks]", f"| {count('assumptions.csv')} inputs", f"| {count('sources.csv')} sources",
                 f"| {count('tracker.csv')} rows"):
        assert text in readme, text


def test_check_count(values):
    assert named(values, "N_CHECKS").value == 33
