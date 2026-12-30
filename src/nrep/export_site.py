"""Export the recalculated workbook to JSON for the web case page, and copy the downloads next to it."""

import csv
import itertools
import json
import math
import shutil
from pathlib import Path

from nrep.build_deck import DECK, MODEL, ONEPAGER, Model

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
WEB = ROOT / "web" / "public"


def rows(name):
    return list(csv.DictReader((DATA / name).read_text().splitlines()))


def year(d):
    d = str(d)
    return int(d[:4]) + (int(d[5:7]) - 1) / 12 if len(d) > 4 else int(d) + 0.5


def r(x, n=6):
    return round(x, n) if isinstance(x, float) else x


def keyed(m, name, keys):
    return [dict(zip(keys, row)) for row in m.rows(name)]


def case(m):
    eng = m.table("Engine", 4)
    tr = m.table("Tracker", 4)
    najran = next(e for e in eng if e["ID"] == "NAJRAN")
    vcd = {k: v for k, v, _ in m.rows("VC_STACK")}
    wf = dict(m.rows("WATERFALL"))
    cases = [m[f"OMN_CASE{i}"] for i in range(1, 6)]
    scen = m.rows("OMN_CASES")
    twh31, open31 = m["OMN_SOLAR_TWH_2031"], m["OMN_OPEN_TWH_2031"]
    omn_pv = sorted((t for t in tr if t["Country"] == "Oman" and t["Tech"] in ("PV", "PV+BESS")), key=lambda t: str(t["Date"]))
    ppa = [int(t["PPA yrs"]) for t in omn_pv if t["PPA yrs"]]
    ratings = keyed(m, "CR_RATINGS", ("entity", "role", "agency", "rating", "outlook", "date", "sources"))
    moodys = {x["entity"]: x["rating"] for x in ratings if x["agency"] == "Moody's" and x["role"] == "Sovereign"}
    pif25 = [t["MWac"] / 1000 for t in tr if t["Track"] == "PIF" and str(t["Date"]).startswith(str(najran["Vintage"]))]
    pif_ppa = [t["PPA yrs"] for t in tr if t["Track"] == "PIF" and t["PPA yrs"]]
    road = keyed(m, "ROADMAP", ("id", "date", "country", "stream", "event", "value", "unit", "month", "status", "sources"))

    base = {"opex": m["OPEX"], "degr": m["DEGR"], "esc": m["OPEX_ESC"]}
    presets = [
        {"key": "najran", "label": "Najran at a commercial hurdle", **base, "capex": m["CAPEX"],
         "energy": najran["Energy kWh/kWac"], "tax": m["TAX_KSA"], "years": int(najran["PPA yrs"]),
         "dep": int(m["DEP_YEARS"]), "wacc": m["WACC_KSA_AWARD"], "expected": najran["Required tariff at base capex (USc)"]},
        {"key": "najran_bid", "label": "Najran at the return its bid implies", **base, "capex": m["CX_DISCLOSED_2025"],
         "energy": najran["Energy kWh/kWac"], "tax": m["TAX_KSA"], "years": int(najran["PPA yrs"]),
         "dep": int(m["DEP_YEARS"]), "wacc": m["IRR_NAJRAN"], "expected": m["T_NAJRAN"]},
    ]
    for key, label, s in (("oman_today", "Oman as today", scen[0]), ("oman_moves", "Oman with moves 1 to 3", scen[3])):
        presets.append({"key": key, "label": label, "capex": s[1], "energy": s[2], "opex": s[3], "degr": s[4],
                        "esc": s[5], "tax": s[9], "years": int(s[10]), "dep": int(s[11]), "wacc": s[12],
                        "expected": s[16]})

    moves = [("GW-scale, state-prepared sites", "Capex and O&M per kW; land and grid outside the bid", cases[0] - cases[1],
              f"Najran {najran['MWac'] / 1000:.1f} GW; PIF sites of {min(pif25):.0f}-{max(pif25):.0f} GW",
              f"{len(omn_pv)} projects of {min(t['MWac'] for t in omn_pv):.0f} MW each since {str(omn_pv[0]['Date'])[:4]}"),
             (f"{m['PPA_YEARS']:.0f}-year PPAs (or longer)", "Spreads capex over more years", cases[1] - cases[2],
              f"SPPC {m['PPA_YEARS']:.0f} years; {pif_ppa.count(max(pif_ppa))} PIF projects at {max(pif_ppa):.0f}",
              f"PPAs of {min(ppa)} to {max(ppa)} years"),
             ("Multilateral credit cover, net of its fee", "Debt and equity priced nearer Saudi terms", cases[2] - cases[3],
              "SPPC: sovereign-backed single buyer",
              f"Buyer rated {moodys['Oman']}, level with its sovereign; Saudi Arabia is {moodys['Saudi Arabia']}"),
             ("Widen the bidder pool", "Lets strategic sponsors price below commercial returns", cases[3] - cases[4],
              "Masdar, ACWA, EDF, KEPCO, SPIC, Jinko Power", ", ".join(t["Lead sponsor"] for t in omn_pv))]

    r7 = [x for x in m.rows("R7_TABLE") if x[0]]
    round_of = {t["ID"]: t["Round"] for t in tr}
    srcs = {s["id"]: s for s in rows("sources.csv")}
    # The date of the first source behind an input, so a price is labelled with when it was quoted
    src_date = lambda aid: srcs[next(a for a in rows("assumptions.csv") if a["id"] == aid)["source_id"].split(";")[0]]["date"]
    region = {t["ID"]: t["Region"] for t in tr}
    country = {t["ID"]: t["Country"] for t in tr}
    r6 = [e["Tariff USc/kWh"] for e in eng if e["Round"] == "R6"]
    imp = lambda p: {k.lower(): m[f"IMP_{p}_{k}"] for k in ("GW", "TWH", "KBD", "SHARE", "VALUE", "VALUE_HI", "COST", "RATIO", "CO2")}
    ksa_vintage = max(e["Vintage"] for e in eng if e["Country"] == "KSA")
    band = [e["Tariff USc/kWh"] for e in eng if e["Country"] == "KSA" and e["Vintage"] == ksa_vintage]
    mk = dict(zip(("ksa", "oman"), m.rows("OMN_MARKETS")))
    offtaker = {t["ID"]: t["Offtaker"] for t in tr}
    cmp_rows = [("Buyer", offtaker["NAJRAN"], offtaker["IBRI3"], ""),
                ("Sovereign rating (Moody's)", moodys["Saudi Arabia"], moodys["Oman"], ""),
                ("Default spread", m["DS_KSA"], m["DS_OMN"], "share"), ("Country risk premium", m["CRP_KSA"], m["CRP_OMN"], "share"),
                ("Typical award size", najran["MWac"], min(t["MWac"] for t in omn_pv), "MW")]
    cmp_rows += [(label, mk["ksa"][i], mk["oman"][i], unit) for label, i, unit in (
        ("Capex", 1, "USD/kWac"), ("Energy", 2, "kWh/kWac"), ("Cost of debt", 6, "share"), ("Cost of equity", 7, "share"),
        ("Tax rate", 9, "share"), ("PPA term", 10, "years"), ("WACC", 12, "share"),
        ("Tariff at hurdle returns", 16, "USc/kWh"))]
    lad_ws, lad_ref = m.ref("CR_LADDER")
    top = lad_ws[lad_ref][0][0].row
    col = next(c.column for c in lad_ws[top - 1] if c.value == "Default spread")  # find the column by its header, not its position
    spreads = [lad_ws.cell(row=c[0].row, column=col).value for c in lad_ws[lad_ref]]
    step = lambda name, col: [{"step": x[0], "value": x[col], "delta": x[col + 1]} for x in m.rows(name)]
    deals = keyed(m, "DEALS", ("id", "project", "country", "mw", "award", "fc", "cod", "months", "debtUsdm", "debtPerKw",
                               "epc", "lenders", "sources"))
    track = {t["ID"]: t["Track"] for t in tr}
    for d in deals:
        d["track"] = track[d["id"]]

    return {
        "asOf": m["ASOF"],
        "meta": {"asOf": m["ASOF"], "tabs": len(m.wb.sheetnames), "checks": m["N_CHECKS"]},
        "headline": {
            "tariff": m["T_NAJRAN"], "real": m["REAL_NAJRAN"], "irr": m["IRR_NAJRAN"], "kd": m["KD_KSA_AWARD"],
            "kdToday": m["KD_KSA"], "requiredToday": m["KSA_COMMERCIAL"],
            "wacc": m["WACC_KSA_AWARD"], "capexDisclosed": m["CX_DISCLOSED_2025"], "capexImplied": m["IMPL_NAJRAN"],
            "irena": m["IRENA_LCOE"] / 10, "irenaKsa": m["IRENA_LCOE_KSA"] / 10, "contractedGw": m["KSA_PV_AWARDED_GW"],
            "omanCommercial": cases[0], "omanDesign": cases[2], "omanMoves": cases[3], "gas": m["OMN_AVOIDED_GAS"], "lng": m["OMN_AVOIDED_LNG"],
            "spot": m["OMN_SPOT"], "gasIndustry": m["OMN_AVOIDED_IND"],
            "preFin": m["VC_PRE_FIN"], "left": m["VC_LEFT"], "required": m["VC_TOTAL"],
            "najran": {"mw": najran["MWac"], "round": najran["Round"], "date": str(najran["Date"])},
        },
        "tariffBand": {"low": min(band), "high": max(band), "year": ksa_vintage, "count": len(band)},
        "omanRecord": {"gw": sum(t["MWac"] for t in omn_pv) / 1000, "mw": min(t["MWac"] for t in omn_pv),
                       "projects": len(omn_pv), "ppaMin": min(ppa), "ppaMax": max(ppa), "since": int(str(omn_pv[0]["Date"])[:4])},
        "compare": [{"label": a, "ksa": b, "oman": c, "unit": u} for a, b, c, u in cmp_rows],
        "history": [{"id": e["ID"], "project": e["Project"], "country": e["Country"], "track": e["Track"],
                     "round": e["Round"], "date": str(e["Date"]), "t": r(year(e["Date"]), 4), "mw": e["MWac"],
                     "tariff": e["Tariff USc/kWh"]} for e in eng],
        "impact": {"operating": imp("OP"), "contracted": imp("CT"), "brent": m["BRENT"], "brentHi": m["BRENT_HI"],
                   "burn": m["KSA_OIL_BURN_2025"], "liquidsShare": m["LIQ_SHARE"],
                   "avgShare": [m["IMP_OP_AVG_SHARE"], m["IMP_CT_AVG_SHARE"]], "ceilingKbd": m["IMP_POOL"], "upperKbd": m["IMP_CT_KBD_SE"]},
        "valueChain": {
            "parts": [{"name": n, "value": sum(vcd[k] for k in ks)} for n, ks in (
                ("Modules", ["Modules"]), ("Single-axis trackers", ["Single-axis trackers"]),
                ("Inverters and MV", ["Inverters and MV"]),
                ("Balance of system, civils, freight", ["Electrical BoS and civils", "Freight and duties"]),
                ("EPC margin, development, financing fees",
                 ["Installation and EPC margin", "Development and owner's costs", "Financing fees and IDC"]),
                (f"O&M over {m['PPA_YEARS']:.0f} years", ["O&M (25 years)"]))],
            "ret": vcd["Return on capital at the hurdle WACC"], "tax": vcd["Tax and Zakat"],
            "who": [list(x) for x in m.rows("VC_WHO")],
        },
        "whtbt": {"waccs": m.rows("WHTBT")[0][1:], "lives": [[int(x[0])] + x[1:] for x in m.rows("WHTBT")[1:]],
                  "hurdle": m["WACC_KSA_AWARD"], "mw": najran["MWac"]},
        "bridge": [{"name": k, "value": v} for k, v in wf.items()],
        "round7": {"round": round_of[r7[0][0]], "rates": {"low": m["R7_RATE_LO"], "mid": m["R7_RATE_MID"], "high": m["R7_RATE_HI"]},
                   "midAvg": m["R7_MID_AVG"], "r6": [min(r6), max(r6)],
                   "bidsClosed": next(e["date"] for e in road if e["id"] == "R7_BIDS"),
                   "made": str(next(x[7] for x in m.rows("SCORECARD") if x[8] == "R7")), "capex": m["R7_CAPEX"],
                   # The frozen method rerun on today's inputs, so the calculator can be tested against it. Not the forecast.
                   "live": {"rates": {"low": m["R7_LIVE_RATE_LO"], "mid": m["R7_LIVE_RATE_MID"], "high": m["R7_LIVE_RATE_HI"]},
                            "sites": [{"id": x[0], "energy": x[3], "low": x[4], "mid": x[5], "high": x[6]} for x in m.rows("R7_LIVE")]},
                   "sites": [{"id": x[0], "project": x[1], "region": region[x[0]], "mw": x[2], "energy": x[3],
                              "low": x[4], "mid": x[5], "high": x[6]} for x in r7]},
        "oman": {"cases": [{"label": s[0], "value": s[16]} for s in scen], "gasPrice": m["OMN_GAS"], "heatRate": m["OMN_HR"],
                 "breakeven": [m["OMN_BE_GAS1"], m["OMN_BE_GAS4"]], "twh2031": twh31, "openTwh2031": open31, "per01": m["OMN_IMP_PER01_2031"],
                 "gasValue": m["OMN_IMP_GAS_2031"], "lngValue": m["OMN_IMP_LNG_2031"], "movesValue": m["OMN_IMP_MOVES_2031"],
                 "wacc": [w for (w,) in m.rows("OMN_WACC")],
                 "moves": [{"move": a, "what": b, "cents": c, "usdm": c * open31 * 10, "saudi": d, "oman": e}
                           for a, b, c, d, e in moves]},
        "credit": {
            "matrix": keyed(m, "RISK_MATRIX", ("risk", "market", "buyer", "sponsor", "lender", "government", "mechanism")),
            "ratings": ratings,
            "ladder": [{"rating": x[0], "spread": s, "kd": x[6], "ke": x[7], "wacc": x[12], "tariff": x[16]}
                       for x, s in zip(m.rows("CR_LADDER"), spreads)],
            "notches": m["CR_NOTCHES"], "perNotch": m["CR_PER_NOTCH"], "support": m["CR_SUPPORT"],
            "supportUsdm": m["CR_SUPPORT_USDM"], "supportNet": m["CR_SUPPORT_NET"],
            "supportNetUsdm": m["CR_SUPPORT_NET_USDM"], "fee": m["GUAR_FEE"], "feeMax": m["CR_FEE_MAX"], "downgrade": m["CR_DOWNGRADE"],
        },
        "drivers": {
            "bridge": step("DRV_BRIDGE", 1), "omanBridge": step("DRV_BRIDGE", 3),
            "scenarios": [{"name": a, "warRisk": b, "tariff": c} for a, b, c in m.rows("DRV_SCEN")],
            "rates": {"fedUpper": m["FED_UPPER"], "fedLower": m["FED_LOWER"], "sama": m["SAMA_REPO"], "cbo": m["OMN_REPO"],
                      "ust2025": m["UST10_2025"], "ust2026": m["UST10_2026"], "move": m["DRV_RATE_MOVE"],
                      "ustAward": m["UST10_OCT25"], "ustNow": m["UST10_DEC26"],
                      "toReturn": m["DRV_RATE_ADD"]},
            "inputs": {"moduleStep": m["DRV_MOD_STEP"], "modMar26": m["MOD_MAR26"],
                       # Both ends of the module step, one index; the page still reads them under their old names.
                       "moduleBuild": m["MOD_OCT25_OPIS"], "modNov26": m["MODULE_PRICE"], "warRisk": m["WAR_RISK"], "warRiskHi": m["WAR_RISK_HI"],
                       "r7Energy": m["DRV_R7_E"], "najranEnergy": najran["Energy kWh/kWac"]},
            "r8Now": m["DRV_R8_NOW"], "omanNow": m["DRV_OMN_NOW"],
        },
        "roadmap": {
            "events": [{**e, "t": r(year(e["date"]), 4)} for e in road if e["id"] != "ASOF"],
            "grid": {k: m[n] for k, n in (
                ("peak2024", "OMN_PEAK_2024"), ("peak2025", "OMN_PEAK_2025"), ("peak2031", "OMN_PEAK_2031"),
                ("cagr", "OMN_PEAK_CAGR_CALC"), ("cagrReported", "OMN_PEAK_CAGR"), ("growth2025", "OMN_PEAK_GROWTH_2025"),
                ("solarTwh2031", "OMN_SOLAR_TWH_2031"), ("demandTwh2031", "OMN_DEMAND_NAT_2031"),
                ("solarShare2031", "OMN_SOLAR_SHARE_2031"), ("reShare2031", "OMN_RE_SHARE_2031"),
                ("solarGw2031", "OMN_SOLAR_GW_2031"), ("solarPeakShare", "OMN_SOLAR_PEAK_SHARE"),
                ("linkMw", "GCCIA_OMN_MW"), ("linkPeakShare", "OMN_LINK_PEAK_SHARE"),
                ("bessHours", "KSA_BESS_HOURS"), ("bessGwhPerSolarGw", "KSA_BESS_PER_SOLAR"))},
        },
        "trade": {
            "deals": deals,
            "oil": {"rows": [{"fleet": x[0], "mbbl": x[1], "base": x[4], "nov26": x[5], "peak": x[6]} for x in m.rows("TR_OIL")],
                    "brent": {"base": m["BRENT"], "nov26": m["BRENT_NOV26"], "peak": m["BRENT_PEAK26"],
                              "nov26Date": src_date("BRENT_NOV26")},
                    "discount": m["OIL_DISC"], "hormuzMbd": m["HORMUZ_MBD"], "bypassMbd": m["HORMUZ_BYPASS_MBD"],
                    "pipelineMbd": m["EW_PIPE_MBD"], "bypassShare": m["TR_BYPASS_SHARE"]},
            "gas": {"lngMt2025": m["OMN_LNG_MT_2025"], "lngMmbtu": m["TR_LNG_MMBTU"], "savedMmbtu": m["TR_GAS_SAVED"],
                    "share": m["TR_LNG_SHARE"], "base": m["TR_GAS_BASE"], "nov26": m["TR_GAS_NOV26"], "jkm": m["TR_GAS_JKM"],
                    "jkmPrice": m["JKM_OCT26"], "jkmNow": m["JKM_DEC26"], "industry": m["TR_GAS_IND"]},
            "nama": {"avgC": m["NAMA_AVG_C"], "xNajran": m["NAMA_X_NAJRAN"], "xOman3": m["NAMA_X_OMN3"],
                     "costOmrM": m["NAMA_COST_OMR_M"], "gwh": m["NAMA_GWH_2025"]},
            "hydrom": {"gw": m["HYDROM_GW"], "mtpa": m["HYDROM_MTPA"], "x": m["HYDROM_X"]},
            "link": {"mw": m["GCCIA_OMN_MW"], "loadFactor": m["LINK_LF"], "twh": m["LINK_TWH"], "valueUsdm": m["LINK_VALUE_USDM"],
                     "ceiling": True},
        },
        "presets": presets,
        "sites": sorted(({"id": y["ID"], "project": y["Project"].split(" (")[0], "energy": y["AC energy kWh/kWac-yr"]}
                         for y in m.table("Yield", 4) if country.get(y["ID"]) in ("KSA", "Oman")), key=lambda x: x["project"]),
        "images": [{k: (int(i[k]) if k in ("width", "height") else i[k]) for k in (
            "file", "kind", "subject", "alt", "credit", "license", "license_url", "source_url", "width", "height")}
            for i in rows("images.csv")],
        "sponsors": {r["sponsor"]: r["iso2"] for r in rows("sponsors.csv")},
        "sources": {s["id"]: {k: s[k] for k in ("publisher", "title", "date", "url")} for s in rows("sources.csv")},
    }


