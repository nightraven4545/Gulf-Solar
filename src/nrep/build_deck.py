"""Build the deck and one-pager from the recalculated workbook. Every number on a slide is read from the model."""

import itertools
import re
from collections import defaultdict
from pathlib import Path

from openpyxl import load_workbook
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import (
    XL_CHART_TYPE,
    XL_LABEL_POSITION,
    XL_LEGEND_POSITION,
    XL_MARKER_STYLE,
    XL_TICK_LABEL_POSITION,
)
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "model" / "NREP_Tariff_LCOE_Model.xlsx"
DECK = ROOT / "deck" / "NREP_Tariff_Replicability.pptx"
ONEPAGER = ROOT / "onepager" / "NREP_onepager.pptx"

INK, TEXT2, MUTED = RGBColor(0x1F, 0x2A, 0x36), RGBColor(0x52, 0x51, 0x4E), RGBColor(0x80, 0x86, 0x8C)
GRID, PALE, WHITE = RGBColor(0xD9, 0xDE, 0xE3), RGBColor(0xF1, 0xF3, 0xF5), RGBColor(0xFF, 0xFF, 0xFF)
AMBER, BLUE, TEAL, GREY = (RGBColor.from_string(h) for h in ("C2780B", "3A5FA8", "1A9A8A", "A3ACB5"))
AMBER_PALE, TEAL_PALE = RGBColor(0xF6, 0xE3, 0xC4), RGBColor(0xC9, 0xE8, 0xE3)
FONT = "Arial"
W, H = 13.333, 7.5


# ---------------------------------------------------------------- model access
class Model:
    def __init__(self, path=MODEL):
        self.wb = load_workbook(path, data_only=True)
        if self.wb["Cover"]["C6"].value is None:
            raise SystemExit("Model has no cached values; run `make model` first.")

    def ref(self, name):
        sheet, coord = self.wb.defined_names[name].attr_text.replace("'", "").replace("$", "").split("!")
        return self.wb[sheet], coord

    def __getitem__(self, name):
        ws, coord = self.ref(name)
        return ws[coord].value

    def rows(self, name):
        ws, coord = self.ref(name)
        return [[c.value for c in row] for row in ws[coord]]

    def table(self, sheet, header_row):
        ws = self.wb[sheet]
        head = [c.value for c in ws[header_row]]
        out = []
        for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
            if row[0] is None:
                break
            out.append(dict(zip(head, row)))
        return out


# ---------------------------------------------------------------- slide helpers
def font(run, size=14, bold=False, color=INK, italic=False):
    run.font.name, run.font.size, run.font.bold, run.font.italic = FONT, Pt(size), bold, italic
    run.font.color.rgb = color


def tidy(s):
    """Keep a number whole at a line end: a true minus sign (ranges such as 482-550 keep their hyphen), and no break before a unit."""
    s = re.sub(r"(?<![\w.%])-(?=\d)", "\N{MINUS SIGN}", s)
    return re.sub(r"(?<=\d) (?=(¢|GW|TWh|MW|GWh)\b|¢)|(?<=\bUSD) (?=\d)|(?<=\bOMR) (?=\d)", "\N{NO-BREAK SPACE}", s)


