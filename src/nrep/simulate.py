"""Uncertainty ranges for the headlines: seeded triangular draws over each input's low, base and high.

Inputs are drawn independently. Design choices (PPA length, lot size) and published facts are not drawn. The corners set
every input at once to the end that lowers, or raises, that output. Writes data/uncertainty.csv, which the workbook loads.
"""

import csv
from math import exp
from pathlib import Path
from statistics import mean

import numpy as np

from nrep.lcoe import irr, lcoe, project_cash_flows

DATA = Path(__file__).resolve().parents[2] / "data"
SEED, DRAWS = 20261231, 10_000

# id, label, unit, the live workbook formula it must equal, whether the share of draws above zero means something
OUTPUTS = [
    ("NAJ_IRR", "Najran's return over its contract", "share", "IRR_NAJRAN", True),
    ("NAJ_SPREAD", "Najran's return less the award-date cost of debt", "share", "IRR_NAJRAN-KD_KSA_AWARD", True),
    ("BT_IRR_PPA", "Ibri II's return over its 15-year contract", "share", "BT_IRR_PPA", True),
    ("BT_IRR_LIFE", "Ibri II's return if it runs 30 years", "share", "BT_IRR_LIFE", True),
    ("OMN_CASE1", "Oman today, commercial returns", "USc/kWh", "OMN_CASE1", False),
    ("OMN_CASE3", "Oman with GW-scale tenders and 25-yr PPAs", "USc/kWh", "OMN_CASE3", False),
    ("OMN_CASE4", "The same with credit cover, net of its fee", "USc/kWh", "OMN_CASE4", False),
    ("GAS", "Gas fuel cost, regulated price", "USc/kWh", "OMN_AVOIDED_GAS", False),
    ("MARGIN1", "Gas fuel cost less Oman today", "USc/kWh", "OMN_AVOIDED_GAS-OMN_CASE1", True),
    ("MARGIN3", "Gas fuel cost less Oman with scale and tenor", "USc/kWh", "OMN_AVOIDED_GAS-OMN_CASE3", True),
    ("CASE3_OM", "Oman with scale and tenor, if O&M stays at the 500 MW level", "USc/kWh", "OMN_CASE3_OM", False),
    ("MARGIN3_OM", "Gas fuel cost less that", "USc/kWh", "OMN_AVOIDED_GAS-OMN_CASE3_OM", True),
    ("SPOT3", "2025 spot price less Oman with scale and tenor", "USc/kWh", "OMN_SPOT-OMN_CASE3", True),
    ("SAVE_DESIGN", "Saving from scale and tenor on uncontracted 2031 solar", "USD m a year",
     "(OMN_CASE1-OMN_CASE3)*OMN_OPEN_TWH_2031*10", True),
    ("SAVE_CREDIT", "Saving from credit cover, net of its fee", "USD m a year", "CR_SUPPORT_NET_USDM", True),
    ("KBD", "Oil freed by the Saudi solar fleet now installed", "kb/d", "IMP_OP_KBD", False),
]


def rows(name):
    return list(csv.DictReader((DATA / name).read_text().splitlines()))


def load():
    """(low, base, high) for every input, and the PVGIS yields behind each site."""
    x = {r["id"]: tuple(float(r[k]) for k in ("low", "value", "high")) for r in rows("assumptions.csv")}
    base = lambda k: x[k][1]
    pv = {p: float(r["yield_kwh_kwp_yr"]) for r in rows("yield.csv") for p in r["projects"].split(";")}
    tracker = rows("tracker.csv")
    mw = {t["id"]: float(t["mw_ac"]) for t in tracker}
    factor = lambda p, gwh: gwh * 1000 / mw[p] / pv[p]
    plan = {k[9:]: base(k) for k in x if k.startswith("PLAN_GWH_") and k != "PLAN_GWH_SAAD1"} | {"SAKAKA": base("SAKAKA_GWH")}
    # The range rows quote the factor to three decimals; the draw centres on the exact value the workbook derives.
    for rng, exact in (("YIELD_CAL_RANGE", mean(factor(p, g) for p, g in plan.items())),
                       ("OMN_YIELD_RANGE", mean(factor(p, base(f"{p}_GWH_2025")) for p in ("IBRI2", "MANAH2")))):
        x[rng] = (x[rng][0], exact, x[rng][2])
    cost = [float(r["total_cost"]) / (base("FX_SAR") if r["currency"] == "SAR m" else 1) * 1000 / float(r["mw_ac"])
            for r in rows("capex_evidence.csv") if r["country"] == "KSA" and r["vintage"] == "2025"]
    x["COST_2025"] = (min(cost), mean(cost), max(cost))
    sites = {"najran": pv["NAJRAN"], "ibri": pv["IBRI3"], "tariff": next(float(t["tariff_usc"]) for t in tracker if t["id"] == "NAJRAN"),
             "ksa": mean(pv[t["id"]] for t in tracker if t["in_analysis"] == "Y" and t["country"] == "KSA" and t["id"] in pv)}
    return x, sites