def arc(a, b, n=32):
    """Great-circle points from a to b (lon, lat in degrees), n segments."""
    va, vb = ((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))
              for lo, la in (map(math.radians, p) for p in (a, b)))
    d = math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(va, vb)))))
    out = []
    for i in range(n + 1):
        f1, f2 = (1 - i / n, i / n) if d == 0 else (math.sin((1 - i / n) * d) / math.sin(d), math.sin(i / n * d) / math.sin(d))
        x, y, z = (f1 * p + f2 * q for p, q in zip(va, vb))
        out.append([round(math.degrees(math.atan2(y, x)), 3), round(math.degrees(math.atan2(z, math.hypot(x, y))), 3)])
    return out


def site_map(m):
    tariffs = {e["ID"]: e["Tariff USc/kWh"] for e in m.table("Engine", 4)}
    y_by = {e["ID"]: e["PVGIS yield kWh/kWp-yr"] for e in m.table("Yield", 4)}
    feats = json.loads((DATA / "raw" / "borders_mena.geojson").read_text())["features"]
    rnd = lambda c: [rnd(x) for x in c] if isinstance(c[0], list) else [round(c[0], 2), round(c[1], 2)]
    for f in feats:
        f["geometry"]["coordinates"] = rnd(f["geometry"]["coordinates"])
    pts = [(lon, lat, z) for lat, lon, _, z in m.rows("YIELD_GRID")]
    # Display lattice: every half-degree point near the samples takes its nearest sample's value, so the
    # clipped map has no holes at coasts or at the one cell PVGIS left empty. Stats use the samples only.
    lattice = []
    for i in range(53):
        for j in range(36):
            x, y = 34 + i * 0.5, 15.5 + j * 0.5
            d, z = min(((x - px) ** 2 + (y - py) ** 2, pz) for px, py, pz in pts)
            if d <= 1.6**2:
                lattice.append({"lon": x, "lat": y, "y": z})
    img = {i["subject"]: i for i in rows("images.csv")}
    projects = [{"id": t["ID"], "project": t["Project"], "country": t["Country"], "track": t["Track"] or "",
                 "status": t["Status"] or "", "round": t["Round"] or "", "mw": float(t["MWac"]), "lat": float(t["Lat"]),
                 "lon": float(t["Lon"]), "sponsor": t["Lead sponsor"] or "", "tariff": r(tariffs.get(t["ID"]), 5),
                 "yield": y_by.get(t["ID"]), "image": img[t["ID"]]["file"] if t["ID"] in img else None,
                 "credit": img[t["ID"]]["credit"] if t["ID"] in img else None}
                for t in m.table("Tracker", 4)
                if t["Lat"] is not None and t["Tech"] in ("PV", "PV+BESS") and t["Country"] in ("KSA", "Oman")]
    stats = {"sauMin": m["GRID_SAU_MIN"], "sauMax": m["GRID_SAU_MAX"], "omnMax": m["GRID_OMN_MAX"], "najran": y_by["NAJRAN"],
             "samtah": y_by["SAMTAH"], "ibri": y_by["IBRI3"], "najranBeats": m["GRID_NAJRAN_BEATS"],
             "samtahBeats": m["GRID_SAMTAH_BEATS"], "ibriBeatsSau": m["GRID_IBRI_BEATS_SAU"],
             "ibriBeatsOmn": m["GRID_IBRI_BEATS_OMN"], "cells": m["GRID_CELLS"]}
    routes = []
    for rid, name, kind, status, cap, unit, via, *_, path, _src in m.rows("ROUTES"):
        way = [[float(v) for v in p.split()] for p in path.split(";")]
        line = [pt for k, (a, b) in enumerate(itertools.pairwise(way)) for pt in arc(a, b)[k > 0:]]
        geom = {"type": "Point", "coordinates": way[0]} if len(way) == 1 else {"type": "LineString", "coordinates": line}
        routes.append({"type": "Feature", "geometry": geom,
                       "properties": {"id": rid, "kind": kind, "name": name, "via": via or "", "status": status,
                                      "capacity": cap, "capacityUnit": unit}})
    return {"stats": stats, "borders": {"type": "FeatureCollection", "features": feats},
            "grid": lattice,
            "projects": projects,
            "routes": {"type": "FeatureCollection", "features": routes}}