def text(slide, x, y, w, h, paras, size=14, color=INK, bold=False, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT,
         space_after=6, name=None):
    """paras: list of str or (str, dict) where dict can set size/bold/color/bullet."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    for i, p in enumerate(paras):
        s, opt = (p, {}) if isinstance(p, str) else p
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(opt.get("space_after", space_after))
        if opt.get("bullet"):
            pPr = para._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.22)))
            pPr.set("indent", str(-Inches(0.18)))
            bu = pPr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}buChar", {"char": "•"})
            pPr.append(bu)
        run = para.add_run()
        run.text = tidy(s)
        font(run, opt.get("size", size), opt.get("bold", bold), opt.get("color", color), opt.get("italic", False))
    return box


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        layout = self.prs.slide_layouts[5]  # Title Only
        ph = layout.placeholders[0]
        ph.left, ph.top, ph.width, ph.height = Inches(0.5), Inches(0.35), Inches(W - 1.0), Inches(0.95)
        self.layout = layout
        self.blank = self.prs.slide_layouts[6]
        self.n = 0

    def slide(self, title, source, notes="", tag=True, section=None):
        s = self.prs.slides.add_slide(self.layout)
        self.n += 1
        if section:
            text(s, 0.5, 0.07, 9.0, 0.3, [section], size=10, color=AMBER, bold=True)
        tf = s.shapes.title.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = tidy(title)
        tf.margin_left = Inches(0.05)  # line the title up with the text boxes below it
        font(r, 22, True, INK)
        text(s, 0.5, 6.88, 10.4, 0.45, [source], size=10, color=MUTED, name="Source")
        if tag:
            text(s, 10.95, 6.88, 1.6, 0.45, ["Preliminary, outside-in"], size=10, color=MUTED, align=PP_ALIGN.RIGHT)
        text(s, 12.55, 6.88, 0.3, 0.45, [str(self.n)], size=10, color=MUTED, align=PP_ALIGN.RIGHT)
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def dark(self, lines, notes=""):
        s = self.prs.slides.add_slide(self.blank)
        self.n += 1
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = INK
        text(s, 0.9, 2.2, 11.5, 3.5, lines, color=WHITE)
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s


def style_chart(chart, legend=False, size=11):
    chart.font.name, chart.font.size = FONT, Pt(size)
    chart.font.color.rgb = TEXT2
    chart.has_title = False
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(size)


def quiet_axes(chart, val_fmt=None, val_min=None, val_max=None, gridlines=True):
    va = chart.value_axis
    va.has_major_gridlines = gridlines
    if gridlines:
        va.major_gridlines.format.line.color.rgb = GRID
        va.major_gridlines.format.line.width = Pt(0.75)
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(11)
    va.tick_labels.font.color.rgb = TEXT2
    if val_fmt:
        va.tick_labels.number_format, va.tick_labels.number_format_is_linked = val_fmt, False
    if val_min is not None:
        va.minimum_scale = val_min
    if val_max is not None:
        va.maximum_scale = val_max
    ca = chart.category_axis
    ca.format.line.color.rgb = GRID
    ca.tick_labels.font.size = Pt(11)
    ca.tick_labels.font.color.rgb = INK
    ca.has_major_gridlines = False
    ca._element.txPr.bodyPr.set("rot", "0")  # wrap long names instead of tilting them


def fill(series_or_point, rgb):
    f = series_or_point.format.fill
    f.solid()
    f.fore_color.rgb = rgb
    series_or_point.format.line.fill.background()


def hide(series):
    series.format.fill.background()
    series.format.line.fill.background()


def label(point, s, size=11, color=INK, pos=None, bold=False):
    dl = point.data_label
    tf = dl.text_frame
    tf.text = tidy(s)
    tf._txBody.bodyPr.set("wrap", "none")
    for r in tf.paragraphs[0].runs:
        font(r, size, bold, color)
    if pos is not None:
        dl.position = pos


def add_chart(slide, kind, data, x, y, w, h):
    frame = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), data)
    frame._element.nvGraphicFramePr.cNvPr.set("descr", f"Chart: {slide.shapes.title.text_frame.text}")
    return frame.chart


def cents(v, d=2):
    return f"{v:.{d}f}¢"


def floating(slide, cats, lows, highs, colors, x, y, w, h, fmt, vmin, vmax, labels=None, horizontal=True,
             gap=60, label_color=INK, label_on_base=False, label_outside=False, unit=None):
    """Stacked bar with an invisible base series: draws lows..highs per category. label_outside puts the text past the bar's end
    on a third invisible series, so short bars stay readable."""
    if horizontal:  # bar charts plot bottom-up; reverse the data so the first item sits on top
        cats, lows, highs, colors = cats[::-1], lows[::-1], highs[::-1], colors[::-1]
        labels = labels[::-1] if labels else labels
        label_color = label_color[::-1] if isinstance(label_color, list) else label_color
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series("base", lows)
    cd.add_series("span", [hi - lo for lo, hi in zip(lows, highs)])
    if label_outside:
        cd.add_series("label", [(vmax - vmin) * 0.02 if lo else 0 for lo in lows] if not horizontal else [vmax - hi for hi in highs])
    kind = XL_CHART_TYPE.BAR_STACKED if horizontal else XL_CHART_TYPE.COLUMN_STACKED
    ch = add_chart(slide, kind, cd, x, y, w, h)
    style_chart(ch)
    quiet_axes(ch, fmt, vmin, vmax)
    plot = ch.plots[0]
    plot.gap_width, plot.overlap = gap, 100
    hide(plot.series[0])
    span = plot.series[1]
    for i, c in enumerate(colors):
        fill(span.points[i], c)
    if label_outside:
        hide(plot.series[2])
    if labels:
        for i, s in enumerate(labels):
            if label_outside and (horizontal or lows[i]):
                label(plot.series[2].points[i], s, pos=XL_LABEL_POSITION.INSIDE_BASE)
            elif label_on_base:
                label(plot.series[0].points[i], s, pos=XL_LABEL_POSITION.INSIDE_END)
            else:
                label(span.points[i], s, color=label_color[i] if isinstance(label_color, list) else label_color,
                      pos=XL_LABEL_POSITION.CENTER)
    if unit:
        ch.value_axis.major_unit = unit
    return ch


def waterfall(slide, wf, x, y, w, h, size=11):
    """The Bridge tab from IRENA's average to Najran's tariff, largest step first."""
    start, mid, end = wf["IRENA global average 2025"], wf["Najran, real equivalent"], wf["Najran awarded tariff"]
    steps = sorted([("Energy yield", wf["Energy yield"]), ("Return accepted", wf["Return accepted (and life)"]),
                    ("Capex", wf["Capex"]), ("O&M", wf["O&M"])], key=lambda s: s[1])
    cats, lows, highs, labs, run = ["IRENA 2025"], [0], [start], [f"{start:.1f}"], start
    for name, v in steps:
        cats.append(name)
        lows.append(run + v)
        highs.append(run)
        labs.append(f"{v:.1f}")
        run += v
    ch = floating(slide, cats + ["Najran, real", "Inflation", "Najran bid"], lows + [0, mid, 0],
                  highs + [mid, end, end], [INK] + [AMBER] * 4 + [INK, GREY, INK], x, y, w, h, '"$"0', 0, 48,
                  labels=labs + [f"{mid:.1f}", f"+{end - mid:.1f}", f"{end:.1f}"], horizontal=False, gap=45,
                  label_color=WHITE, label_outside=True)
    ch.category_axis.tick_labels.font.size = Pt(size)
    return ch


def table(slide, rows, x, y, w, col_w, size=12, head_fill=INK, row_h=0.38, fills=None):
    t = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w),
                               Inches(row_h * len(rows))).table
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.06)
            c.margin_top = c.margin_bottom = Inches(0.03)
            c.text = ""
            r = c.text_frame.paragraphs[0].add_run()
            r.text = tidy(str(v))
            c.fill.solid()
            if i == 0:
                c.fill.fore_color.rgb = head_fill
                font(r, size, True, WHITE)
            else:
                c.fill.fore_color.rgb = (fills or {}).get((i, j), WHITE if i % 2 else PALE)
                font(r, size, False, INK)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
    return t


# ---------------------------------------------------------------- deck
HEADLINE = ("At its first large solar plant Oman already got a Saudi-style thin return; what it lacks is Saudi contract design: "
            "1 GW lots and 25-year contracts")
SEC_A, SEC_B, SEC_C = ("A  What Saudi Arabia built, and what it is worth", "B  What the bids imply", "C  What it means for Oman")
AS_WORD = {"document": "official document", "press": "press report"}


def counts(m):
    """What the workbook holds. tests/test_deck.py checks that the shipped slides quote these."""
    rows = lambda tab: [r for r in m.wb[tab].iter_rows(min_row=5, values_only=True) if r[0]]
    return {"tabs": len(m.wb.sheetnames), "checks": m["N_CHECKS"], "sources": len(rows("Sources")),
            "inputs": sum(r[7] in ("Reported", "Derived", "Assumed") for r in rows("Inputs"))}


def month_name(iso):
    y, mth = iso.split("-")[:2]
    return f"{['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][int(mth) - 1]} {y}"


def bullets(slide, x, y, w, h, head, items, size=14, color=INK):
    return text(slide, x, y, w, h, [(head, {"bold": True, "color": color})] + [(b, {"bullet": True}) for b in items], size=size)


def callout(slide, x, y, w, h, body, size=14, fill_rgb=AMBER_PALE, bold=True):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_rgb
    shp.line.fill.background()
    shp.shadow.inherit = False
    text(slide, x + 0.12, y + 0.05, w - 0.24, h - 0.1, body if isinstance(body, list) else [body], size=size, bold=bold,
         anchor=MSO_ANCHOR.MIDDLE, space_after=2)


def stats_column(slide, items, x, y, w, step, big=30):
    for i, (value, small, c) in enumerate(items):
        text(slide, x, y + i * step, w, 0.6, [(value, {"size": big, "bold": True, "color": c})])
        text(slide, x, y + i * step + 0.58, w, step - 0.6, [small], size=12, color=TEXT2)


def oman_facts(m):
    """Numbers the deck and the one-pager both quote, and the orderings their wording relies on."""
    o = {"cases": m.rows("OMN_CASES"), "gas": m["OMN_AVOIDED_GAS"], "spot": m["OMN_SPOT"], "lng": m["OMN_AVOIDED_LNG"],
         "unc": {r[0]: r[2:] for r in m.rows("UNC_TABLE")}}
    o["today"], o["scale"], o["design"], o["cover"], o["thin"] = (r[16] for r in o["cases"])
    o["r_today"], o["r_design"], o["r_gas"] = (m.rows(f"UNC_{k}")[0] for k in ("OMN_CASE1", "OMN_CASE3", "GAS"))
    o["save"] = m.rows("UNC_SAVE_DESIGN")[0]
    o["odds_today"], o["odds_design"] = m.rows("UNC_MARGIN1")[0][6], m.rows("UNC_MARGIN3")[0][6]
    o["moves"] = m.rows("OMN_MOVES")
    o["no_saving"], o["today_om"] = m["OMN_CASE3_OM"], m["OMN_CASE1_OM"]  # O&M stuck at Ibri II's; O&M already at the Saudi level
    o["today_now"], o["no_saving_now"] = m["DRV_OMN1_NOW"], m["DRV_OMN3_NOW_OM"]  # with today's module price and freight on top
    o["odds_no_saving"] = m.rows("UNC_MARGIN3_OM")[0][6]
    assert o["design"] < o["no_saving"] < o["no_saving_now"] < o["gas"] < o["today"], "the headline no longer follows from the model"
    assert abs(o["save"][0] - o["moves"][0][2] - o["moves"][1][2]) < 0.01
    return o


def ranged(r, d=2):
    return f"{r[1]:.{d}f} to {r[3]:.{d}f}"


def build(path=DECK):
    m = Model()
    eng, tr, o, n = m.table("Engine", 4), m.table("Tracker", 4), oman_facts(m), counts(m)
    inp = {r[0]: r for r in m.wb["Inputs"].iter_rows(min_row=5, values_only=True) if r[0]}
    tg = {r[0]: r for r in m.rows("TARGETS")}
    najran = next(r for r in eng if r["ID"] == "NAJRAN")
    kd, gas = m["KD_KSA_AWARD"], o["gas"]
    d = Deck()

    t_naj, real_naj, irr_naj = m["T_NAJRAN"], m["REAL_NAJRAN"], m["IRR_NAJRAN"]
    disc25, req_naj = m["CX_DISCLOSED_2025"], najran["Required tariff at base capex (USc)"]
    wf, ob = dict(m.rows("WATERFALL")), {r[0]: r[1] for r in m.rows("OMN_BRIDGE")}
    ksa = [r for r in tr if r["Country"] == "KSA"]
    ksa_pv = [r for r in ksa if r["Tech"] == "PV" and r["Tariff basis"] != "pending"]
    gw = lambda f: sum(r["MWac"] for r in ksa_pv if f(r)) / 1000
    gw_sppc, gw_pif = gw(lambda r: r["Track"] == "SPPC"), gw(lambda r: r["Track"] == "PIF")
    round_gw = lambda k: sum(r["MWac"] for r in ksa if r["Round"] == k and r["Tech"] == "PV") / 1000
    gap = wf["IRENA global average 2025"] - wf["Najran, real equivalent"]
    share = lambda k: -wf[k] / gap
    tor_map = {r[0]: r for r in m.rows("TORNADO")}
    lo_hi = lambda k: (m[f"{k}_LO"], m[f"{k}_HI"])
    omn_pv = [r for r in tr if r["Country"] == "Oman" and r["Tech"] in ("PV", "PV+BESS")]
    omn_leads = list(dict.fromkeys(x for r in sorted(omn_pv, key=lambda r: str(r["Date"])) for x in r["Lead sponsor"].split(" / ")))
    omn_ppa = [int(r["PPA yrs"]) for r in omn_pv if r["PPA yrs"]]
    shuaibah = next(r for r in eng if r["ID"] == "SHUAIBAH1")
    bt = {r[0]: r for r in m.rows("BT_RETURNS")}
    ibri15, ibri30 = bt["Ibri II, 15-year contract"], bt["Ibri II, extended to 30 years"]
    naj25, naj30 = bt["Najran, 25-year contract"], bt["Najran, extended to 30 years"]

    # Title --------------------------------------------------------------
    d.dark([
        ("Can Oman match Saudi Arabia's record solar tariffs?", {"size": 34, "bold": True, "color": WHITE}),
        ("What drives a 1.1 ¢/kWh bid, what Oman has already copied, and what it has not",
         {"size": 20, "color": WHITE, "space_after": 30}),
        (f"Outside-in analysis on public data · {month_name(str(m['ASOF']))}", {"size": 14, "color": GREY}),
    ], notes="Case: a Gulf utility (Oman's single buyer, Nama PWP) asks whether Saudi tariffs can be copied. "
             "Everything here is built from public data; the Excel model carries every number and source.")

    # Executive summary ---------------------------------------------------
    s = d.slide(HEADLINE, "Source: model Cover, Oman, Backtest and Uncertainty tabs; ACWA Power accounts (S114, S115); Nama PWP (S84, S140); "
                          "SPPC awards (S14); IRENA Renewable Power Generation Costs in 2025 (S21). P10 to P90 from 10,000 simulated draws",
                notes="Lead with the answer, then say what it rests on. Three sections follow, one for each part of the argument.")
    lines = [
        ("Question", (f"Saudi Arabia has signed {gw_sppc + gw_pif:.0f} GW of utility solar since 2018, most of it below 2 ¢/kWh. Can Oman get "
                     "the same prices?")),
        ("A. Saudi record", (f"Shuaibah 1 set the low at {shuaibah['Tariff USc/kWh']:.2f} ¢ in 2021; Najran came back to {t_naj:.2f} ¢ in 2025. "
                            f"The {m['IMP_OP_GW']:.1f} GW counted as installed would free about {m['IMP_OP_KBD']:.0f} kb/d of oil.")),
        ("B. Why so low", (f"Sun and cheap hardware explain {share('Energy yield') + share('Capex'):.0%} of the gap to the global average. "
                          f"Thin returns explain {share('Return accepted (and life)'):.0%}: Najran earns {irr_naj:.1%} before leverage.")),
        ("C. Oman's return", (f"Ibri II's filed accounts imply {m['BT_REV_C']:.2f} ¢ and a {m['BT_IRR_PPA']:.1%} return over its contract. "
                             "The thin return is already there.")),
        ("C. Oman's design", (f"At commercial returns solar costs {o['today']:.2f} ¢ today against {gas:.2f} ¢ for gas fuel. 1 GW lots and "
                             f"25-year contracts bring it to {o['design']:.2f} ¢.")),
        ("Weakest point", (f"The return finding is one plant, awarded in 2019 and priced from its accounts, not its contract. Over a 30-year life "
                          f"it earns {m['BT_IRR_LIFE']:.1%}.")),
    ]
    y = 1.5
    for head, body in lines:
        c = AMBER if head[:2] in ("A.", "B.") else TEAL if head[:2] == "C." else INK
        text(s, 0.5, y, 2.1, 0.8, [(head, {"bold": True, "color": c})], size=14)
        text(s, 2.6, y, 6.5, 0.85, [body], size=14)
        y += 0.88
    stats_column(s, [
        (cents(o["today"]), f"Oman today, commercial returns (P10 to P90 {ranged(o['r_today'])})", INK),
        (cents(gas), "Gas fuel at the regulated price", TEXT2),
        (cents(o["design"]), f"Oman with 1 GW lots and 25-year contracts (P10 to P90 {ranged(o['r_design'])})", TEAL),
        (f"USD {o['save'][0]:.0f}m", f"a year saved by 2031 (P10 to P90 {ranged(o['save'], 0)})", TEAL),
    ], 9.5, 1.45, 3.35, 1.32)

    # Programme ----------------------------------------------------------
    n35 = sum(r["PPA yrs"] == 35 for r in ksa_pv)
    s = d.slide(f"Saudi Arabia has contracted {gw_sppc + gw_pif:.0f} GW of utility solar through two buying tracks, "
                f"{gw_pif / (gw_pif + gw_sppc):.0%} of it negotiated with ACWA Power and its state-backed partners",
                "Source: model Tracker tab; SPPC, ACWA Power, Masdar and trade press releases (S03, S08, S12, S14, S15, S20); official "
                f"statistics (S113). PV only, plants of 150 MW and above; Round 7 ({round_gw('R7'):.1f} GW) and Round 8 ({round_gw('R8'):.1f} GW) not yet awarded",
                notes="SPPC runs competitive rounds; PIF projects are negotiated with ACWA Power, Badeel (PIF) and SAPCO (Aramco). "
                      "Both sell to SPPC.", section=SEC_A)
    by = defaultdict(lambda: [0.0, 0.0])
    for r in ksa_pv:
        by[int(str(r["Date"])[:4])][0 if r["Track"] == "SPPC" else 1] += r["MWac"] / 1000
    years = list(range(min(by), max(by) + 1))
    cd = CategoryChartData()
    cd.categories = [str(yr) for yr in years]
    cd.add_series("SPPC competitive tenders", [by[yr][0] for yr in years])
    cd.add_series("PIF bilateral (ACWA Power, Badeel, SAPCO)", [by[yr][1] for yr in years])
    ch = add_chart(s, XL_CHART_TYPE.COLUMN_STACKED, cd, 0.5, 1.5, 8.4, 5.2)
    style_chart(ch, legend=True)
    quiet_axes(ch, '0" GW"')
    ch.plots[0].gap_width, ch.plots[0].overlap = 55, 100
    fill(ch.plots[0].series[0], AMBER)
    fill(ch.plots[0].series[1], BLUE)
    for i, yr in enumerate(years):
        for k in (0, 1):
            if by[yr][k] >= 0.6:  # shorter segments have no room for a label
                label(ch.plots[0].series[k].points[i], f"{by[yr][k]:.1f}", color=WHITE, pos=XL_LABEL_POSITION.CENTER, bold=True)
    bullets(s, 9.3, 1.6, 3.5, 5, "How the two tracks differ", [
        "SPPC tenders: open rounds, lowest levelised tariff wins, results published",
        "PIF track: negotiated directly. Few tariffs were announced; for the rest the only price is the statistics office's production cost",
        f"Same buyer, flat price per kWh, riyal pegged to the dollar. Contracts run 25 years, and 35 for {n35} plants signed from 2021 to 2023",
        f"Next: Round 7 bids ({round_gw('R7'):.1f} GW) are in; Round 8 ({round_gw('R8'):.1f} GW of solar) has qualified its bidders"])

    # Tariff history -------------------------------------------------------
    irena, irena_k = m["IRENA_LCOE"] / 10, m["IRENA_LCOE_KSA"] / 10
    since = [r["Tariff USc/kWh"] for r in eng if r["Country"] == "KSA" and str(r["Date"]) >= "2021"]
    s = d.slide(f"Saudi solar set the record low of {min(since):.2f} ¢ in 2021 and came back to {t_naj:.2f} ¢ in 2025; every award since 2021 is "
                f"below {max(since) + 0.01:.1f} ¢",
                "Source: model Tracker and Engine tabs; IRENA (S21), weighted-average cost of plants commissioned in 2025, real USD. Tariffs are "
                "flat nominal USc/kWh; where no tariff was published the dot is the statistics office's production cost (S113) or the lowest bid",
                notes="Each dot is an award. Saudi tariffs rose in 2022 and 2023 with module prices and interest rates; falling module prices "
                      "brought them back. Najran is the second-lowest solar tariff on record; Shuaibah 1 is the lowest.", section=SEC_A)
    xy = XyChartData()
    groups = [("SPPC tenders", lambda r: r["Track"] == "SPPC", AMBER), ("PIF bilateral", lambda r: r["Track"] == "PIF", BLUE),
              ("UAE and Qatar tenders", lambda r: r["Country"] != "KSA", GREY)]
    pts = {}
    for name, f, _ in groups:
        ser = xy.add_series(name)
        pts[name] = [r for r in eng if f(r)]
        for r in pts[name]:
            ds = str(r["Date"])
            ser.add_data_point(int(ds[:4]) + (int(ds[5:7]) - 1) / 12 if len(ds) > 4 else int(ds) + 0.5, r["Tariff USc/kWh"])
    ser = xy.add_series("IRENA 2025 average cost")
    ser.add_data_point(2025.5, irena)
    ser.add_data_point(2025.5, irena_k)
    ch = add_chart(s, XL_CHART_TYPE.XY_SCATTER, xy, 0.5, 1.5, 9.0, 5.25)
    style_chart(ch, legend=True)
    quiet_axes(ch, '0.0"¢"', 0, 5)
    ch.category_axis.minimum_scale, ch.category_axis.maximum_scale = 2017, 2027
    ch.category_axis.tick_labels.number_format, ch.category_axis.tick_labels.number_format_is_linked = "0", False
    ch.category_axis.major_unit = 1
    for ser, (_, _, c) in zip(ch.plots[0].series, groups + [(None, None, INK)]):
        ser.format.line.fill.background()
        ser.marker.style = XL_MARKER_STYLE.CIRCLE if c != INK else XL_MARKER_STYLE.DIAMOND
        ser.marker.size = 9
        ser.marker.format.fill.solid()
        ser.marker.format.fill.fore_color.rgb = c
        ser.marker.format.line.color.rgb = WHITE
    for i, r in enumerate(pts["SPPC tenders"]):
        if r["ID"] in ("NAJRAN", "SHUAIBAH1", "SAKAKA"):
            label(ch.plots[0].series[0].points[i], f"{r['Project']} {r['Tariff USc/kWh']:.2f}¢", bold=r["ID"] == "SHUAIBAH1",
                  pos=XL_LABEL_POSITION.RIGHT if r["ID"] == "SAKAKA" else XL_LABEL_POSITION.BELOW)
    lab = ch.plots[0].series[3]
    label(lab.points[0], f"Global {irena:.1f}¢", pos=XL_LABEL_POSITION.LEFT)
    label(lab.points[1], f"Saudi {irena_k:.1f}¢", pos=XL_LABEL_POSITION.LEFT)
    bullets(s, 9.8, 1.6, 3.0, 5, "What the dots say", [
        "Saudi Arabia set the floor in 2021 and came close to it again in 2025",
        "Tariffs rose in 2022 and 2023 with module prices and interest rates, then fell back",
        "UAE and Qatar awards since 2019 sit inside the Saudi range",
        f"A flat price loses value every year: in constant money Najran is worth {real_naj:.2f} ¢, the figure to set against IRENA's {irena_k:.1f} ¢"])

    # Map ------------------------------------------------------------------
    y_by = {r["ID"]: r["PVGIS yield kWh/kWp-yr"] for r in m.table("Yield", 4)}
    s = d.slide(f"Saudi Arabia's best sun is inland and in the north-west: Najran beats {m['GRID_NAJRAN_BEATS']:.0%} of Saudi sites, while "
                f"Oman's Ibri would beat only {m['GRID_IBRI_BEATS_SAU']:.0%} of them",
                f"Source: PVGIS 5.3 single-axis tracked yield at {m['GRID_CELLS']:.0f} points (S35); projects and tariffs from the model Tracker and "
                "Engine tabs; borders from Natural Earth. Several sites are placed at the nearest town or province, not the plant",
                notes="Each cell is a PVGIS query for a horizontal single-axis tracker. The Round 6 plants with the best and worst sites are "
                      "about 300 km apart. Oman's best resource is in Dhofar, far from the northern grid.", section=SEC_A)
    pic = s.shapes.add_picture(str(ROOT / "docs" / "map.png"), Inches(0.5), Inches(1.4), height=Inches(5.35))
    pic._element.nvPicPr.cNvPr.set("descr", "Map of tracked solar yield in Saudi Arabia and Oman with awarded and planned plants")
    bullets(s, 7.7, 1.6, 5.1, 5.1, "What the map says", [
        (f"Yield runs from {m['GRID_SAU_MIN']:,.0f} to {m['GRID_SAU_MAX']:,.0f} kWh/kWp a year across Saudi Arabia: highest in the north-west, "
        "lowest over the south-western mountains and in the north-east"),
        (f"Round 6 spans the range: Najran ({y_by['NAJRAN']:,.0f}) beats {m['GRID_NAJRAN_BEATS']:.0%} of Saudi cells, coastal Samtah "
        f"({y_by['SAMTAH']:,.0f}) only {m['GRID_SAMTAH_BEATS']:.0%}"),
        (f"Oman's best cells, inland in Dhofar ({m['GRID_OMN_MAX']:,.0f}), match Najran but sit far from northern demand; Ibri "
        f"({y_by['IBRI3']:,.0f}) beats {m['GRID_IBRI_BEATS_OMN']:.0%} of Oman's cells"),
        f"Sun is the small part of Oman's gap: {ob['Resource']:.2f} ¢ of {ob['Oman at hurdle returns'] - ob['KSA at hurdle returns']:.1f} ¢ (section C)"])

    # What changed ---------------------------------------------------------
    yr = {int(r[0]): r for r in m.rows("CHANGES_TABLE")}
    r21, r25 = yr[2021], yr[2025]
    per_pt = (tor_map["SWAP10_DEC25"][2] - tor_map["SWAP10_DEC25"][1]) / ((m["SWAP10_DEC25_HI"] - m["SWAP10_DEC25_LO"]) * 100)
    per_usd = (tor_map["CAPEX"][2] - tor_map["CAPEX"][1]) / (m["CAPEX_HI"] - m["CAPEX_LO"])
    d_rate, d_cx = (r25[1] - r21[1]) * 100, r25[3] - r21[3]
    assert -d_cx * per_usd > d_rate * per_pt
    s = d.slide(f"From 2021 to 2025 dollar rates rose {d_rate:.1f} points and disclosed costs fell {-d_cx / r21[3]:.0%}: cheaper hardware "
                "more than paid for dearer money",
                "Source: model Changes tab; US 10-year Treasury annual averages (S50) stand in for riyal rates under the dollar peg; tariffs from the "
                "Tracker tab; disclosed cost by award year from the Capex tab (S113, S114, S18). Effects use the slopes on the Sensitivity tab",
                notes="Rates moved first: tariffs rose in 2022 and 2023 while costs were still high. From 2024 cheaper modules and trackers "
                      "pulled costs down faster than rates rose, and tariffs followed.", section=SEC_A)
    panels = [("US 10-year Treasury, annual average", 1, "0.0%", BLUE, lambda v: f"{v:.1%}"),
              ("Average Saudi PV tariff awarded (¢/kWh)", 2, "0.00", AMBER, lambda v: f"{v:.2f}"),
              ("Disclosed Saudi cost by award year (USD/kWac)", 3, "#,##0", GREY, lambda v: f"{v:.0f}")]
    for i, (head, k, fmt, c, f_) in enumerate(panels):
        x = 0.5 + i * 4.2
        vals = [yr[y_][k] for y_ in yr]
        text(s, x, 1.5, 4.1, 0.4, [(head, {"bold": True})], size=13)
        cd = CategoryChartData()
        cd.categories = [str(y_) for y_ in yr]
        cd.add_series(head, vals)
        ch = add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, cd, x, 1.9, 3.9, 3.7)
        style_chart(ch, size=10)
        quiet_axes(ch, fmt, 0, max(v for v in vals if v) * 1.2, gridlines=False)
        ch.value_axis.visible = False
        ch.category_axis.tick_labels.font.size = Pt(10)
        ch.plots[0].gap_width = 45
        ser = ch.plots[0].series[0]
        fill(ser, c)
        for j, v in enumerate(vals):
            if v:
                label(ser.points[j], f_(v), size=10, pos=XL_LABEL_POSITION.OUTSIDE_END)
    text(s, 0.5, 5.75, 12.3, 1.05, [
        ((f"At Najran's site each point on the swap rate adds about {per_pt:.2f} ¢, so the rise since 2021 is worth about {d_rate * per_pt:.2f} ¢. "
         f"The fall in disclosed cost takes off about {-d_cx * per_usd:.2f} ¢. Rates have risen again since the last award: section B prices that."),
         {"bold": True})], size=14)

    # Saudi targets against delivery -----------------------------------------
    hi, lo, old, bess, cap = (tg[k] for k in ("KSA_GW130", "KSA_GW100", "KSA_GW273", "KSA_BESS48", "KSA_CAP50"))
    s = d.slide(f"Saudi Arabia must build {lo[12] / lo[13]:.0f} to {hi[12] / hi[13]:.0f} times faster than in 2025 to reach its 2030 range: it added "
                f"{lo[13]:.1f} GW that year and needs {lo[12]:.1f} to {hi[12]:.1f} GW a year",
                "Source: model Plans and Changes tabs; statistics office (S113); Ministry of Energy and KAPSARC, reported by press (S166, S45, S179); 2019 "
                "programme plan (S157); Round 8 notice (S150); storage goal and delivery (S165, S161); forecast (S45). Solar and wind, GW AC",
                notes="Contracted is not connected. Tariffs have stopped being the constraint; grid and construction have not. The 100 to 130 GW "
                      "range comes from speeches and press, not a published plan, and is stated as subject to demand growth.", section=SEC_A)
    cats = ["Added in 2025", f"Needed a year for {lo[5]:.0f} GW", f"Needed a year for {hi[5]:.0f} GW"]
    vals = [lo[13], lo[12], hi[12]]
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series("GW a year", vals)
    text(s, 0.5, 1.5, 5.4, 0.4, [("Renewables, GW a year", {"bold": True})], size=14)
    ch = add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, cd, 0.5, 1.9, 5.4, 3.75)
    style_chart(ch, size=12)
    quiet_axes(ch, "0", 0, max(vals) * 1.15, gridlines=False)
    ch.value_axis.visible = False
    ch.plots[0].gap_width = 60
    for i, c in enumerate([AMBER, GREY, GREY]):
        fill(ch.plots[0].series[0].points[i], c)
        label(ch.plots[0].series[0].points[i], f"{vals[i]:.1f}", size=14, pos=XL_LABEL_POSITION.OUTSIDE_END, bold=True)
    set_in = lambda r: re.findall(r"20\d\d", r[3])[-1]
    rows = [["Goal", "Set in", "Latest", "Verdict", "Goal comes from"],
            [f"{old[5]:.1f} GW by {old[7]}", set_in(old), f"{old[10]:.1f} GW in {old[11]}", old[14].capitalize(), AS_WORD[old[16]]],
            [f"{hi[5]:.0f} GW by {hi[7]}", set_in(hi), f"{hi[10]:.1f} GW in {hi[11]}", hi[14].capitalize(), AS_WORD[hi[16]]],
            [f"About {cap[5]:.0f}% of capacity by {cap[7]}", set_in(cap), f"{cap[10]:.1f}% in {cap[11]}", cap[14].capitalize(), AS_WORD[cap[16]]],
            [f"{bess[5]:.0f} GWh of batteries by {bess[7]}", set_in(bess), f"{bess[10]:.0f} GWh in {bess[11]}", bess[14].capitalize(), AS_WORD[bess[16]]]]
    table(s, rows, 6.3, 1.55, 6.5, [2.05, 0.75, 1.4, 0.9, 1.4], size=12, row_h=0.55,
          fills={(i, 3): (TEAL_PALE if r[3] in ("On pace", "Met") else AMBER_PALE) for i, r in enumerate(rows) if i})
    bullets(s, 6.3, 4.55, 6.5, 2.2, "What this means for a buyer copying the programme", [
        (f"{m['KSA_COMMISSION_2026']:.0f} GW is due in 2026, so this year should be faster. KAPSARC's installed count appears to include it already. One "
        f"forecaster puts 2030 at {m['KSA_FORECAST_2030']:.0f} GW"),
        "The goal has moved from a share of energy to a share of capacity, storage included",
        "A record tariff is worth nothing until the plant is connected"])
    callout(s, 0.5, 5.8, 5.4, 0.9, "Batteries are the exception: the pace needed and the pace achieved are both "
                                   f"{bess[12]:.0f} GWh a year")

    # Economic impact ------------------------------------------------------
    op, ct = ({k: m[f"IMP_{f}_{k}"] for k in ("GW", "KBD", "SHARE", "VALUE", "VALUE_HI", "COST", "RATIO", "CO2")} for f in ("OP", "CT"))
    kbd = m.rows("UNC_KBD")[0]
    s = d.slide(f"The {op['GW']:.1f} GW of installed solar would free about {op['KBD']:.0f} kb/d of oil in a full year, worth {op['RATIO']:.1f} times what the "
                "power costs; each new plant frees less than the last",
                f"Source: model Impact tab. Heat rate {m['HR_OIL']:.0f} MMBtu/MWh (assumed, S56); oil burn {m['KSA_OIL_BURN_2025']:.0f} kb/d of crude and "
                f"fuel oil in 2025; Brent USD {m['BRENT']:.0f}, severe case {m['BRENT_HI']:.0f} (S73, S32), less USD {m['OIL_DISC']:.0f}. Installed: KAPSARC, August 2026 (S45). Assumed: "
                f"{m['LIQ_SHARE']:.0%} of the first plant's output displaces oil, and {m['DAY_SHARE']:.0%} of oil is burned in daylight",
                notes="Why Saudi Arabia accepts any of this: solar lets it export oil it would otherwise burn. The ratio falls as the fleet "
                      "grows, because solar uses up the oil burned in daylight.", section=SEC_A)
    cd = CategoryChartData()
    cd.categories = [f"Installed solar ({op['GW']:.1f} GW)", f"All contracted utility PV ({ct['GW']:.1f} GW)"]
    cd.add_series("Tariffs paid", [op["COST"], ct["COST"]])
    cd.add_series(f"Oil freed at Brent USD {m['BRENT']:.0f}", [op["VALUE"], ct["VALUE"]])
    cd.add_series(f"Oil freed at Brent USD {m['BRENT_HI']:.0f} (severe Hormuz case)", [op["VALUE_HI"], ct["VALUE_HI"]])
    text(s, 0.5, 1.45, 7.6, 0.35, [("USD bn a year", {"bold": True})], size=14)
    ch = add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, cd, 0.5, 1.8, 7.6, 4.95)
    style_chart(ch, legend=True)
    quiet_axes(ch, "0", 0, ct["VALUE_HI"] * 1.12, gridlines=False)
    ch.value_axis.visible = False
    ch.plots[0].gap_width, ch.plots[0].overlap = 60, -5
    for ser, c in zip(ch.plots[0].series, [GREY, AMBER, AMBER_PALE]):
        fill(ser, c)
        for j in range(2):
            label(ser.points[j], f"${ser.values[j]:.1f}bn", pos=XL_LABEL_POSITION.OUTSIDE_END)
    stats_column(s, [
        (f"{op['KBD']:.0f} → {ct['KBD']:.0f} kb/d", f"Oil freed: installed fleet (P10 to P90 {ranged(kbd, 0)}), then all contracted PV", AMBER),
        (f"{op['SHARE']:.0%} → {ct['SHARE']:.0%}", "Share of the crude and fuel oil burned in 2025", AMBER),
        (f"{op['RATIO']:.1f}x → {ct['RATIO']:.1f}x", "Oil value per dollar of tariff", AMBER),
        (f"{op['CO2']:.0f} → {ct['CO2']:.0f} Mt", "CO2 avoided a year", AMBER)], 8.5, 1.45, 4.3, 1.12, big=26)
    text(s, 8.5, 5.95, 4.3, 0.85, [(f"Assumes each barrel is exported. The {op['GW']:.1f} GW appears to include plants due in 2026, so some may not run yet. "
                                   f"Beyond the contracted fleet, a new plant frees oil with {m['IMP_CT_NEXT_SHARE']:.0%} of its output.")], size=12, color=TEXT2)

    # Shapley waterfall --------------------------------------------------
    s = d.slide(f"About a third of the gap between the global average and Najran is return its sponsor gave up: "
                f"USD {-wf['Return accepted (and life)']:.0f} of {gap:.0f}/MWh, about as much as the better sun",
                "Source: model Bridge tab. Both ends on IRENA's basis (S21): real, per kWdc, pre-tax, no degradation. Each bar is the driver's average "
                f"effect over all 24 orders of change (Shapley). Najran capex at USD {m['CAPEX']:.0f}/kWac",
                notes="The method does not depend on the order of the bars. Energy and capex are things a buyer can find or tender for. "
                      "The return bar is what sponsors gave up.", section=SEC_B)
    waterfall(s, wf, 0.5, 1.5, 8.8, 5.2)
    bullets(s, 9.6, 1.6, 3.2, 5, "Reading the bridge", [
        f"Sun and hardware cost together: {share('Energy yield') + share('Capex'):.0%} of the gap",
        (f"Return accepted: {share('Return accepted (and life)'):.0%}. Najran's price implies a real return of {m['BR_RATE_B']:.1%}, against "
        f"{m['BR_RATE_A']:.1%} in IRENA's average"),
        "The grey bar adds inflation back: a flat price in dollars of the day looks higher than a cost in constant money"])

    # Value chain ----------------------------------------------------------
    vcd = {r[0]: r[1] for r in m.rows("VC_STACK")}
    pre, left, req = m["VC_PRE_FIN"], m["VC_LEFT"], m["VC_TOTAL"]
    ret, tax = vcd["Return on capital at the hurdle WACC"], vcd["Tax and Zakat"]
    parts = [("Modules", ["Modules"]), ("Single-axis trackers", ["Single-axis trackers"]), ("Inverters and MV", ["Inverters and MV"]),
             ("Balance of system, civils, freight", ["Electrical BoS and civils", "Freight and duties"]),
             ("EPC margin, development, fees", ["Installation and EPC margin", "Development and owner's costs", "Financing fees and IDC"]),
             ("O&M over 25 years", ["O&M (25 years)"])]
    s = d.slide(f"Najran costs about {pre:.2f} ¢ to build and run before any return; its {t_naj:.2f} ¢ bid leaves {left:.2f} ¢ for lenders, "
                f"equity and tax, against {ret + tax:.2f} ¢ at a commercial return",
                f"Source: model Value_chain tab. Najran at USD {m['CAPEX']:.0f}/kWac, split by the bottom-up shares on the Capex tab; cost before "
                "return = lifetime capex and O&M over lifetime energy, undiscounted. Who earns it: S18, S20, S51, S52, S53, S54, S114",
                notes="Read top to bottom: what it costs to build and run, then what lenders, equity and the state need on top. The bid covers "
                      "the first block and very little of the second.", section=SEC_B)
    cats, lows, highs, cols, labs, run = [], [], [], [], [], 0.0
    for name, keys in parts:
        v = sum(vcd[k] for k in keys)
        cats.append(name)
        lows.append(run)
        highs.append(run + v)
        cols.append(GREY)
        labs.append(f"{v:.2f}")
        run += v
    cats += ["Cost before any return", "Return on capital", "Tax and Zakat", "Needed at a commercial return", "Najran awarded tariff"]
    lows += [0, pre, pre + ret, 0, 0]
    highs += [pre, pre + ret, req, req, t_naj]
    cols += [INK, AMBER_PALE, AMBER_PALE, INK, AMBER]
    labs += [f"{pre:.2f}", f"{ret:.2f}", f"{tax:.2f}", f"{req:.2f}", f"{t_naj:.2f}"]
    floating(s, cats, lows, highs, cols, 0.5, 1.45, 7.2, 5.35, '0.0"¢"', 0, 2, labels=labs, gap=35, label_outside=True, unit=0.5)
    hw = sum(vcd[k] for k in ("Modules", "Single-axis trackers", "Inverters and MV", "Electrical BoS and civils", "Freight and duties"))
    fees = sum(vcd[k] for k in parts[4][1])
    shares = {"Hardware": hw, "EPC and fees": fees, "O&M": vcd["O&M (25 years)"], "Return on capital": ret, "Tax and Zakat": tax}
    rows = [["Slice", "Share", "Who earns it"]] + [[k, f"{shares[k] / req:.0%}", who] for k, who in m.rows("VC_WHO")]
    text(s, 8.0, 1.45, 4.8, 0.4, [("Share of the tariff a commercial bidder would need", {"bold": True})], size=13)
    table(s, rows, 8.0, 1.85, 4.8, [1.2, 0.65, 2.95], size=11, row_h=0.46)
    callout(s, 8.0, 5.6, 4.8, 1.1, f"At the bid, capital and tax get {left:.2f} of the {ret + tax:.2f} ¢ they would need. The rest must come from "
                                   "lower true cost, a longer life, or income outside the project company.", size=13)

    # Capex ----------------------------------------------------------------
    ff = m.rows("FF_TABLE")
    vin = [(int(a), b, c) for a, b, c in m.rows("CX_VIN_TABLE")]
    s = d.slide(f"Disclosed Saudi costs fell from USD {vin[0][1]:.0f} to {vin[-1][1]:.0f}/kWac between the {vin[0][0]} and {vin[-1][0]} awards, in line "
                f"with a bottom-up build of USD {ff[2][6]:.0f} at today's module price",
                "Source: model Capex tab; ACWA Power disclosures (S114), statistics office (S113) and Masdar (S18); module price (S23, S133); IRENA (S21) "
                "converted from per kWdc at DC/AC 1.2 to 1.4",
                notes="Four independent views. Disclosed costs may include development fees and margins paid to sponsor affiliates, so the true "
                      "build cost may be lower. The last bar is what the tariffs imply.", section=SEC_B)
    lows, highs, mids = ([r[k] for r in ff] for k in (4, 5, 6))
    text(s, 0.5, 1.45, 7.6, 0.4, [("Cost range by source, USD/kWac", {"bold": True})], size=13)
    floating(s, ["Disclosed, 2025 contracts", "Disclosed, 2024 closes", "Bottom-up at 2026 prices", "IRENA Saudi 2025 (built plants)",
                 "Implied by 2025 tariffs at a commercial return"],
             lows, highs, [BLUE, BLUE, AMBER, GREY, INK], 0.5, 1.8, 7.6, 4.95, "#,##0", 0, 1100,
             labels=[f"{a:.0f}-{b:.0f}" for a, b in zip(lows, highs)], label_on_base=True, unit=200)
    text(s, 8.5, 1.45, 4.3, 0.4, [("Average by award year, USD/kWac", {"bold": True})], size=13)
    cd = CategoryChartData()
    cd.categories = [str(v[0]) for v in vin]
    cd.add_series("USD/kWac", [v[1] for v in vin])
    ch = add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, cd, 8.4, 1.8, 4.4, 3.4)
    style_chart(ch)
    quiet_axes(ch, "#,##0", 0, 900, gridlines=False)
    ch.value_axis.visible = False
    ch.plots[0].gap_width = 60
    fill(ch.plots[0].series[0], BLUE)
    for i, v in enumerate(vin):
        label(ch.plots[0].series[0].points[i], f"{v[1]:.0f}", pos=XL_LABEL_POSITION.OUTSIDE_END)
    callout(s, 8.5, 5.45, 4.3, 1.2, f"At a commercial {m['WACC_KSA_AWARD']:.1%} cost of capital, 2025 tariffs pay for only USD {mids[4]:.0f}/kWac, "
                                    f"{1 - mids[4] / mids[0]:.0%} below what was disclosed")

    # IRR dot plot -------------------------------------------------------
    k_irr = "Project IRR at disclosed capex"
    dots = sorted([r for r in eng if isinstance(r[k_irr], float) and r["Country"] == "KSA"], key=lambda r: r[k_irr])
    assert dots[-1][k_irr] < kd
    wt = m.rows("WHTBT")
    s = d.slide(f"At disclosed costs no Saudi award earns the {kd:.2%} that new debt cost at the end of 2025: returns run from {dots[0][k_irr]:.1%} to "
                f"{dots[-1][k_irr]:.2%} before leverage",
                "Source: model Engine, Engine_CF, PF_Model and Value_chain tabs. Unlevered, after-tax, nominal return over the contract at the "
                "project's disclosed cost (S113, S114, S18) or the Saudi average for its award year. Cost of debt: December 2025 swap (S128) plus an "
                "assumed margin; debt was cheaper when the 2018 to 2022 awards were made",
                notes=f"If a project earns less than its debt costs, borrowing lowers the equity return: Najran's equity return is "
                      f"{m['PF_EQ_IRR']:.1%} at the disclosed cost. Sponsors must be pricing in lower true costs, a longer life, or income outside "
                      "the project company.", section=SEC_B)
    xy = XyChartData()
    by_track = {"SPPC": xy.add_series("SPPC tenders"), "PIF": xy.add_series("PIF bilateral")}
    for i, r in enumerate(dots):
        by_track[r["Track"]].add_data_point(r[k_irr], len(dots) - i)
    debt = xy.add_series(f"Cost of debt {kd:.2%}")
    debt.add_data_point(kd, 0.3)
    debt.add_data_point(kd, len(dots) + 0.7)
    ch = add_chart(s, XL_CHART_TYPE.XY_SCATTER, xy, 0.5, 1.4, 8.6, 5.4)
    style_chart(ch, legend=True)
    quiet_axes(ch, None, 0, len(dots) + 1, gridlines=False)
    ch.value_axis.visible = False
    xa = ch.category_axis
    xa.minimum_scale, xa.maximum_scale, xa.major_unit = -0.03, 0.07, 0.01
    xa.tick_labels.number_format, xa.tick_labels.number_format_is_linked = "0%", False
    xa.has_major_gridlines = True
    xa.major_gridlines.format.line.color.rgb = GRID
    for ser, c in zip(ch.plots[0].series, [AMBER, BLUE, INK]):
        if c == INK:
            ser.marker.style = XL_MARKER_STYLE.NONE
            ser.format.line.color.rgb = INK
            ser.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            ser.format.line.width = Pt(1.5)
            continue
        ser.format.line.fill.background()
        ser.marker.style, ser.marker.size = XL_MARKER_STYLE.CIRCLE, 10
        ser.marker.format.fill.solid()
        ser.marker.format.fill.fore_color.rgb = c
        ser.marker.format.line.color.rgb = WHITE
    k = {"SPPC": 0, "PIF": 0}
    for r in dots:
        label(ch.plots[0].series[0 if r["Track"] == "SPPC" else 1].points[k[r["Track"]]], f"{r['Project']} {r[k_irr]:.1%}", size=10,
              pos=XL_LABEL_POSITION.LEFT if r[k_irr] > 0.03 else XL_LABEL_POSITION.RIGHT, bold=r["ID"] == "NAJRAN")
        k[r["Track"]] += 1
    bullets(s, 9.4, 1.6, 3.4, 5, "How the bids can still close", [
        (f"Not on life and return alone: even {wt[-1][0]} years at a {wt[0][1]:.0%} cost of capital pays for USD {wt[-1][1]:.0f}/kWac at Najran, "
        f"against USD {disc25:.0f} disclosed"),
        "A true build cost below the disclosed figure, which can include sponsor fees and margins",
        "Income on O&M, construction and development, outside the project company",
        "State-backed sponsors (PIF, Masdar, SPIC) that price for strategic value"])

    # Sensitivity ----------------------------------------------------------
    tor = sorted(m.rows("TORNADO"), key=lambda r: -r[3])
    span = lambda key, f_: "{} to {}".format(*(f_.format(v) for v in lo_hi(key)))
    names = {"CAPEX": f"Capex (USD {span('CAPEX', '{:.0f}')}/kWac)", "PPA_YEARS": f"Contract ({span('PPA_YEARS', '{:.0f}')} years)",
             "YIELD_CAL": f"Yield factor ({span('YIELD_CAL_RANGE', '{:.2f}')})", "OPEX": f"O&M (USD {span('OPEX', '{:.0f}')}/kWac)",
             "EQ_HURDLE": f"Equity return ({span('EQ_HURDLE', '{:.0%}')})", "SWAP10_DEC25": f"Swap rate ({span('SWAP10_DEC25', '{:.1%}')})",
             "MARGIN": f"Debt margin ({span('MARGIN', '{:.2%}')})", "DEGR": f"Degradation ({span('DEGR', '{:.1%}')})", "TAX_KSA": f"Tax ({span('TAX_KSA', '{:.1%}')})"}
    hm = m.rows("HEATMAP")
    waccs, low_cx = hm[0][1:], hm[1]
    clears = max(w for w, v in zip(waccs, low_cx[1:]) if v <= t_naj)
    s = d.slide(f"Capex moves the required tariff most; a {t_naj:.2f} ¢ bid clears only near USD {low_cx[0]:.0f}/kWac and a {clears:.0%} cost of "
                "capital",
                f"Source: model Sensitivity tab. Required tariff at a commercial return and Najran's yield; base {req_naj:.2f} ¢ at USD "
                f"{m['CAPEX']:.0f}/kWac. Grid: after-tax nominal cost of capital; shaded = at or below the awarded tariff",
                notes="Left: one input at a time between its low and high. Right: the capex and cost of capital combinations that reach "
                      "Najran's tariff.", section=SEC_B)
    text(s, 0.5, 1.45, 6.6, 0.4, [("Required tariff, one input at a time (¢/kWh)", {"bold": True})], size=14)
    lows, highs = ([f_(r[1], r[2]) for r in tor[:7]] for f_ in (min, max))
    assert tor[0][0] == "CAPEX"
    floating(s, [names[r[0]] for r in tor[:7]], lows, highs, [AMBER] * 7, 0.5, 1.8, 6.7, 4.95, '0.0"¢"', 1.2, 2.2, unit=0.2, gap=50,
             labels=[f"{a:.2f}-{b:.2f}" for a, b in zip(lows, highs)], label_outside=True)
    pick_c, pick_r = [0.03, 0.04, 0.05, 0.06, 0.07], (350, 400, 450, 500, 550)
    rows, fills = [["Capex \\ cost of capital"] + [f"{w:.0%}" for w in pick_c]], {}
    for row in hm[1:]:
        if row[0] in pick_r:
            vals = [row[1 + min(range(len(waccs)), key=lambda j: abs(waccs[j] - w))] for w in pick_c]
            rows.append([f"USD {row[0]:.0f}"] + [f"{v:.2f}" for v in vals])
            fills |= {(len(rows) - 1, j + 1): AMBER_PALE for j, v in enumerate(vals) if v <= t_naj + 1e-9}
    text(s, 7.5, 1.45, 5.3, 0.4, [("Required tariff (¢/kWh) at Najran's yield", {"bold": True})], size=14)
    table(s, rows, 7.5, 1.9, 5.3, [1.55] + [0.75] * 5, size=12, fills=fills)
    bullets(s, 7.5, 4.6, 5.3, 2.1, "What follows", [
        f"At the disclosed USD {disc25:.0f}/kWac no cost of capital in the grid gets near {t_naj:.2f} ¢",
        (f"A 35-year contract alone takes {req_naj - tor_map['PPA_YEARS'][2]:.2f} ¢ off; the {shuaibah['Tariff USc/kWh']:.2f} ¢ record at Shuaibah 1 "
        f"sits on a {shuaibah['PPA yrs']:.0f}-year contract")])

    # Round 6 dispersion ------------------------------------------------
    r6 = [r for r in eng if r["Round"] == "R6"]
    by_id = {r["ID"]: r for r in r6}
    lead_of = {r["ID"]: r["Lead sponsor"] for r in tr}
    spread = lambda key: max(r[key] for r in r6) / min(r[key] for r in r6) - 1
    raw, adj = spread("Tariff USc/kWh"), spread("Tariff at reference yield (USc)")
    others = [r["MWac"] for r in r6 if r["ID"] != "NAJRAN"]
    cheapest = sorted(r6, key=lambda r: r["Tariff USc/kWh"])[:2]
    assert {lead_of[r["ID"]] for r in cheapest} == {"Masdar"}
    s = d.slide(f"Inside Round 6, sunshine explains about {1 - adj / raw:.0%} of a {raw:.0%} spread in tariffs; plant size and who is bidding "
                "are left to explain the rest",
                "Source: model Engine tab; Round 6 awards (S14); site yields from PVGIS 5.3 (S35), As Sufun placed at Hail city. Adjusted tariff = "
                "awarded tariff x site energy / average Saudi site energy",
                notes="Same buyer, same contract, same month. Najran has the best site, but even after putting every bid on the same sunshine "
                      f"the spread is still {adj:.0%}.", section=SEC_B)
    cd = CategoryChartData()
    cd.categories = [f"{r['Project']} {r['MWac'] / 1000:.1f} GW ({lead_of[r['ID']]})" for r in r6]
    cd.add_series("Awarded tariff", [r["Tariff USc/kWh"] for r in r6])
    cd.add_series("Adjusted to average Saudi yield", [r["Tariff at reference yield (USc)"] for r in r6])
    ch = add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, cd, 0.5, 1.5, 8.6, 5.2)
    style_chart(ch, legend=True)
    quiet_axes(ch, '0.0"¢"', 0, 1.8)
    ch.plots[0].gap_width, ch.plots[0].overlap = 70, -8
    for ser, c in zip(ch.plots[0].series, [AMBER, GREY]):
        fill(ser, c)
        for i in range(len(r6)):
            label(ser.points[i], f"{ser.values[i]:.2f}", pos=XL_LABEL_POSITION.OUTSIDE_END)
    bullets(s, 9.4, 1.6, 3.4, 5, "What drives the spread", [
        f"Najran's high, cool site yields {by_id['NAJRAN']['Energy kWh/kWac'] / by_id['SAMTAH']['Energy kWh/kWac'] - 1:.0%} more than coastal Samtah",
        f"Najran is {by_id['NAJRAN']['MWac'] / max(others):.1f} to {by_id['NAJRAN']['MWac'] / min(others):.1f} times the size of the other three plants",
        "Masdar made both of the two cheapest bids",
        "Four plants cannot separate size from bidder. Both point the same way for Oman: larger lots, and more strategic bidders"])

    # Sponsor league -------------------------------------------------------
    sp = [r for r in m.rows("SPONSOR_TABLE") if r[0]]
    top = sp[0]
    low = min((r for r in sp if isinstance(r[3], float)), key=lambda r: r[3])
    assert all(r["Track"] == "SPPC" for r in tr if r["Lead sponsor"] == low[0] and r["Country"] == "KSA")
    since_y = min(str(r["Date"])[:4] for r in tr if r["Lead sponsor"] == low[0] and r["Country"] == "KSA")
    s = d.slide(f"{top[0]} leads {top[1]:.0f} GW, {top[1] / m['KSA_PV_AWARDED_GW']:.0%} of Saudi utility solar; {low[0]} has won {low[1]:.1f} GW since "
                f"{since_y} at the lowest average price, {low[3]:.2f} ¢",
                "Source: model Tracker tab sponsor league. Lead sponsor = consortium leader; number of projects in brackets; tariffs weighted by MW "
                "over awards with a price. State ownership: company reports (S18, S114). Oman's plants: S25, S60, S62, S64, S90",
                notes="Who bids is the part of the Saudi result Oman cannot design.", section=SEC_B)
    cd = CategoryChartData()
    cd.categories = [f"{r[0]} ({int(r[2])})" for r in sp][::-1]
    cd.add_series("GW awarded", [r[1] for r in sp][::-1])
    ch = add_chart(s, XL_CHART_TYPE.BAR_CLUSTERED, cd, 0.5, 1.5, 7.8, 5.2)
    style_chart(ch)
    quiet_axes(ch, '0" GW"', 0, 40, gridlines=False)
    ch.value_axis.visible = False
    ch.plots[0].gap_width = 45
    for i, r in enumerate(sp[::-1]):
        point, strong = ch.plots[0].series[0].points[i], r[0] in (top[0], low[0])
        fill(point, AMBER if strong else GREY)
        label(point, f"{r[1]:.1f} GW, " + (f"{r[3]:.2f}¢" if isinstance(r[3], float) else "no tariff"), pos=XL_LABEL_POSITION.OUTSIDE_END, bold=strong)
    bullets(s, 8.7, 1.6, 4.1, 5.1, "Why it matters for Oman", [
        f"{top[0]}'s average, {top[3]:.2f} ¢, is close to the programme's {m['AVG_TARIFF_KSA']:.2f} ¢. {low[0]} won all of its plants in open tenders",
        f"{top[0]} and {low[0]} are both state-linked: PIF is ACWA Power's largest shareholder, and Abu Dhabi state companies own Masdar",
        f"Oman has drawn the same names: its {len(omn_pv)} large solar plants went to {', '.join(omn_leads[:-1])} and {omn_leads[-1]}",
        "So the bidders are already there. What differs is what they are asked to bid on"])

    # Cost drivers ------------------------------------------------------------
    drv = m.rows("DRV_BRIDGE")
    scen = {r[0]: r[2] for r in m.rows("DRV_SCEN")}
    now, big_step = drv[-1][1], max(drv[1:], key=lambda r: r[2])
    assert big_step[0] == "Long rates" and o["design"] < drv[-1][3] < gas
    s = d.slide(f"Dearer modules, war-risk freight and higher rates add {now - drv[-1][2] - t_naj:.2f} ¢ to Najran's bid; on an average Saudi site it would "
        f"be about {now:.2f} ¢ today",
                f"Source: model Drivers tab, October 2025 to December 2026, Najran's return held. Module price (S23, S133); freight and war-risk "
                f"premium (S138); 10-year Treasury up {m['DRV_RATE_MOVE'] * 100:.2f} points (S50). 'Site sun' moves from Najran to the average of the "
                "next Saudi sites",
                notes="Each step changes one thing and keeps the ones before it. Oman's design case moves by the same drivers, so waiting does "
                      "not make either cheaper.", section=SEC_B)
    text(s, 0.5, 1.45, 8.4, 0.4, [("Najran's bid re-priced, ¢/kWh", {"bold": True})], size=14)
    cats, lows, highs, cols, labs = ["Najran, October 2025"], [0], [drv[0][1]], [INK], [f"{drv[0][1]:.2f}"]
    for a, b in itertools.pairwise(drv):
        cats.append({"Long rates": "Long-term rates", "War-risk premium": "War-risk freight"}.get(b[0], b[0]))
        lows.append(a[1])
        highs.append(b[1])
        cols.append(GREY if b[0] == "Site sun" else AMBER)
        labs.append(f"+{b[2]:.2f}")
    floating(s, cats + ["Next Saudi round, today"], lows + [0], highs + [now], cols + [INK], 0.5, 1.8, 8.4, 4.95, '0.0"¢"', 0, 1.5,
             labels=labs + [f"{now:.2f}"], horizontal=False, gap=45, label_color=[WHITE] + [INK] * (len(drv) - 1) + [WHITE], unit=0.5, label_outside=True)
    bullets(s, 9.3, 1.6, 3.5, 3.6, "What it means", [
        f"Rates are the largest step, {big_step[2]:.2f} ¢",
        f"The Strait of Hormuz matters less than rates: {scen['Normal shipping']:.2f} ¢ with normal shipping, {scen['Strait closed']:.2f} ¢ if it closes",
        (f"Oman takes the same hit. Its new design costs {drv[-1][3]:.2f} ¢ with today's modules and freight, against {o['design']:.2f} ¢ at the base "
                "capex used in section C. That is still under gas")])
    callout(s, 9.3, 5.45, 3.5, 1.2, f"A buyer who compares today's bids with {t_naj:.2f} ¢ is comparing two different markets")

    # Forecast scorecard -------------------------------------------------------
    sc = m.rows("SCORECARD")
    r7 = [r for r in sc if r[8] == "R7"]
    mw_avg = lambda k: sum(r[2] * r[k] for r in r7) / sum(r[2] for r in r7)
    bt6 = m.rows("BT_R6")
    worst = max((r for r in bt6[:-1]), key=lambda r: abs(r[4]))
    waiting = [r for r in sc if r[4] is None]
    s = d.slide(f"If bidders accept Round 6 returns, Round 7 should clear near {mw_avg(5):.2f} ¢, between {min(r[4] for r in r7):.2f} and "
                f"{max(r[6] for r in r7):.2f} ¢; the forecast is dated and frozen",
                "Source: model Forecast tab (scorecard) and Backtest tab. Round 7 and 8 use the returns Round 6 winners accepted; Al Kamil II runs from "
                "Ibri II's 30-year return to a commercial one. Sites and dates: S66, S67, S119, S142",
                notes="This is the one slide that can be proved wrong. Rows that wait for a yield fill in from data/forecasts.csv when PVGIS "
                      "returns, with no change to the slide.", section=SEC_B)
    names_r = {"R7": "Round 7", "R8": "Round 8", "Oman": "Oman"}
    cats = [f"{names_r[r[8]]}: {r[1]} ({r[2] / 1000:.1f} GW)" for r in sc]
    lows, highs = ([r[k] if r[k] else 0.9 for r in sc] for k in (4, 6))
    labs = [f"{r[4]:.2f}-{r[6]:.2f}, mid {r[5]:.2f}" if r[4] else "waiting for yield" for r in sc]
    text(s, 0.5, 1.45, 8.0, 0.4, [("Forecast award, ¢/kWh: low to high, with the central case as mid", {"bold": True})], size=14)
    floating(s, cats, lows, highs, [TEAL if r[8] == "Oman" else AMBER for r in sc], 0.5, 1.8, 8.0, 4.95, '0.0"¢"', 0.9, 2.9, labels=labs, gap=55,
             unit=0.4, label_outside=True)
    made = {k: str(next(r[7] for r in sc if r[8] == k)) for k in names_r}
    day = lambda iso: f"{int(iso[8:10])} {month_name(iso)}"
    bullets(s, 8.8, 1.5, 4.0, 3.9, "How to read it", [
        f"Round 7 was forecast on {day(made['R7'])}, before any award, and is not updated",
        f"Al Kamil II was forecast on {day(made['Oman'])}; bids are due in February 2027",
        (f"The same method, run on Round 6 from Round 5 returns, came out {bt6[-1][4]:.0%} high by MW. The average site was {m['BT_R6_MAE']:.0%} off "
        f"and the worst, {worst[0]}, {abs(worst[4]):.0%}")] + ([
        f"{' and '.join([', '.join(r[1] for r in waiting[:-1]), waiting[-1][1]])} wait for PVGIS, which is offline until 4 January 2027"] if waiting else []))
    callout(s, 8.8, 5.55, 4.0, 1.1, f"A test the model can fail: an average Round 7 award outside {min(r[4] for r in r7):.2f} to {max(r[6] for r in r7):.2f} ¢")

    # Ibri II back-test -------------------------------------------------------
    s = d.slide(f"At its first large solar plant Oman already got a thin return: Ibri II's filed accounts imply {m['BT_REV_C']:.2f} ¢, "
                f"{-m['BT_GAP_PPA']:.0%} below a commercial price",
                "Source: model Backtest tab; ACWA Power accounts and investor file (S114, S115); energy bought by Nama PWP (S84). Implied price = the "
                "owner's audited revenue over energy bought in 2025, not a contract tariff. Returns unlevered, after tax; Treasury: S50",
                notes="Revenue may be straight-lined because the plant is an operating lease, and it may hold small non-energy items. On this "
                      "evidence Oman's buyer was not short of cheap capital in 2019.", section=SEC_C)
    text(s, 0.5, 1.45, 4.3, 0.4, [("Ibri II price, ¢/kWh", {"bold": True})], size=14)
    cd = CategoryChartData()
    cd.categories = ["Implied by accounts", f"Commercial, {m['BT_PPA']:.0f}-year contract", f"Commercial, {ibri30[6]:.0f}-year life"]
    vals = [m["BT_REV_C"], m["BT_MODEL_PPA"], m["BT_MODEL_LIFE"]]
    cd.add_series("¢/kWh", vals)
    ch = add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, cd, 0.5, 1.85, 4.3, 3.75)
    style_chart(ch)
    quiet_axes(ch, "0.0", 0, max(vals) * 1.15, gridlines=False)
    ch.value_axis.visible = False
    ch.plots[0].gap_width = 55
    for i, c in enumerate([TEAL, GREY, GREY]):
        fill(ch.plots[0].series[0].points[i], c)
        label(ch.plots[0].series[0].points[i], cents(vals[i]), size=12, pos=XL_LABEL_POSITION.OUTSIDE_END, bold=i == 0)
    text(s, 5.1, 1.45, 7.7, 0.4, [("Return before leverage, beside the US 10-year Treasury at award", {"bold": True})], size=14)
    cd = CategoryChartData()
    quad = [(f"Ibri II, {ibri15[6]:.0f}-year contract", ibri15), (f"Najran, {naj25[6]:.0f}-year contract", naj25),
            (f"Ibri II over {ibri30[6]:.0f} years", ibri30), (f"Najran over {naj30[6]:.0f} years", naj30)]
    cd.categories = [q[0] for q in quad]
    cd.add_series("Return (teal: Ibri II, amber: Najran)", [q[1][7] for q in quad])
    cd.add_series("US 10-year Treasury", [q[1][8] for q in quad])
    ch = add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, cd, 5.1, 1.85, 7.7, 3.75)
    style_chart(ch, legend=True)
    quiet_axes(ch, "0%", -0.02, 0.05, gridlines=False)
    ch.value_axis.visible = False
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    ch.plots[0].gap_width, ch.plots[0].overlap = 70, -5
    for ser in ch.plots[0].series:
        ser.invert_if_negative = False
    fill(ch.plots[0].series[0], TEAL)
    fill(ch.plots[0].series[1], GREY)
    for i, q in enumerate(quad):
        fill(ch.plots[0].series[0].points[i], TEAL if "Ibri" in q[0] else AMBER)
        for ser, v in zip(ch.plots[0].series, (q[1][7], q[1][8])):
            label(ser.points[i], f"{v:.1%}", size=12, pos=XL_LABEL_POSITION.OUTSIDE_END, bold=ser is ch.plots[0].series[0])
    for pt in ch.plots[0].series[0]._element.findall(qn("c:dPt")):  # else PowerPoint draws a negative bar as an empty box
        pt.insert_element_before(pt.makeelement(qn("c:invertIfNegative"), {"val": "0"}), "c:marker", "c:bubble3D", "c:explosion", "c:spPr")
    text(s, 0.5, 5.7, 6.0, 1.1, [
        ((f"Over their contracts both plants sit about {-ibri15[9] * 100:.0f} points under the Treasury of their award date, on "
         f"{ibri15[6]:.0f} years in Oman and {naj25[6]:.0f} in Saudi Arabia."), {"bold": True})], size=14)
    callout(s, 6.7, 5.7, 6.1, 1.05, f"The weakest point: one plant, awarded in 2019. If it runs {ibri30[6]:.0f} years, as its owner's depreciation "
                                    f"implies, it earns {ibri30[7]:.1%}, and Saudi returns are still the thinner ones.", size=13, bold=False)

    # Oman bridge ----------------------------------------------------------
    o_start, o_end = ob["KSA at hurdle returns"], ob["Oman at hurdle returns"]
    design = ob["Capex and scale"] + ob["Contract tenor"]
    s = d.slide(f"Of the {o_end - o_start:.2f} ¢ between Oman and a Saudi site, {design:.2f} ¢ is plant size and contract length, which Nama PWP decides; "
                f"weaker sun is only {ob['Resource']:.2f} ¢",
                f"Source: model Oman tab, priced today at commercial returns. Saudi debt {m['KD_KSA']:.2%}, equity {m['EQ_HURDLE']:.0%}; Oman adds "
                f"{(m['DS_OMN'] - m['DS_KSA']) * 100:.2f} points to debt and {(m['CRP_OMN'] - m['CRP_KSA']) * 100:.2f} to equity (S22). Oman capex from "
                "Ibri III (S25), O&M from Ibri II's accounts (S115). Shapley attribution",
                notes="Plant size works through both capex and O&M. The O&M part rests on two plants in two countries, so the next slides test it.",
                section=SEC_C)
    keys = [("Resource", "Weaker sun"), ("Capex and scale", "Plant size"), ("Contract tenor", "Contract length"),
            ("Financing and tax", "Financing and tax")]
    cats, lows, highs, cols, labs, run = ["Saudi site"], [0], [o_start], [INK], [cents(o_start)], o_start
    for key, name in keys:
        cats.append(name)
        lows.append(run)
        highs.append(run + ob[key])
        cols.append(TEAL if key in ("Capex and scale", "Contract tenor") else GREY)
        labs.append(f"+{ob[key]:.2f}")
        run += ob[key]
    floating(s, cats + ["Oman today"], lows + [0], highs + [o_end], cols + [INK], 0.5, 1.5, 8.6, 5.2, '0.0"¢"', 0, 3, labels=labs + [cents(o_end)],
             horizontal=False, gap=45, label_color=[WHITE] + [INK] * 4 + [WHITE], label_outside=True, unit=0.5)
    text(s, 9.4, 1.6, 3.4, 5.1, [
        ("Nama PWP decides", {"bold": True, "color": TEAL}),
        ((f"Plant size: 500 MW costs USD {m['OMN_CAPEX']:.0f}/kWac to build and {m['OMN_OPEX']:.0f} a year to run, against {m['CAPEX']:.0f} and "
         f"{m['OPEX']:.0f} at Saudi scale"), {"bullet": True}),
        (f"Contract length: {m['OMN_PPA']:.0f} years against {m['PPA_YEARS']:.0f}", {"bullet": True}),
        ("Others decide", {"bold": True, "color": TEXT2}),
        ("Financing: Moody's rates Oman Baa3 and Saudi Arabia Aa3, and tax is higher", {"bullet": True}),
        ("Sun: it cannot be moved, but it is a small item", {"bullet": True}),
    ], size=14)

    # Oman cases --------------------------------------------------------
    s = d.slide(f"At commercial returns Oman's solar costs {o['today']:.2f} ¢ today, slightly more than gas at {gas:.2f} ¢; 1 GW lots and 25-year "
                f"contracts would bring it to {o['design']:.2f} ¢",
                f"Source: model Oman and Uncertainty tabs. Gas: USD {m['OMN_GAS']:.2f}/MMBtu x {m['OMN_HR']:.1f} MMBtu/MWh, both from a listed generator's "
                f"accounts (S125, S126). Spot: 2025 average of all hours, not midday (S127). LNG netback: {m['LNG_SLOPE']:.0%} of Brent at USD "
                f"{m['BRENT']:.0f} less USD {m['LNG_NETBACK_COST']:.1f}",
                notes="Cases are cumulative. Fuel cost is the right comparison because solar saves fuel and does not replace the gas plant needed "
                      "after dark.", section=SEC_C)
    unc = o["unc"]
    p = lambda key: f"  ({ranged(unc[key])})"
    bars = [("Today: 500 MW lots, 20-year contract", o["today"], TEAL, p("Oman today, commercial returns")),
            ("With 1 GW lots", o["scale"], TEAL_PALE, ""),
            ("With 1 GW lots and 25-year contracts", o["design"], TEAL, p("Oman with GW-scale tenders and 25-yr PPAs")),
            ("Gas fuel, regulated price", gas, GREY, p("Gas fuel cost, regulated price")),
            ("Spot price of power, 2025", o["spot"], GREY, ""), ("Gas fuel, value as LNG", o["lng"], GREY, "")]
    cd = CategoryChartData()
    cd.categories = [b[0] for b in bars]
    cd.add_series("¢/kWh", [b[1] for b in bars])
    text(s, 0.5, 1.45, 8.7, 0.4, [("Cost of a kWh, ¢; simulated P10 to P90 in brackets", {"bold": True})], size=14)
    ch = add_chart(s, XL_CHART_TYPE.BAR_CLUSTERED, cd, 0.5, 1.8, 8.7, 4.95)
    style_chart(ch, size=12)
    quiet_axes(ch, '0.0"¢"', 0, 6.4, gridlines=False)
    ch.category_axis.reverse_order = True
    ch.value_axis.visible = False
    ch.plots[0].gap_width = 50
    for i, (_, v, c, rng) in enumerate(bars):
        fill(ch.plots[0].series[0].points[i], c)
        label(ch.plots[0].series[0].points[i], cents(v) + rng, size=12, pos=XL_LABEL_POSITION.OUTSIDE_END, bold=i in (0, 2, 3))
    bullets(s, 9.5, 1.6, 3.3, 5.1, "So what for Nama PWP", [
        (f"Solar beats gas fuel in {o['odds_today']:.0%} of simulated draws today and in {o['odds_design']:.1%} with the new design, or "
        f"{o['odds_no_saving']:.0%} if large plants save nothing on O&M"),
        (f"Today solar needs gas at USD {m['OMN_BE_GAS1']:.2f}/MMBtu to break even, against {m['OMN_GAS']:.2f} paid; with the design, "
        f"{m['OMN_BE_GAS3']:.2f}"),
        (f"Bidders who took Ibri II's return again would price today's terms at {m['BT_THIN_500']:.1f} to {m['BT_THIN_500_NOW']:.1f} ¢. The design "
        f"still saves about {m['BT_THIN_500_NOW'] - m['BT_THIN_GW_NOW']:.1f} ¢ then"),
        "Most draws land above the base case, because costs have more room to rise than to fall"])

    # Uncertainty ----------------------------------------------------------
    ot = {r[0]: r for r in m.rows("OMN_TORNADO")}
    hold = max(max(r[4], r[5]) for r in ot.values())
    assert max(hold, o["no_saving"]) < gas and ot["Yield factor"][2] < o["today"]
    s = d.slide("The new design beats gas in every single-input test, but only just if two go wrong at once; today's narrow loss turns on one plant's costs and yield",
                "Source: model Uncertainty, Oman and Drivers tabs. 10,000 draws, fixed seed, inputs drawn independently between low and high; bars are P10 to P90. "
                f"Price tests: Drivers tab. Ibri II's O&M is USD {m['OMN_OPEX']:.0f}/kWac (S115); the Saudi level, "
                f"{m['OPEX']:.0f}, is assumed",
                notes="The point of this slide is which half of the headline to trust. Inputs that move together would widen or narrow the ranges. "
                      "P10 to P90 is not a worst case.", section=SEC_C)
    text(s, 0.5, 1.45, 6.2, 0.4, [("P10 to P90 of simulated cost, ¢/kWh", {"bold": True})], size=14)
    trio = [("Oman today", o["r_today"], GREY), ("1 GW lots, 25 years", o["r_design"], TEAL), ("Gas fuel", o["r_gas"], INK)]
    floating(s, [t[0] for t in trio], [t[1][1] for t in trio], [t[1][3] for t in trio], [t[2] for t in trio], 0.5, 1.8, 6.2, 2.75, '0.0"¢"', 1.5, 4,
             labels=[ranged(t[1]) for t in trio], label_outside=True, gap=60, unit=0.5)
    bullets(s, 0.5, 4.7, 6.2, 2.0, "Reading the odds", [
        (f"Today beats gas in {o['odds_today']:.0%} of draws; the new design in {o['odds_design']:.1%}. Those draws take large-plant O&M at USD "
        f"{m['OPEX_LO']:.0f} to {m['OPEX_HI']:.0f}; with none of that saving it is {o['odds_no_saving']:.0%}"),
        f"The saving from size and length is USD {o['save'][0]:.0f}m a year, P10 to P90 {ranged(o['save'], 0)}",
        (f"Today ties with gas if capex falls from USD {m['OMN_CAPEX']:.0f} to {m['OMN_PARITY_CAPEX1']:.0f}/kWac; the design has room up to "
        f"{m['OMN_PARITY_CAPEX3']:.0f}")])
    rows = [["Test", "Today", "1 GW lots, 25 years"],
            ["Base case", o["today"], o["design"]],
            [f"O&M stays at Ibri II's USD {m['OMN_OPEX']:.0f}: size saves nothing on it", None, o["no_saving"]],
            [f"O&M falls to the Saudi USD {m['OPEX']:.0f}", o["today_om"], None],
            ["Today's module price and freight added", o["today_now"], m["DRV_OMN_NOW"]],
            [f"Both: today's prices, and O&M stays at USD {m['OMN_OPEX']:.0f}", None, o["no_saving_now"]],
            ["Yield as at Ibri II, the better plant", ot["Yield factor"][2], ot["Yield factor"][5]],
            ["Capex at its high end", ot["Capex"][2], ot["Capex"][5]],
            ["Equity return at its high end", ot["Equity hurdle"][2], ot["Equity hurdle"][5]],
            ["Swap rate at its high end", ot["Swap rate"][2], ot["Swap rate"][5]]]
    fills = {(i, j): (TEAL_PALE if round(v, 2) < round(gas, 2) else WHITE if round(v, 2) == round(gas, 2) else AMBER_PALE)
             for i, r in enumerate(rows) if i for j, v in enumerate(r) if j and v}
    text(s, 7.0, 1.45, 5.8, 0.4, [(f"Solar cost in ¢/kWh, against gas at {gas:.2f}", {"bold": True})], size=14)
    table(s, [[c if isinstance(c, str) else "-" if c is None else f"{c:.2f}" for c in r] for r in rows], 7.0, 1.85, 5.8,
          [3.4, 1.1, 1.3], size=12, row_h=0.4, fills=fills)
    text(s, 7.0, 6.2, 5.8, 0.75, ["Teal: cheaper than gas. Amber: dearer. White: a tie, or not applicable."], size=12, color=TEXT2)

    # Credit ------------------------------------------------------------
    lad = m.rows("CR_LADDER")
    s = d.slide(f"Better credit would save {m['CR_SUPPORT']:.2f} ¢ if it were free; after an illustrative fee about {m['CR_SUPPORT_NET']:.2f} ¢ is left, "
                "a smaller step than plant size or contract length",
                f"Source: model Credit tab. Ratings: Moody's (S85, S89); default spreads (S22). Fee: MIGA's premium income over its average cover, "
                f"{m['GUAR_FEE']:.2%} a year (S200). A portfolio average, not a quote for Oman; eligibility was not checked",
                notes="A state guarantee would not help: Moody's rates Nama PWP level with Oman, so only an outside party can lift the credit.",
                section=SEC_C)
    assert m["CR_SUPPORT_NET"] < min(o["moves"][0][1], o["moves"][1][1])
    text(s, 0.5, 1.45, 7.9, 0.4, [("Oman with 1 GW lots and 25-year contracts, by the buyer's rating (¢/kWh)", {"bold": True})], size=14)
    cd = CategoryChartData()
    cd.categories = [r[0] for r in lad]
    cd.add_series("¢/kWh", [r[16] for r in lad])
    for rating in ("Aa3", "Baa3"):
        cd.add_series(rating, [r[16] if r[0] == rating else None for r in lad])
    ch = add_chart(s, XL_CHART_TYPE.LINE_MARKERS, cd, 0.5, 1.85, 7.9, 4.2)
    style_chart(ch, size=12)
    quiet_axes(ch, "0.0", 1.8, 2.2)
    ch.value_axis.major_unit = 0.1
    ser = ch.plots[0].series[0]
    ser.smooth = False
    ser.format.line.color.rgb, ser.format.line.width = GREY, Pt(2.25)
    ser.marker.style, ser.marker.size = XL_MARKER_STYLE.CIRCLE, 8
    ser.marker.format.fill.solid()
    ser.marker.format.fill.fore_color.rgb = GREY
    ser.marker.format.line.color.rgb = WHITE
    for i, r in enumerate(lad):
        if r[0] not in ("Aa3", "Baa3"):
            label(ser.points[i], f"{r[16]:.2f}", size=12, pos=XL_LABEL_POSITION.ABOVE)
    for ser, rating, name, c in zip(list(ch.plots[0].series)[1:], ("Aa3", "Baa3"), ("Saudi Arabia", "          Oman"), (AMBER, TEAL)):
        i = [r[0] for r in lad].index(rating)
        ser.format.line.fill.background()
        ser.marker.style, ser.marker.size = XL_MARKER_STYLE.CIRCLE, 13
        ser.marker.format.fill.solid()
        ser.marker.format.fill.fore_color.rgb = c
        ser.marker.format.line.color.rgb = WHITE
        label(ser.points[i], f"{name} {lad[i][16]:.2f}", size=12, pos=XL_LABEL_POSITION.BELOW, bold=True)
    text(s, 0.5, 6.1, 7.9, 0.65, [(f"The axis starts at 1.8 ¢. Each notch is worth about {m['CR_PER_NOTCH']:.2f} ¢; a downgrade to Ba1 would add "
                                  f"{m['CR_DOWNGRADE']:.2f} ¢.")], size=12, color=TEXT2)
    stats_column(s, [
        (f"USD {m['CR_SUPPORT_USDM']:.0f}m", "a year if Oman paid Saudi-grade spreads with no fee", TEXT2),
        (f"USD {m['CR_SUPPORT_NET_USDM']:.0f}m", f"a year left after the fee (P10 to P90 {ranged(m.rows('UNC_SAVE_CREDIT')[0], 0)})", TEAL)],
        8.8, 1.45, 4.0, 1.2)
    bullets(s, 8.8, 3.95, 4.0, 2.8, "Before anyone acts on it", [
        f"Get a quote: at a fee of {m['CR_FEE_MAX']:.2%} a year cover saves nothing",
        "Check that Nama PWP's payment duty is eligible for cover",
        "Treat it as a third step, after lots and contract length"])

    # System value ---------------------------------------------------------
    curve = m.rows("SYS_CURVE")
    s = d.slide(f"With 1 GW lots and 25-year contracts solar stays under gas fuel until {m['SYS_BE_GAS3']:.0%} of it is curtailed; on today's terms "
                "there is no room at all",
                "Source: model System and Roadmap tabs. Delivered cost = tariff / (1 - curtailment), because the buyer pays for output it cannot use. "
                "Solar with storage: IRENA (S57); Nama PWP's plan (S140). No curtailment forecast is published, and no hourly load was found",
                notes="Solar saves fuel in daylight; it does not replace the gas plant needed at night. The warning sign is planned solar capacity "
                      "against the grid's peak.", section=SEC_C)
    assert m.rows("SYS_BREAKEVEN")[0][1] == 0
    text(s, 0.5, 1.45, 8.0, 0.4, [("Cost of each kWh the grid can use, by share of solar curtailed (¢/kWh)", {"bold": True})], size=14)
    cd = CategoryChartData()
    cd.categories = [f"{r[0]:.0%}" for r in curve]
    lines_ = [("Today", 1, GREY), ("1 GW lots, 25-year contracts", 2, TEAL), ("Gas fuel", 4, INK), ("Spot price 2025", 5, BLUE)]
    for name, k_, _ in lines_:
        cd.add_series(name, [r[k_] for r in curve])
    ch = add_chart(s, XL_CHART_TYPE.LINE, cd, 0.5, 1.8, 8.0, 4.95)
    style_chart(ch, legend=True, size=12)
    quiet_axes(ch, "0.0", 1.5, 5)
    for ser, (_, _, c) in zip(ch.plots[0].series, lines_):
        ser.smooth = False
        ser.format.line.color.rgb, ser.format.line.width = c, Pt(2.5)
        if c in (INK, BLUE):
            ser.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    bullets(s, 8.9, 1.5, 3.9, 5.2, "What solar is worth to the grid", [
        f"Against the 2025 spot price the room is smaller: {m['SYS_BE_SPOT3']:.0%}",
        (f"Nama PWP's 2031 solar output implies about {m['OMN_SOLAR_GW_2031']:.0f} GW, {m['OMN_SOLAR_PEAK_SHARE']:.0%} of the main grid's peak that year. "
        "That is where curtailment starts to matter"),
        f"The link to the Gulf grid could carry {m['OMN_LINK_PEAK_SHARE']:.0%} of that peak",
        (f"Solar does not replace night power. Firm solar with storage costs {m['SYS_FIRM_LO']:.1f} to {m['SYS_FIRM_HI']:.1f} ¢ in the best regions, at "
        f"least {m['SYS_FIRM_X']:.1f} times gas fuel"),
        "So buy solar for fuel saved in daylight, and publish a curtailment forecast before the large lots close"])

    # Oman's plan ----------------------------------------------------------
    mix = m.rows("OMN_MIX")
    m30 = next(r for r in mix if r[0] == 2030)
    re30, cap30, sub = tg["OMN_RE30"], tg["OMN_CAP30"], tg["OMN_SUBSIDY25"]
    s = d.slide(f"Oman prints {m30[5]:.0%} renewables for 2030, but its own energy figures give {m30[6]:.0%}; the plan needs {cap30[12] / cap30[13]:.1f} times the "
        "building pace of its best year",
                "Source: model Plans tab; Nama PWP 7-Year Statement, Issue 20, Figure 6 and Table 1 (S140); 2024 and 2025 shares (S55, S140); state budget "
                "(S173, S177); 2026 bulk tariff on the Plans tab. The second line is calculated from the plan's TWh",
                notes="From 2030 the printed share leaves out round-the-clock hybrid projects that the same figure shows as energy. The bulk tariff "
                      "follows marginal cost in shape, but its level is scaled to recover costs, so do not compare it with a solar tariff.", section=SEC_C)
    text(s, 0.5, 1.45, 7.6, 0.4, [("Renewables, share of generation", {"bold": True})], size=14)
    cd = CategoryChartData()
    cd.categories = [str(re30[9]), str(re30[11])] + [str(int(r[0])) for r in mix]
    cd.add_series("As printed by Nama PWP", [re30[8] / 100, re30[10] / 100] + [r[5] for r in mix])
    cd.add_series("All renewables in the plan's own TWh (calculated)", [None, None] + [r[6] for r in mix])
    ch = add_chart(s, XL_CHART_TYPE.LINE_MARKERS, cd, 0.5, 1.8, 7.6, 4.95)
    style_chart(ch, legend=True, size=12)
    quiet_axes(ch, "0%", 0, 0.7)
    for ser, c in zip(ch.plots[0].series, (GREY, TEAL)):
        ser.smooth = False
        ser.format.line.color.rgb, ser.format.line.width = c, Pt(2.5)
        ser.marker.style, ser.marker.size = XL_MARKER_STYLE.CIRCLE, 8
        ser.marker.format.fill.solid()
        ser.marker.format.fill.fore_color.rgb = c
        ser.marker.format.line.color.rgb = WHITE
    for i, r in enumerate(mix):
        if r[0] >= 2030:
            label(ch.plots[0].series[0].points[i + 2], f"{r[5]:.0%}", size=12, pos=XL_LABEL_POSITION.BELOW)
            label(ch.plots[0].series[1].points[i + 2], f"{r[6]:.0%}", size=12, bold=True,
                  pos=XL_LABEL_POSITION.BELOW if r[0] == 2031 else XL_LABEL_POSITION.ABOVE)  # the line climbs steeply after 2031
    for i, r in enumerate((re30[8], re30[10])):
        label(ch.plots[0].series[0].points[i], f"{r:.0f}%", size=12, pos=XL_LABEL_POSITION.ABOVE)
    bst = m.rows("OMN_BST")
    jun = next(r for r in bst if r[0] == 6)
    save_omr = o["save"][0] * m["FX_OMR"]
    bullets(s, 8.5, 1.5, 4.3, 5.2, "Why the buyer should care about price now", [
        (f"The plan has {cap30[5] / 1000:.1f} GW of solar and wind by 2030, up from {cap30[10] / 1000:.2f} GW. That is {cap30[12] / 1000:.1f} GW a year; the "
        f"best year so far added {cap30[13] / 1000:.1f}"),
        f"The growth comes late: the plan itself shows {mix[0][5]:.0%} for {mix[0][0]:.0f} and {mix[1][5]:.0%} for {mix[1][0]:.0f}",
        (f"The electricity subsidy cost OMR {sub[10]:.0f}m in {sub[11]}, against OMR {sub[5]:.0f}m budgeted. The saving from size and length, about OMR "
        f"{save_omr:.0f}m a year, is {save_omr / sub[10]:.0%} of it"),
        (f"In June Oman's bulk tariff is OMR {jun[3]:.0f}/MWh late at night, {jun[4]:.0f} on weekday afternoons and {jun[2]:.0f} at other times. Solar serves "
                "the afternoon peak, not the night one")])

    # Moves ------------------------------------------------------------------
    mv = o["moves"]
    s = d.slide(f"Plant size and contract length are worth about USD {o['save'][0]:.0f}m a year; 1 GW lots have already begun, so contract length is the "
                "decision still open",
                f"Source: model Oman, Impact and Uncertainty tabs. Dollars count only the {m['OMN_OPEN_TWH_2031']:.1f} of {m['OMN_SOLAR_TWH_2031']:.1f} TWh of "
                "planned 2031 solar not yet under contract (S140). Saudi precedent and Oman's record: Tracker tab; credit fee: S200",
                notes="Effects are steps between cumulative cases, so the first three add up. Move 4 is not a recommendation: it shows what a "
                      "Najran-style sponsor return would do.", section=SEC_C)
    n_small = sum(r["MWac"] == 500 for r in omn_pv)
    rows = [["Move", "Saves", "USD m a year, 2031", "Who decides", "Saudi precedent", "Where Oman stands"],
            ["1. Lots of 1 GW on prepared sites", f"{mv[0][1]:.2f} ¢", f"{mv[0][2]:.0f}", "Nama PWP", f"Najran {najran['MWac'] / 1000:.1f} GW; PIF plants of up to {max(r['MWac'] for r in ksa_pv) / 1000:.0f} GW",
             f"All {n_small} plants so far are 500 MW. The new plan has 1 GW lots; Al Kamil II, with bids due in February 2027, is one"],
            [f"2. Contracts of {m['PPA_YEARS']:.0f} years", f"{mv[1][1]:.2f} ¢", f"{mv[1][2]:.0f}", "Nama PWP", f"25 years as standard; {n35} plants at 35",
             f"{min(omn_ppa)} to {max(omn_ppa)} years. No longer term found in public papers"],
            ["3. Outside credit cover, net of an illustrative fee", f"{mv[2][1]:.2f} ¢", f"{mv[2][2]:.0f}", "An insurer such as MIGA, at its price",
             "Not needed: the buyer is rated Aa3", "Baa3, level with the state. No quote, eligibility not checked"],
            ["4. Bidders who accept Najran's return", f"up to {mv[3][1]:.2f} ¢", f"up to {mv[3][2]:.0f}", "The bidders", "Masdar, ACWA Power",
             "Happened once, at Ibri II"]]
    table(s, rows, 0.5, 1.5, 12.3, [2.75, 1.05, 1.25, 1.85, 2.35, 3.05], size=12, row_h=0.72,
          fills={(i, j): TEAL_PALE for i in (1, 2) for j in range(6)})
    text(s, 0.5, 5.35, 7.6, 1.4, [
        (f"Together, moves 1 and 2 save USD {o['save'][0]:.0f}m a year, P10 to P90 {ranged(o['save'], 0)}", {"bullet": True, "bold": True}),
        ((f"With credit cover the total is {m['OMN_MOVES_USDM']:.0f}m, and {m['OMN_IMP_MOVES_LATE_2031']:.0f}m if the tenders already out keep their old "
         "terms"), {"bullet": True}),
        (f"{m['OMN_IMP_CONTRACTED_2031']:.1f} TWh is under contract already and cannot be improved", {"bullet": True})], size=14)
    callout(s, 8.5, 5.45, 4.3, 1.2, f"Contract length alone is worth about USD {mv[1][2]:.0f}m a year. It costs Nama PWP a longer commitment, not money")

    # What would settle it -------------------------------------------------
    s = d.slide("The answer rests on five estimates; Nama PWP can settle the three that matter most, from its own files and its next tender",
                "Source: model Backtest, Uncertainty, Oman, Credit and Yield tabs; what would settle each one is the author's judgement",
                notes="Be open about what is estimated. These are the first questions to ask in a client meeting.", section=SEC_C)
    rows = [["Weak point", "Why it matters", "What would settle it", "Who has it"],
            ["The thin return rests on one plant from 2019, priced from accounts",
             f"Over 30 years it earns {ibri30[7]:.1%}, not {ibri15[7]:.1%}", "Contract tariffs and terms for Ibri II and Manah I and II", "Nama PWP"],
            [f"O&M falling from USD {m['OMN_OPEX']:.0f} to {m['OPEX']:.0f}/kWac at 1 GW",
             f"Without it the new design costs {o['no_saving']:.2f} ¢, still under gas; today would cost {o['today_om']:.2f} ¢ if it were already true",
             "O&M bids for a 1 GW lot, split from sponsor fees", "Bidders, through the tender"],
            ["Omani yield is the midpoint of two plants", f"On Ibri II's yield alone, today ties with gas at {ot['Yield factor'][2]:.2f} ¢",
             "Metered output for a clean full year at Manah", "Nama PWP"],
            ["The credit fee is a portfolio average", f"Cover stops paying at {m['CR_FEE_MAX']:.2%} a year", "A quote, and a ruling on eligibility",
             "MIGA or a similar insurer"],
            ["Saudi build cost may include sponsor fees", f"At USD {m['CAPEX_LO']:.0f}/kWac Najran needs {tor_map['CAPEX'][1]:.2f} ¢, not {req_naj:.2f}",
             "Construction contract values and debt terms at financial close", "Paid databases (IJGlobal, MEED Projects)"]]
    table(s, rows, 0.5, 1.5, 12.3, [3.3, 3.7, 3.2, 2.1], size=13, row_h=0.78)

    # Appendix -------------------------------------------------------------
    s = d.slide("Appendix: how the model is built", "Source: model/NREP_Tariff_LCOE_Model.xlsx; docs/model-guide.md", tag=False)
    boxes = [("Inputs", f"{n['inputs']} inputs, each marked Reported, Derived or Assumed, with a low and a high"),
             ("Tracker and Yield", f"{len(tr)} projects; PVGIS yields scaled by one factor for Saudi Arabia and one for Oman"),
             ("Engine", "After-tax cost per kWh in closed form: implied capex, return, real equivalent"),
             ("Bridge and Oman", "What explains each gap; Oman's cases, moves and gas cost"),
             ("Backtest and Uncertainty", "Ibri II and Round 6 against the model; 10,000 draws on the headlines"),
             ("Checks", f"{n['checks']} checks, all TRUE, plus automated tests in the repository")]
    for i, (h_, b) in enumerate(boxes):
        x = 0.5 + i * 2.08
        shp = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.9), Inches(1.9), Inches(2.6))
        shp.fill.solid()
        shp.fill.fore_color.rgb = PALE if i else AMBER_PALE
        shp.line.fill.background()
        shp.shadow.inherit = False
        text(s, x + 0.1, 2.0, 1.7, 0.65, [(h_, {"bold": True})], size=14)
        text(s, x + 0.1, 2.7, 1.7, 1.75, [b], size=12)
    bullets(s, 0.5, 4.8, 12.3, 1.9, f"One workbook of {n['tabs']} tabs, {n['sources']} sources and live formulas", [
        ("Every number on these slides is read from the workbook when the deck is built. The only arithmetic done outside it is shares and "
        "differences"),
        "A second Python calculation recomputes the main results, and the build stops if a headline no longer follows from the numbers"])

    keep = ["CAPEX", "YIELD_CAL_RANGE", "OPEX", "PPA_YEARS", "SWAP10_DEC25", "BASE_RATE", "MARGIN", "GEAR_WACC", "EQ_HURDLE", "TAX_KSA", "OMN_CAPEX",
            "OMN_YIELD_RANGE", "OMN_OPEX", "OMN_PPA", "OMN_GAS", "OMN_HR", "GUAR_FEE", "LIQ_SHARE", "DAY_SHARE"]
    kinds = [inp[k_][7] for k_ in keep]
    s = d.slide(f"Appendix: of the {len(keep)} inputs that drive the answer most, {kinds.count('Assumed')} are assumptions",
                "Source: model Inputs tab, which also gives the reasoning for each line", tag=False)
    rows, fills = [["Input", "Base", "Low to high", "Type", "Source"]], {}
    for k_ in keep:
        r = inp[k_]
        f_ = (lambda v: f"{v:.2%}") if r[6] in ("per yr", "share", "share of capex") else (lambda v: f"{v:,.4g}")
        rows.append([r[2], f_(r[3]), f"{f_(r[4])} to {f_(r[5])}", r[7], (r[8] or "none").replace(";", ", ")])
        if r[7] == "Assumed":
            fills[(len(rows) - 1, 3)] = AMBER_PALE
    table(s, rows, 0.5, 1.4, 12.3, [5.6, 1.2, 2.3, 1.2, 2.0], size=11, row_h=0.265, fills=fills)

    # Sources: one page, grouped by publisher -------------------------------
    srcs = {r[0]: r for r in m.wb["Sources"].iter_rows(min_row=5, values_only=True) if r[0]}
    words = lambda sh: sh.text_frame.text if sh.has_text_frame else " ".join(c.text for row in sh.table.rows for c in row.cells) if sh.has_table else ""
    cited = {x for slide_ in d.prs.slides for sh in slide_.shapes for x in re.findall(r"\bS\d{2,}\b", words(sh))}
    cited |= {x for r in tr if r["In analysis"] == "Y" for x in r["Sources"].split(";")}
    cited |= {r["Source"] for r in m.table("Capex", 4) if r["Source"]}
    assert cited <= set(srcs), cited - set(srcs)
    pubs = defaultdict(list)
    for x in sorted(cited, key=lambda x: int(x[1:])):
        pubs[srcs[x][1]].append(x)
    s = d.slide(f"Appendix: the slides cite {len(cited)} of the workbook's {n['sources']} sources, from {len(pubs)} publishers",
                "Titles, links and access dates: model Sources tab", tag=False)
    order = sorted(pubs.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    per = -(-len(order) // 3)
    for k_ in range(3):
        part = order[k_ * per:(k_ + 1) * per]
        table(s, [["Publisher", "Sources"]] + [[a, ", ".join(b)] for a, b in part], 0.5 + k_ * 4.15, 1.15, 4.0, [2.1, 1.9], size=10, row_h=0.26)

    path.parent.mkdir(parents=True, exist_ok=True)
    d.prs.save(path)
    return path


def build_onepager(path=ONEPAGER):
    m = Model()
    o, wf = oman_facts(m), dict(m.rows("WATERFALL"))
    gap = wf["IRENA global average 2025"] - wf["Najran, real equivalent"]
    d = Deck()
    s = d.slide(HEADLINE, "Source: public data (Nama PWP, ACWA Power accounts, SPPC, IRENA, PVGIS, Damodaran, MIGA); every number is read from the "
                          "Gulf-Solar workbook, which lists its sources. P10 to P90 from 10,000 simulated draws", tag=True)
    text(s, 0.5, 1.35, 6.3, 0.4, [("Oman's solar against gas fuel, ¢/kWh (P10 to P90 under each name)", {"bold": True})], size=13)
    bars = [("Today: 500 MW, 20 years", o["today"], GREY, o["r_today"]), ("1 GW lots, 25 years", o["design"], TEAL, o["r_design"]),
            ("Gas fuel, regulated price", o["gas"], INK, o["r_gas"])]
    cd = CategoryChartData()
    cd.categories = [f"{b[0]}\n({ranged(b[3])})" for b in bars]
    cd.add_series("¢/kWh", [b[1] for b in bars])
    ch = add_chart(s, XL_CHART_TYPE.BAR_CLUSTERED, cd, 0.5, 1.7, 6.3, 2.2)
    style_chart(ch)
    quiet_axes(ch, "0.0", 0, 3.2, gridlines=False)
    ch.category_axis.reverse_order = True
    ch.value_axis.visible = False
    ch.plots[0].gap_width = 45
    for i, (_, v, c, _) in enumerate(bars):
        fill(ch.plots[0].series[0].points[i], c)
        label(ch.plots[0].series[0].points[i], cents(v), size=13, pos=XL_LABEL_POSITION.OUTSIDE_END, bold=i < 2)
    text(s, 0.5, 3.95, 6.3, 0.4, [("Why Saudi bids are low: IRENA's average to Najran, USD/MWh", {"bold": True})], size=13)
    waterfall(s, wf, 0.5, 4.3, 6.3, 2.5, size=10)
    mv = o["moves"]
    bullets(s, 7.1, 1.35, 5.7, 3.7, "What the evidence says", [
        (f"Oman has had the return. Ibri II's filed accounts imply {m['BT_REV_C']:.2f} ¢ and a return of {m['BT_IRR_PPA']:.1%} over its contract. Najran "
                f"earns {m['BT_NAJ_PPA']:.1%}"),
        (f"It has not had the design. Solar costs {o['today']:.2f} ¢ today, slightly more than gas at {o['gas']:.2f} ¢; 1 GW lots and 25-year contracts "
        f"bring it to {o['design']:.2f} ¢"),
        (f"That is worth about USD {o['save'][0]:.0f}m a year by 2031 (P10 to P90 {ranged(o['save'], 0)}). Lots of 1 GW have begun; contract length, about "
        f"USD {mv[1][2]:.0f}m of it, is still open"),
        f"Credit cover is a smaller third step: about USD {mv[2][2]:.0f}m after an illustrative fee, with eligibility unchecked",
        f"Saudi lows are {(-wf['Energy yield'] - wf['Capex']) / gap:.0%} sun and hardware and {-wf['Return accepted (and life)'] / gap:.0%} thin returns"],
        size=13)
    callout(s, 7.1, 5.15, 5.7, 1.6, [
        ("How sure is this?", {"bold": True}),
        ((f"The new design beats gas in {o['odds_design']:.1%} of draws. If large plants save nothing on O&M it costs {o['no_saving']:.2f} ¢ and still wins in "
         f"{o['odds_no_saving']:.0%}. Today's small loss to gas is fragile. The thin return is one plant from 2019; over 30 years it earns {m['BT_IRR_LIFE']:.1%}."), {"bold": False})], size=13)
    path.parent.mkdir(parents=True, exist_ok=True)
    d.prs.save(path)
    return path


if __name__ == "__main__":
    print(build())
    print(build_onepager())
