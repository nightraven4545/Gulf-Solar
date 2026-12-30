import csv
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def load(name):
    return list(csv.DictReader((DATA / name).read_text(encoding="utf-8").splitlines()))


TARGETS = load("targets.csv")


def num(row, *keys):
    return [float(row[k]) if row[k] else None for k in keys]


def pace(start, start_year, end, end_year):
    if None in (start, start_year, end, end_year) or end_year <= start_year:
        return None
    return (end - start) / (end_year - start_year)


def paces(r):
    target, ty, base, by, actual, ay = num(
        r, "target_value", "target_year", "base_value", "base_year", "actual_value", "actual_year")
    return pace(actual, ay, target, ty), pace(base, by, actual, ay)


def test_every_target_is_sourced():
    ids = {r["id"] for r in load("sources.csv")}
    assert len({r["id"] for r in TARGETS}) == len(TARGETS)
    for r in TARGETS:
        assert r["source_ids"] and set(r["source_ids"].split(";")) <= ids, r["id"]
        assert r["target_value"] and r["target_year"] and r["unit"] and r["document"] and r["page"], r["id"]
        assert r["country"] in ("KSA", "Oman"), r["id"]
        assert r["evidence"] in ("document", "press"), r["id"]
        assert r["actual_evidence"] in (("document", "press") if r["actual_value"] else ("",)), r["id"]
        assert bool(r["actual_value"]) == bool(r["actual_year"]), r["id"]
        assert bool(r["base_value"]) == bool(r["base_year"]), r["id"]


def test_pace_is_recomputed_from_the_values():
    for r in TARGETS:
        for column, want in zip(("pace_needed", "pace_achieved"), paces(r)):
            if want is None:
                assert not r[column], (r["id"], column)
            else:
                assert abs(float(r[column]) - want) <= 0.00501, (r["id"], column, want)


def test_status_follows_from_the_numbers():
    for r in TARGETS:
        if r["status"] == "replaced":
            continue
        needed, achieved = paces(r)
        target, ty, base, actual, ay = num(
            r, "target_value", "target_year", "base_value", "actual_value", "actual_year")
        if actual is not None and ay >= ty:
            hit = actual >= target if base is None or target > base else actual <= target
            want = "met" if hit else "missed"
        elif needed is None or achieved is None:
            want = "unscored"
        else:
            want = "on pace" if achieved / needed >= 1 else "behind"
        assert r["status"] == want, (r["id"], want)


def test_oman_bulk_supply_tariff_is_complete():
    rows = load("oman_bst_2026.csv")
    ids = {r["id"] for r in load("sources.csv")}
    rate = {(int(r["month"]), r["band"]): float(r["omr_per_mwh"]) for r in rows}
    bands = {b for _, b in rate}
    assert len(rows) == len(rate) == 48 and len(bands) == 4
    assert {m for m, _ in rate} == set(range(1, 13))
    assert {r["source_id"] for r in rows} <= ids
    assert max(rate, key=rate.get)[1] == "Night peak" and max(rate.values()) == 45 and min(rate.values()) == 12
    # The bands of a weekday, and of a weekend day, must each cover 24 hours exactly once.
    hours = {r["band"]: r["hours"] for r in rows}
    for other in ("Weekday day peak", "Weekend day peak"):
        covered = []
        for band in bands - {other}:
            for span in hours[band].split(";"):
                a, b = (int(t[:2]) for t in span.split("-"))
                covered += [h % 24 for h in range(a, b + 1 if b >= a else b + 25)]
        assert sorted(covered) == list(range(24)), other


def test_plans_tab_matches_the_data():
    from openpyxl import load_workbook

    ws = load_workbook(DATA.parent / "model" / "NREP_Tariff_LCOE_Model.xlsx", data_only=True)["Plans"]
    rows = {r[0]: r for r in ws.iter_rows(values_only=True) if r[0]}
    for t in TARGETS:
        for i, k in ((12, "pace_needed"), (13, "pace_achieved")):
            assert (rows[t["id"]][i] is None) if not t[k] else abs(rows[t["id"]][i] - float(t[k])) <= 0.00501, (t["id"], k)
    assert abs(rows[2030][6] - 38.16 / 86.86) < 1e-9 and rows[2030][5] == 0.30  # Nama PWP Issue 20, page 18