SITE = "https://gulf-solar-web.vercel.app"
REPO = "https://github.com/nightraven4545/Gulf-Solar"


def llms(c):
    """A plain-text brief for LLM crawlers (llms.txt), from the same workbook values as case.json."""
    h, dr, cr, o, op, nama = c["headline"], c["drivers"], c["credit"], c["oman"], c["impact"]["operating"], c["trade"]["nama"]
    calm, shut = dr["scenarios"][0]["tariff"], dr["scenarios"][-1]["tariff"]
    lower = max((p for p in c["history"] if p["country"] == "KSA" and p["tariff"] < h["tariff"]), key=lambda p: p["t"])
    return f"""# Gulf solar tariffs

> Why Saudi Arabia's solar bids reach about {h['tariff']:.1f} US cents per kWh, and which parts of the tender design
> Oman's single buyer, Nama PWP, can copy. An outside-in case built from public data by Shreshtha and Anklesh.
> Every figure comes from a recalculated {c['meta']['tabs']}-tab Excel model with {c['meta']['checks']} checks. Figures as of {c['meta']['asOf']}.

## Key findings

- Najran ({h['najran']['mw'] / 1000:.1f} GW, Saudi Arabia) was awarded at {h['tariff']:.5f} US cents per kWh, the lowest Saudi solar award since {lower['project']} at {lower['tariff']:.2f} cents in {int(lower['t'])}. In constant real terms that is {h['real']:.2f} cents, against IRENA's average cost of {h['irenaKsa']:.1f} cents for Saudi solar and {h['irena']:.1f} cents worldwide.
- Najran costs about {h['preFin']:.2f} cents per kWh to build and run before any return. The bid leaves {h['left']:.2f} cents for lenders, equity and tax, against {h['required'] - h['preFin']:.2f} cents at a commercial hurdle. At the average disclosed 2025 cost the project returns {h['irr']:.1%} a year before leverage.
- Priced today, a Saudi bid at Najran's return needs about {dr['r8Now']:.2f} cents: {calm:.2f} with normal shipping through the Strait of Hormuz and {shut:.2f} with the strait closed for the whole build.
- Oman's solar needs about {h['omanCommercial']:.2f} cents at commercial returns and about {h['omanMoves']:.2f} cents with GW-scale tenders, longer PPAs and multilateral credit cover, below the {h['gas']:.1f} cent fuel cost of gas power at Oman's regulated price and the {h['lng']:.1f} cent value of that gas as LNG.
- The first three design moves are worth about USD {o['movesValue']:.0f}m a year on the {o['openTwh2031']:.0f} TWh of 2031 solar that Nama PWP has not yet contracted.
- Each Moody's notch between Saudi Arabia's and Oman's sovereign ratings adds about {cr['perNotch']:.3f} cents to Oman's solar tariff; Saudi-grade credit saves {cr['support']:.3f} cents before a guarantee fee and {cr['supportNet']:.3f} cents after it.
- Nama PWP paid an average {nama['avgC']:.2f} cents per kWh for power in its latest annual report, {nama['xNajran']:.1f} times Najran's tariff.
- The {op['gw']:.1f} GW of Saudi solar now running frees about {op['kbd']:.0f} thousand barrels a day of crude and fuel oil, worth USD {op['value']:.1f}bn a year against USD {op['cost']:.2f}bn of tariffs.

## Links

- [Interactive case page]({SITE}): nine chapters with a map, waterfalls, price ladders, a risk heat grid and a tariff calculator
- [Case data as JSON]({SITE}/data/case.json): every figure on the page
- [Excel model]({SITE}/downloads/NREP_Tariff_LCOE_Model.xlsx): live formulas, no macros
- [Deck (PDF)]({SITE}/downloads/NREP_Tariff_Replicability.pdf) and [one-pager (PDF)]({SITE}/downloads/NREP_onepager.pdf)
- [Source code, README and FAQ]({REPO})
- [Model guide]({REPO}/blob/main/docs/model-guide.md): tab-by-tab walkthrough with a worked Najran example

Licence: Apache-2.0. Data are compiled from public sources listed in the repository; cite those sources when reusing figures.
"""


def export(out=WEB):
    m = Model()
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "data" / "case.json").write_text(json.dumps(case(m), separators=(",", ":"), default=r))
    sm = site_map(m)
    (out / "data" / "map.json").write_text(json.dumps(sm, separators=(",", ":")))
    c = json.loads((out / "data" / "case.json").read_text())
    c["mapStats"] = sm["stats"]
    (out / "data" / "case.json").write_text(json.dumps(c, separators=(",", ":")))
    (out / "llms.txt").write_bytes(llms(c).encode())  # bytes, so Windows keeps LF line endings
    (out / "downloads").mkdir(exist_ok=True)
    for src in (MODEL, DECK.with_suffix(".pdf"), ONEPAGER.with_suffix(".pdf")):
        shutil.copy(src, out / "downloads" / src.name)
    return out


if __name__ == "__main__":
    print(export())