def headlines(a, s):
    """Every output in OUTPUTS at one set of inputs `a`; the same chain as the workbook, through lcoe.py."""
    run = {"degr": a["DEGR"], "opex_esc": a["OPEX_ESC"]}
    ksa = {"opex": a["OPEX"], "years": 25, "tax": a["TAX_KSA"], "dep_years": 25, **run}
    naj = irr(project_cash_flows(s["tariff"] / 100, a["COST_2025"], s["najran"] * a["YIELD_CAL_RANGE"], **ksa))

    e = s["ibri"] * a["OMN_YIELD_RANGE"]
    kd, spread, crp = a["BASE_RATE"] + a["MARGIN"], a["DS_OMN"] - a["DS_KSA"], a["CRP_OMN"] - a["CRP_KSA"]

    def oman(capex, opex, years, debt_add, equity_add):
        w = a["GEAR_WACC"] * (kd + debt_add) * (1 - a["TAX_OMN"]) + (1 - a["GEAR_WACC"]) * (a["EQ_HURDLE"] + equity_add)
        return 100 * lcoe(capex, e, opex, w, years, tax=a["TAX_OMN"], **run)

    c1 = oman(a["OMN_CAPEX"], a["OMN_OPEX"], 20, spread, crp)
    c3 = oman(a["CAPEX"], a["OPEX"], 25, spread, crp)
    c4 = oman(a["CAPEX"], a["OPEX"], 25, a["GUAR_FEE"], a["GUAR_FEE"])
    c3_om = oman(a["CAPEX"], a["OMN_OPEX"], 25, spread, crp)
    gas, open_twh = a["OMN_GAS"] * a["OMN_HR"] / 10, a["OMN_SOLAR_TWH_2031"] - a["OMN_CONTRACTED_GW"] * e / 1000

    price = a["IBRI2_REV_2025"] / a["FX_SAR"] / a["IBRI2_GWH_2025"]
    ibri = lambda n: irr(project_cash_flows(price, a["IBRI2_COST_USDM"] * 2, a["IBRI2_GWH_2025"] * 2, a["OMN_OPEX"], n,
                                            tax=a["TAX_OMN"], **run))  # x 2: USD m and GWh on 500 MW to per kW
    per_twh = a["HR_OIL"] / a["BBL_MMBTU"] * 1000 / 365
    pool = (a["KSA_OIL_BURN_2025"] + a["KSA_RE_TWH_2025"] * per_twh * a["LIQ_SHARE"]) * a["DAY_SHARE"]
    full = a["KSA_SOLAR_INSTALLED"] * s["ksa"] * a["YIELD_CAL_RANGE"] / 1000 * per_twh
    return {"NAJ_IRR": naj, "NAJ_SPREAD": naj - a["SWAP10_DEC25"] - a["MARGIN"], "BT_IRR_PPA": ibri(15), "BT_IRR_LIFE": ibri(30),
            "OMN_CASE1": c1, "OMN_CASE3": c3, "OMN_CASE4": c4, "GAS": gas, "MARGIN1": gas - c1, "MARGIN3": gas - c3,
            "CASE3_OM": c3_om, "MARGIN3_OM": gas - c3_om,
            "SPOT3": a["OMN_SMP_2025"] / a["FX_OMR"] / 10 - c3, "SAVE_DESIGN": (c1 - c3) * open_twh * 10,
            "SAVE_CREDIT": (c3 - c4) * open_twh * 10, "KBD": pool * (1 - exp(-a["LIQ_SHARE"] * full / pool))}


def simulate(draws=DRAWS, seed=SEED):
    x, sites = load()
    base = {k: v[1] for k, v in x.items()}
    centre = headlines(base, sites)
    # Only inputs that have a range and move an output are drawn, in name order, so a new unrelated row changes nothing.
    moved = {k: [headlines({**base, k: x[k][end]}, sites) for end in (0, 2)] for k in sorted(x) if x[k][0] < x[k][2]
             and k not in ("PPA_YEARS", "OMN_PPA", "DEP_YEARS", "IBRI2_LIFE")}
    moved = {k: v for k, v in moved.items() if v != [centre, centre]}
    rng = np.random.default_rng(seed)
    cols = {k: rng.triangular(*x[k], size=draws).tolist() for k in moved}
    runs = [headlines({**base, **{k: c[i] for k, c in cols.items()}}, sites) for i in range(draws)]
    out = []
    for oid, label, unit, live, signed in OUTPUTS:
        v = np.array([r[oid] for r in runs])
        corner = [headlines({**base, **{k: x[k][0 if (lo[oid] < hi[oid]) == low else 2] for k, (lo, hi) in moved.items()
                                        if lo[oid] != hi[oid]}}, sites)[oid] for low in (True, False)]
        p10, p50, p90 = np.percentile(v, (10, 50, 90))
        out.append([oid, label, unit, live, *(f"{n:.6f}" for n in (centre[oid], p10, p50, p90, *corner)),
                    f"{np.mean(v > 0):.4f}" if signed else ""])
    return out, sorted(moved)


HEADER = ["id", "label", "unit", "live", "base", "p10", "p50", "p90", "corner_low", "corner_high", "share_above_zero"]

if __name__ == "__main__":
    out, drawn = simulate()
    with (DATA / "uncertainty.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerows([HEADER, *out])
    print(f"{DRAWS} draws over {len(drawn)} inputs: {', '.join(drawn)}")
