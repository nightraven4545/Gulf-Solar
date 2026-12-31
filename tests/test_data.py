import csv
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def load(name):
    return list(csv.DictReader((DATA / name).read_text().splitlines()))


def test_every_reference_resolves():
    ids = {r["id"] for r in load("sources.csv")}
    refs = [s for r in load("tracker.csv") for s in r["source_ids"].split(";")]
    refs += [s for r in load("assumptions.csv") for s in r["source_id"].split(";") if s]
    refs += [r["source_id"] for r in load("capex_evidence.csv")]
    refs += [r["source_id"] for name in ("milestones.csv", "rates.csv") for r in load(name)]
    refs += [s for r in load("value_chain.csv") for s in r["source_id"].split(";") if s]
    refs += [s for name in ("deals.csv", "risks.csv", "roadmap.csv", "routes.csv", "ratings.csv", "sponsors.csv", "supply_chain.csv")
             for r in load(name) for s in r["source_ids"].split(";") if s]
    assert set(refs) <= ids


def test_sponsors_flags_and_images_have_files():
    web = DATA.parent / "web" / "public"
    sponsors = {r["sponsor"]: r["iso2"] for r in load("sponsors.csv")}
    assert not {r["lead_sponsor"] for r in load("tracker.csv") if r["lead_sponsor"]} - set(sponsors)
    assert not [iso for iso in sponsors.values() if not (web / "flags" / f"{iso}.svg").exists()]
    assert not [r["file"] for r in load("images.csv") if not (web / "img" / r["file"]).exists()]


def test_reported_and_derived_inputs_are_sourced():
    assert all(r["source_id"] for r in load("assumptions.csv") if r["type"] != "Assumed")


def test_halala_and_cent_tariffs_agree_at_the_peg():
    for r in load("tracker.csv"):
        if r["tariff_usc"] and r["tariff_halala"]:
            assert abs(float(r["tariff_halala"]) / 3.75 - float(r["tariff_usc"])) < 1e-4, r["id"]


def test_analysed_rows_have_a_tariff():
    for r in load("tracker.csv"):
        if r["in_analysis"] == "Y":
            assert r["tariff_usc"] or r["tariff_halala"] or r["tariff_sar"], r["id"]


def test_ranges_bracket_base_values():
    for r in load("assumptions.csv"):
        assert float(r["low"]) <= float(r["value"]) <= float(r["high"]), r["id"]


def test_deals_match_tracker_and_milestones():
    tracker = {r["id"] for r in load("tracker.csv")}
    names = {r["id"]: r["project"].split(" (")[0] for r in load("tracker.csv")}
    fc = {r["project"]: r["date"][:7] for r in load("milestones.csv") if r["milestone"] == "Financial close"}
    matched = 0
    for d in load("deals.csv"):
        assert d["id"] in tracker, d["id"]
        if d["fc_date"] and names[d["id"]] in fc:
            assert d["fc_date"][:7] == fc[names[d["id"]]], d["id"]
            matched += 1
    assert matched == len(fc)


def test_value_and_capacity_ids_are_inputs():
    ids = {r["id"] for r in load("assumptions.csv")}
    used = [r["value_id"] for r in load("roadmap.csv")] + [r["capacity_id"] for r in load("routes.csv")]
    assert {u for u in used if u} <= ids


def test_supply_chain_keeps_announced_plants_apart():
    rows = load("supply_chain.csv")
    assert [int(r["step"]) for r in rows] == sorted(int(r["step"]) for r in rows) and {int(r["step"]) for r in rows} == set(range(1, 13))
    assert {r["status"] for r in rows} == {"operating", "construction", "announced", "imported", "service"}
    parts = [r["cost_part"] for r in rows if r["cost_part"]]
    assert len(parts) == len(set(parts))  # each cost line is counted once
    # A plant is only operating if a source says it has started; everything else keeps its caveat
    assert all(r["note"] for r in rows if r["status"] in ("announced", "construction"))


def test_categories_use_allowed_words():
    assert {r["stream"] for r in load("roadmap.csv") if r["id"] != "ASOF"} <= {
        "Tender", "Regulation", "Credit", "Grid", "Storage", "Trade"}
    assert {r["kind"] for r in load("routes.csv")} <= {"crude", "lng", "power", "port", "chokepoint"}
    assert {r["status"] for r in load("routes.csv")} <= {"operating", "planned", "disrupted"}
    for r in load("risks.csv"):
        assert all(r[k] in ("Carries", "Shares", "") for k in ("buyer", "sponsor", "lender", "government")), r


def test_no_quantities_in_roadmap_or_route_text():
    qty = re.compile(r"\d\s*(GW|MW|%|USD|Mt|kb/d)")
    text = [r["event"] for r in load("roadmap.csv")] + [r[k] for r in load("routes.csv") for k in ("name", "via")]
    assert not [t for t in text if qty.search(t)]


def test_llms_txt_carries_the_case_figures():
    import json

    web = DATA.parent / "web" / "public"
    c = json.loads((web / "data" / "case.json").read_text())
    txt = (web / "llms.txt").read_text(encoding="utf-8")
    assert f"{c['headline']['tariff']:.5f}" in txt and f"{c['drivers']['r8Now']:.2f}" in txt


