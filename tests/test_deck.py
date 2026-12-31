"""The shipped slides must say what the workbook says, and must still be what build_deck writes."""

import re

import pytest
from openpyxl import load_workbook
from pptx import Presentation

from nrep.build_deck import DECK, MODEL, ONEPAGER, build, build_onepager


def text_of(path):
    """One string a slide: text boxes, tables, notes and chart labels."""
    out = []
    for s in Presentation(path).slides:
        parts = [s.notes_slide.notes_text_frame.text] if s.has_notes_slide else []
        for sh in s.shapes:
            if sh.has_text_frame:
                parts.append(sh.text_frame.text)
            if sh.has_table:
                parts += [c.text for row in sh.table.rows for c in row.cells]
            if sh.has_chart:
                parts += [t.text or "" for t in sh.chart._chartSpace.iter() if t.tag.endswith(("}t", "}v"))]
        out.append("\n".join(parts))
    return out


@pytest.fixture(scope="module")
def shipped():
    return text_of(DECK)


def test_counts_quoted_in_the_shipped_deck_match_the_workbook(shipped):
    wb = load_workbook(MODEL, data_only=True)
    ids = lambda tab: [r for r in wb[tab].iter_rows(min_row=5, values_only=True) if r[0]]
    held = {"tabs": len(wb.sheetnames), "checks": wb["Checks"]["C22"].value, "sources": len(ids("Sources")),
            "inputs": sum(r[7] in ("Reported", "Derived", "Assumed") for r in ids("Inputs"))}
    assert wb.defined_names["N_CHECKS"].attr_text.replace("'", "").replace("$", "") == "Checks!C22"
    said = {k: set(map(int, re.findall(rf"\b(\d+) {k}\b", "\n".join(t for t in shipped if "how the model is built" in t)))) for k in held}
    assert said == {k: {v} for k, v in held.items()}
    cited, total = map(int, re.search(r"cite (\d+) of the workbook's (\d+) sources", shipped[-1]).groups())
    assert total == held["sources"]
    listed = set(re.findall(r"\bS\d{2,}\b", shipped[-1]))
    assert len(listed) == cited
    assert set(re.findall(r"\bS\d{2,}\b", "\n".join(shipped))) == listed <= {r[0] for r in ids("Sources")}


def test_shipped_files_are_what_the_workbook_builds_now(shipped, tmp_path):
    assert text_of(build(tmp_path / "d.pptx")) == shipped
    assert text_of(build_onepager(tmp_path / "o.pptx")) == text_of(ONEPAGER)


def test_every_slide_has_a_source_and_no_missing_number(shipped):
    slides = list(Presentation(DECK).slides)
    assert len(slides) == 29
    for i, (s, t) in enumerate(zip(slides, shipped), start=1):
        assert not re.search(r"\bNone\b|\bnan\b", t), i
        assert i == 1 or any(sh.name == "Source" and sh.text_frame.text for sh in s.shapes), i
    assert len(Presentation(ONEPAGER).slides) == 1


def test_retired_claims_are_gone(shipped):
    for t in [*shipped, *text_of(ONEPAGER)]:
        assert not re.search(r"copy the design|not the returns|still beat gas", t)
        assert not re.search(r"Najran[^.;\n]*record low", t)


def test_workbook_charts_survive_recalculation():
    wb = load_workbook(MODEL)
    assert {ws.title: len(ws._charts) for ws in wb if ws._charts} == {
        "Sensitivity": 1, "Bridge": 1, "Oman": 1, "Credit": 1, "Backtest": 2, "Uncertainty": 1}