def test_the_page_headline_holds_in_its_own_numbers():
    import json

    c = json.loads((DATA.parent / "web" / "public" / "data" / "case.json").read_text(encoding="utf-8"))
    h, u, bt = c["headline"], c["uncertainty"], c["backtest"]
    p = {x["key"]: x for x in c["presets"]}
    # Slightly dearer than gas today, clearly cheaper with scale and tenor, and still cheaper with no O&M saving
    assert h["omanDesign"] < p["oman_stress"]["expected"] < h["gas"] < h["omanCommercial"] < 1.1 * h["gas"]
    assert p["oman_stress"]["opex"] == p["oman_today"]["opex"] > p["oman_design"]["opex"]
    skip = ("key", "label", "opex", "expected")
    assert all(v == p["oman_design"][k] for k, v in p["oman_stress"].items() if k not in skip)
    # A thin return on both plants over their contracts
    ibri, najran = bt["returns"][0], bt["returns"][4]
    assert ibri["case"].startswith("Ibri II, 15") and najran["case"].startswith("Najran, 25")
    assert ibri["spread"] < 0 and najran["spread"] < 0 and bt["implied"] < bt["needLife"] < bt["needPpa"]
    for k in ("today", "design", "gas", "saveDesign", "najranIrr", "ibriIrr30", "oilKbd"):
        assert u[k]["low"] <= u[k]["base"] <= u[k]["high"], k


def test_the_value_chain_title_matches_the_supply_chain():
    # The page says the Gulf makes polysilicon and trackers, while wafers, cells and modules are only announced
    status = {}
    for r in load("supply_chain.csv"):
        if r["gw_per_year"]:
            status.setdefault(r["stage"], set()).add(r["status"])
    assert {s for s, v in status.items() if "operating" in v} == {"Polysilicon", "Trackers"}
    assert {s for s, v in status.items() if v == {"announced"}} == {"Ingots and wafers", "Cells and modules"}


def test_the_retired_headline_is_gone():
    web = DATA.parent / "web"
    for f in ("app/page.tsx", "app/layout.tsx", "public/llms.txt", "../README.md"):
        assert not re.search(r"not the returns|still beats? gas|most likely", (web / f).read_text(encoding="utf-8")), f


def test_map_marks_which_positions_were_checked():
    import json

    m = json.loads((DATA.parent / "web" / "public" / "data" / "map.json").read_text(encoding="utf-8"))
    ids = {r["id"] for r in load("tracker.csv") if r["country"] in ("KSA", "Oman") and r["tech"] in ("PV", "PV+BESS")}
    assert {p["id"] for p in m["projects"]} == ids  # no plant is dropped for want of a position
    seen = {r["subject"] for r in load("images.csv")} & ids | {"IBRI3", "MANAH2"}
    assert {p["id"] for p in m["projects"] if p["exact"]} == seen
    assert {f["place"] for f in m["factories"]} == {"Sohar", "Jeddah"} and all(f["plants"] for f in m["factories"])


def test_no_text_calls_najran_the_lowest_tariff():
    root = DATA.parent
    usc = {r["id"]: float(r["tariff_usc"]) for r in load("tracker.csv") if r["country"] == "KSA" and r["tariff_usc"]}
    assert min(usc, key=usc.get) == "SHUAIBAH1"  # if a new award undercuts it, reword the page and README
    for f in ("README.md", "web/app/page.tsx", "web/public/llms.txt"):
        text = (root / f).read_text(encoding="utf-8").lower()
        assert not re.search(r"lowest (saudi )?solar tariff", text), f


def test_round7_forecast_is_frozen():
    # Made before any award. Only actual, winner and status may be filled in later.
    frozen = {"TABARJAL2": "1400 1.11849 1.22678 1.46213", "MAWQAQ": "600 1.12980 1.23918 1.47690",
              "TATHLEETH": "600 1.10784 1.21509 1.44820", "ALULAS": "500 1.13888 1.24914 1.48877"}
    r7 = [r for r in load("forecasts.csv") if r["round"] == "R7"]
    assert {r["made"] for r in r7} == {"2026-11-19"}
    assert {r["site"]: " ".join(r[k] for k in ("mw_ac", "low", "mid", "high")) for r in r7} == frozen
    assert len(r7) == len(frozen)


def test_forecasts_made_on_31_december_are_dated_and_scorable():
    new = [r for r in load("forecasts.csv") if r["round"] != "R7"]
    assert {r["site"] for r in new} == {"R8AMOAH", "R8TUMAIR", "ALKAMIL2", "SINAW"}
    ak = next(r for r in new if r["site"] == "ALKAMIL2")
    assert (ak["made"], ak["low"], ak["mid"], ak["high"]) == ("2026-12-31", "1.39119", "1.81207", "2.23325")
    for r in new:
        assert r["score_if_unpublished"]
        assert bool(r["mid"]) != (r["status"] == "pending yield"), r["site"]


def test_solar_with_storage_stays_out_of_pv_averages():
    assert not [r["id"] for r in load("tracker.csv") if r["tech"] != "PV" and r["in_analysis"] == "Y"]
