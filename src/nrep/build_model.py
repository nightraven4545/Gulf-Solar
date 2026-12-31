"""Build model/NREP_Tariff_LCOE_Model.xlsx from the CSVs in data/. Every number on a calc tab is a live formula."""

import csv
from datetime import date
from pathlib import Path
from textwrap import wrap

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference, Series
from openpyxl.chart.data_source import AxDataSource, StrRef
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.legend import LegendEntry
from openpyxl.chart.series import SeriesLabel
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.text import CharacterProperties, Paragraph, ParagraphProperties
from openpyxl.drawing.text import Font as DrawingFont
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "model" / "NREP_Tariff_LCOE_Model.xlsx"
YEARS = 35  # longest PPA in the tracker

ARIAL = "Arial"
F_BASE = Font(name=ARIAL, size=10)
F_INPUT = Font(name=ARIAL, size=10, color="0000FF")
F_LINK = Font(name=ARIAL, size=10, color="008000")
F_BOLD = Font(name=ARIAL, size=10, bold=True)
F_HEAD = Font(name=ARIAL, size=10, bold=True, color="1F2A36")
F_TITLE = Font(name=ARIAL, size=14, bold=True, color="1F2A36")
F_NOTE = Font(name=ARIAL, size=9, italic=True, color="595959")
FILL_HEAD = PatternFill("solid", fgColor="DCE3EA")
FILL_KEY = PatternFill("solid", fgColor="FFF2CC")
FILL_OUT = PatternFill("solid", fgColor="E2EFDA")
THIN = Border(bottom=Side(style="thin", color="A6A6A6"))

PCT, PCT2 = "0.0%", "0.00%"
USD0, NUM0, NUM1, NUM3 = "#,##0;(#,##0);-", "#,##0", "#,##0.0", "0.000"
CENTS = '0.000 "¢"'


def load(name):
    return list(csv.DictReader((ROOT / "data" / name).read_text().splitlines()))


def num(x):
    return float(x) if x not in ("", None) else None


class Book:
    def __init__(self):
        self.wb = Workbook()
        self.wb.remove(self.wb.active)

    def sheet(self, name, title, note=None, widths=None):
        ws = self.wb.create_sheet(name)
        ws.sheet_view.showGridLines = False
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws["A1"] = title
        ws["A1"].font = F_TITLE
        if note:
            ws["A2"] = note
            ws["A2"].font = F_NOTE
        for i, w in enumerate(widths or [], start=1):
            ws.column_dimensions[col(i)].width = w
        return ws

    def name(self, name, ref):
        self.wb.defined_names[name] = DefinedName(name, attr_text=ref)


def put(ws, ref, value, font=F_BASE, fmt=None, fill=None, bold=False):
    c = ws[ref]
    c.value = value
    c.font = Font(name=ARIAL, size=10, bold=True, color=font.color) if bold else font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    return c


def header(ws, row, labels, start=1):
    for i, label in enumerate(labels, start=start):
        c = ws.cell(row=row, column=i, value=label)
        c.font, c.fill, c.border = F_HEAD, FILL_HEAD, THIN
        c.alignment = Alignment(wrap_text=True, vertical="bottom")


def pvf(r, n, g):
    """Excel text for sum_{t=1..n} (1+g)^(t-1)/(1+r)^t, closed form."""
    q = f"((1+{g})/(1+{r}))"
    return f"({q}*(1-{q}^{n})/((1-{q})*(1+{g})))"


def annuity(r, n):
    return f"((1-(1+{r})^-{n})/{r})"


# ---------------------------------------------------------------- charts
C_INK, C_AMBER, C_AMBER_PALE, C_BLUE, C_TEAL, C_GREY = "1F2A36", "C2780B", "E8BF7A", "3A5FA8", "1A9A8A", "A3ACB5"


def helper(ws, first_col, top, labels, rows, fmt):
    """Chart feeder cells, right of the tab's tables. They only read other cells; nothing reads them but the chart.
    Labels take the cells' number format, the one thing that survives LibreOffice into Excel; ";;" hides a zero."""
    c0 = col(first_col)
    put(ws, f"{c0}{top - 1}", "Chart helper: feeds the chart only", F_NOTE)
    header(ws, top, labels, start=first_col)
    for j in range(len(labels)):
        ws.column_dimensions[col(first_col + j)].width = 14 if j else 28
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            put(ws, f"{col(first_col + j)}{top + 1 + i}", v, fmt=fmt.get(j, "0.00") if j else None)


def add_chart(ws, anchor, title, cats, series, size=(19, 7.5), kind="col", stacked=False, axis_fmt="0.0", gap=60, legend=True,
              low_labels=False, zero=True):
    """series = [(cell with the name, value range, colour or None for an invisible base, show labels)].
    Titles describe the data and do not state a finding, because the numbers move when an input does."""
    ch = LineChart() if kind == "line" else BarChart()
    if kind != "line":
        ch.type, ch.gapWidth, ch.overlap = kind, gap, 100 if stacked else 0
        ch.grouping = "stacked" if stacked else "clustered"
    small = lambda size_=900, bold=False, color="52514E": CharacterProperties(sz=size_, b=bold, latin=DrawingFont(typeface=ARIAL), solidFill=color)
    rich = lambda **k: RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=small(**k)), endParaRPr=small(**k))])
    for name, rng, colour, label in series:
        x = Series(Reference(ws, range_string=f"'{ws.title}'!{rng}"))
        x.tx = SeriesLabel(strRef=StrRef(f"'{ws.title}'!{name}"))
        x.cat = AxDataSource(strRef=StrRef(f"'{ws.title}'!{cats}"))
        if kind == "line":
            x.smooth = False
            x.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill=colour, w=28575))
            x.marker.symbol, x.marker.size = "circle", 7
            x.marker.graphicalProperties = GraphicalProperties(solidFill=colour)
        else:
            x.graphicalProperties = GraphicalProperties(noFill=True) if colour is None else GraphicalProperties(solidFill=colour)
            x.graphicalProperties.line.noFill = True
            x.invertIfNegative = False
        if label:
            x.dLbls = DataLabelList(showVal=True, showSerName=False, showCatName=False, showLegendKey=False, showPercent=False,
                                    txPr=rich(color=C_INK), dLblPos="t" if kind == "line" else "ctr" if stacked else "outEnd")
        ch.series.append(x)
    ch.title = title
    ch.title.tx.rich.p[0].pPr = ParagraphProperties(defRPr=small(1100, True, C_INK))
    for run in ch.title.tx.rich.p[0].r:
        run.rPr = small(1100, True, C_INK)
    ch.title.overlay = False
    for ax in (ch.x_axis, ch.y_axis):
        ax.delete, ax.txPr = False, rich()
    ch.y_axis.number_format, ch.y_axis.majorTickMark = axis_fmt, "none"
    ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="D9DEE3", w=9525))
    ch.y_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(noFill=True))
    ch.x_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill="A3ACB5", w=9525))
    if zero:
        ch.y_axis.scaling.min = 0
    if low_labels:
        ch.x_axis.tickLblPos = "low"
    if kind == "bar":  # Excel draws the first category at the bottom; flip it so the chart reads like the table
        ch.x_axis.scaling.orientation = "maxMin"
        ch.y_axis.crosses = "max"
    if legend:
        ch.legend.position, ch.legend.overlay, ch.legend.txPr = "b", False, rich()
        ch.legend.legendEntry = [LegendEntry(idx=i, delete=True) for i, x in enumerate(series) if x[2] is None]
    else:
        ch.legend = None
    ch.width, ch.height = size
    for row in ws.iter_rows():  # fix wrapped header rows now: LibreOffice grows them after placing the chart, which would then sit too high
        lines = [len(wrap(str(c.value), int(0.85 * ws.column_dimensions[c.column_letter].width))) for c in row if c.value and c.alignment.wrap_text]
        if lines:
            ws.row_dimensions[row[0].row].height = 13 * max(lines) + 3
    ws.add_chart(ch, anchor)


# ---------------------------------------------------------------- scenario rows
SCEN_COLS = ["Case", "Capex USD/kWac", "Energy kWh/kWac", "O&M USD/kWac-yr", "Degradation",
             "O&M escalation", "Cost of debt", "Cost of equity", "Gearing", "Tax rate", "PPA years",
             "Depreciation years", "WACC (after tax)", "PV factor: energy", "PV factor: O&M",
             "Shield factor", "Required tariff (USc/kWh)"]


def scenario_table(ws, top, rows, first_col=1):
    """One closed-form tariff per row. `rows` = [(label, [11 input formulas])]; returns {label: tariff cell}."""
    header(ws, top, SCEN_COLS, start=first_col)
    out = {}
    for i, (label, inputs) in enumerate(rows):
        r = top + 1 + i
        c = [col(first_col + k) for k in range(len(SCEN_COLS))]
        ws[f"{c[0]}{r}"] = label
        ws[f"{c[0]}{r}"].font = F_BASE
        fmts = [USD0, NUM0, NUM1, PCT2, PCT, PCT2, PCT2, PCT, PCT, NUM0, NUM0]
        for k, (f, fmt) in enumerate(zip(inputs, fmts), start=1):
            put(ws, f"{c[k]}{r}", f, F_LINK, fmt)
        cap, en, om, dg, esc, kd, ke, gr, tx, n, dep = (f"{c[k]}{r}" for k in range(1, 12))
        put(ws, f"{c[12]}{r}", f"={gr}*{kd}*(1-{tx})+(1-{gr})*{ke}", fmt=PCT2)
        w = f"{c[12]}{r}"
        put(ws, f"{c[13]}{r}", f"={pvf(w, n, '-' + dg)}", fmt=NUM3)
        put(ws, f"{c[14]}{r}", f"={pvf(w, n, esc)}", fmt=NUM3)
        put(ws, f"{c[15]}{r}", f"={tx}*{annuity(w, dep)}/{dep}", fmt=NUM3)
        pe, po, sh = f"{c[13]}{r}", f"{c[14]}{r}", f"{c[15]}{r}"
        put(ws, f"{c[16]}{r}", f"=100*({cap}*(1-{sh})+(1-{tx})*{om}*{po})/((1-{tx})*{en}*{pe})",
            fmt=CENTS, fill=FILL_OUT)
        out[label] = f"'{ws.title}'!${c[16]}${r}"
    return out


BASE = ["=CAPEX", "", "=OPEX", "=DEGR", "=OPEX_ESC", "=KD_KSA", "=EQ_HURDLE", "=GEAR_WACC", "=TAX_KSA",
        "=PPA_YEARS", "=DEP_YEARS"]


# ---------------------------------------------------------------- sheets
def build(out=OUT):
    bk = Book()
    wb = bk.wb
    assumptions = load("assumptions.csv")
    tracker = load("tracker.csv")
    sources = load("sources.csv")
    capex_ev = load("capex_evidence.csv")
    yields = {}
    for r in load("yield.csv"):
        for p in r["projects"].split(";"):
            yields[p] = r

    cover = bk.sheet("Cover", "Saudi NREP solar tariffs: what drives a ~1.1 ¢/kWh bid, and can Oman match it?",
                     widths=[3, 66, 14, 90])

    # Inputs -----------------------------------------------------------
    ws = bk.sheet("Inputs", "Inputs and assumptions",
                  "Blue = input. Low/High feed the sensitivity tab. Type: Reported (from a source), Derived (calculated from sources), Assumed.",
                  widths=[16, 11, 42, 11, 11, 11, 20, 10, 12, 80])
    header(ws, 4, ["ID", "Section", "Parameter", "Value", "Low", "High", "Unit", "Type", "Source", "Rationale"])
    fmt_for = {"per yr": PCT2, "share": PCT2, "share of capex": PCT, "AC output per kWdc": PCT}
    late = ("Credit", "Drivers", "Roadmap", "Trade", "Evidence")  # written after the Derived block so existing cells keep their place

    def input_row(a, r):
        fmt = fmt_for.get(a["unit"], "#,##0.000" if float(a["value"]) < 10 else NUM0)
        put(ws, f"A{r}", a["id"])
        put(ws, f"B{r}", a["section"])
        put(ws, f"C{r}", a["parameter"])
        for c, k in (("D", "value"), ("E", "low"), ("F", "high")):
            put(ws, f"{c}{r}", float(a[k]), F_INPUT, fmt, FILL_KEY if c == "D" and a["type"] == "Assumed" else None)
        for c, k in (("G", "unit"), ("H", "type"), ("I", "source_id"), ("J", "rationale")):
            put(ws, f"{c}{r}", a[k])
        bk.name(a["id"], f"Inputs!$D${r}")
        bk.name(a["id"] + "_LO", f"Inputs!$E${r}")
        bk.name(a["id"] + "_HI", f"Inputs!$F${r}")

    r = 5
    for a in assumptions:
        if a["section"] not in late:
            input_row(a, r)
            r += 1

    r += 1
    put(ws, f"A{r}", "Derived", bold=True)
    r += 1
    header(ws, r, ["ID", "", "Parameter", "Value", "", "", "Unit", "", "", "Formula logic"])
    derived = [
        ("YIELD_CAL", "AC energy per kWac per kWh/kWp of PVGIS tracked yield",
         "=YIELD_CAL_KSA7", "#,##0.000", "ratio", "Mean of seven Saudi plants: planned output / (MWac x PVGIS yield), Yield tab"),
        ("OMN_YIELD_CAL", "The same factor for Oman, from energy bought in 2025", "=YIELD_CAL_OMN2", "#,##0.000", "ratio",
         "Midpoint of Ibri II (best full year) and Manah II (floor), Yield tab"),
        ("KD_KSA", "Cost of senior debt (KSA), priced today", "=BASE_RATE+MARGIN", PCT2, "per yr", "December 2026 swap + margin"),
        ("WACC_KSA", "Hurdle WACC, nominal after tax (KSA), priced today",
         "=GEAR_WACC*KD_KSA*(1-TAX_KSA)+(1-GEAR_WACC)*EQ_HURDLE", PCT2, "per yr", "Gearing x Kd x (1-t) + equity share x Ke"),
        ("KD_KSA_AWARD", "Cost of senior debt (KSA), at Najran's award", "=SWAP10_DEC25+MARGIN", PCT2, "per yr",
         "December 2025 swap + margin; judges the bids already made"),
        ("WACC_KSA_AWARD", "Hurdle WACC, nominal after tax (KSA), at Najran's award",
         "=GEAR_WACC*KD_KSA_AWARD*(1-TAX_KSA)+(1-GEAR_WACC)*EQ_HURDLE", PCT2, "per yr", "As above; the equity hurdle is held at both dates"),
        ("REAL_KSA", "Award-date hurdle WACC in real terms", "=(1+WACC_KSA_AWARD)/(1+US_CPI)-1", PCT2, "per yr", "Fisher"),
        ("KD_OMN", "Cost of senior debt (Oman)", "=KD_KSA+DS_OMN-DS_KSA", PCT2, "per yr", "KSA debt cost + sovereign default spread gap"),
        ("OMN_HR_HHV", "Oman's gas plant heat rate on the higher heating value", "=OMN_HR*GAS_HHV", "0.00", "MMBtu/MWh",
         "Accounts basis x 1.114; used wherever gas is priced as LNG or for industry"),
        ("KE_OMN", "Cost of equity (Oman)", "=EQ_HURDLE+CRP_OMN-CRP_KSA", PCT2, "per yr", "KSA hurdle + country risk premium gap"),
    ]
    for name, label, f, fmt, unit, logic in derived:
        r += 1
        put(ws, f"A{r}", name)
        put(ws, f"C{r}", label)
        put(ws, f"D{r}", f, fmt=fmt, fill=FILL_OUT)
        put(ws, f"G{r}", unit)
        put(ws, f"J{r}", logic, F_NOTE)
        bk.name(name, f"Inputs!$D${r}")
    r += 2
    put(ws, f"A{r}", "Credit, cost drivers, roadmap, trade and evidence", bold=True)
    header(ws, r + 1, ["ID", "Section", "Parameter", "Value", "Low", "High", "Unit", "Type", "Source", "Rationale"])
    r += 1
    for a in assumptions:
        if a["section"] in late:
            r += 1
            input_row(a, r)
    units = {a["id"]: a["unit"] for a in assumptions}
    ws.freeze_panes = "D5"

    # Tracker ----------------------------------------------------------
    ws = bk.sheet("Tracker", "Tariff tracker: Saudi utility-scale PV awards and GCC comparators",
                  "Reported values in blue; column X restates every tariff in US cents/kWh at the SAR peg. In analysis = Y means a tariff with a usable site.",
                  widths=[12, 28, 7, 10, 10, 6, 8, 8, 9, 9, 9, 11, 9, 40, 11, 8, 8, 9, 6, 11, 6, 14, 50, 11])
    cols = ["id", "project", "country", "offtaker", "track", "round", "tech", "mw_ac", "tariff_usc",
            "tariff_halala", "tariff_sar", "tariff_basis", "date", "consortium", "region", "lat", "lon",
            "loc_quality", "ppa_years", "status", "in_analysis", "source_ids", "note"]
    header(ws, 4, ["ID", "Project", "Country", "Offtaker", "Track", "Round", "Tech", "MWac", "USc/kWh",
                   "Halala/kWh", "SAR/kWh", "Tariff basis", "Date", "Consortium", "Region", "Lat", "Lon",
                   "Location", "PPA yrs", "Status", "In analysis", "Sources", "Note", "Tariff USc/kWh"])
    numeric = {"mw_ac", "tariff_usc", "tariff_halala", "tariff_sar", "lat", "lon", "ppa_years"}
    for i, t in enumerate(tracker):
        r = 5 + i
        for j, k in enumerate(cols, start=1):
            v = num(t[k]) if k in numeric else t[k]
            c = ws.cell(row=r, column=j, value=v)
            c.font = F_INPUT if k in numeric or k == "date" else F_BASE
            if k == "mw_ac":
                c.number_format = NUM0
        put(ws, f"X{r}", f'=IF(I{r}<>"",I{r},IF(J{r}<>"",J{r}/FX_SAR,IF(K{r}<>"",K{r}*100/FX_SAR,"")))',
            fmt=CENTS)
        put(ws, f"Y{r}", t["lead_sponsor"])
        put(ws, f"Z{r}", f'=IF(AND(U{r}="Y",X{r}<>""),H{r}*X{r},0)', fmt=NUM0)
        put(ws, f"AA{r}", f'=IF(AND(U{r}="Y",X{r}<>""),H{r},0)', fmt=NUM0)
    last_tr = 4 + len(tracker)
    for c, label in (("Y", "Lead sponsor"), ("Z", "MW x tariff (analysed)"), ("AA", "MW with tariff (analysed)")):
        header(ws, 4, [label], start=ws[f"{c}4"].column)
        ws.column_dimensions[c].width = 16
    ws.freeze_panes = "C5"
    rt = lambda c: f"Tracker!${c}$5:${c}${last_tr}"
    awarded = f'{rt("C")},"KSA",{rt("G")},"PV",{rt("L")},"<>pending"'
    r = last_tr + 3
    put(ws, f"A{r}", "Sponsor league: Saudi utility PV awards (both tracks)", bold=True)
    header(ws, r + 1, ["Lead sponsor", "GW awarded", "Projects", "MW-weighted tariff (USc/kWh, disclosed)"])
    sponsors = sorted({t["lead_sponsor"] for t in tracker if t["country"] == "KSA" and t["lead_sponsor"]},
                      key=lambda x: (-sum(float(t["mw_ac"]) for t in tracker if t["lead_sponsor"] == x and t["country"] == "KSA"), x))
    sp_top = r + 2
    for i, sp in enumerate(sponsors):
        rr = sp_top + i
        put(ws, f"A{rr}", sp)
        put(ws, f"B{rr}", f'=SUMIFS({rt("H")},{awarded},{rt("Y")},A{rr})/1000', fmt="0.0")
        put(ws, f"C{rr}", f'=COUNTIFS({awarded},{rt("Y")},A{rr})', fmt="0")
        put(ws, f"D{rr}", f'=IFERROR(SUMIFS({rt("Z")},{rt("C")},"KSA",{rt("Y")},A{rr})/SUMIFS({rt("AA")},{rt("C")},"KSA",{rt("Y")},A{rr}),"")',
            fmt=CENTS)
    bk.name("SPONSOR_TABLE", f"Tracker!$A${sp_top}:$D${sp_top + len(sponsors) - 1}")
    put(ws, f"A{sp_top + len(sponsors)}", "Total", bold=True)
    put(ws, f"B{sp_top + len(sponsors)}", f"=SUM(B{sp_top}:B{sp_top + len(sponsors) - 1})", fmt="0.0", bold=True)
    bk.name("KSA_PV_AWARDED_GW", f"Tracker!$B${sp_top + len(sponsors)}")
    bk.name("AVG_TARIFF_KSA", f"Tracker!$D${sp_top + len(sponsors)}")
    put(ws, f"D{sp_top + len(sponsors)}", f'=SUMIFS({rt("Z")},{rt("C")},"KSA")/SUMIFS({rt("AA")},{rt("C")},"KSA")',
        fmt=CENTS, bold=True)

    # Yield ------------------------------------------------------------
    ws = bk.sheet("Yield", "Site resource: PVGIS 5.3 (SARAH3) horizontal single-axis tracking, calibrated to seven Saudi plants and two in Oman",
                  "Column F is the PVGIS annual yield with zero system loss (temperature, angle and spectral losses only). Column H applies the Omani factor to Omani sites and the Saudi factor to the rest.",
                  widths=[12, 28, 8, 8, 10, 14, 14, 14, 10, 3, 12, 10, 12, 14, 10, 60])
    header(ws, 4, ["ID", "Project", "Lat", "Lon", "Location", "PVGIS yield kWh/kWp-yr", "POA irradiation kWh/m2-yr",
                   "AC energy kWh/kWac-yr", "AC capacity factor"])
    y_rows = [t for t in tracker if t["id"] in yields]
    for i, t in enumerate(y_rows):
        r = 5 + i
        yv = yields[t["id"]]
        put(ws, f"A{r}", t["id"])
        put(ws, f"B{r}", t["project"])
        put(ws, f"C{r}", float(t["lat"]), F_INPUT, "0.00")
        put(ws, f"D{r}", float(t["lon"]), F_INPUT, "0.00")
        put(ws, f"E{r}", t["loc_quality"])
        put(ws, f"F{r}", float(yv["yield_kwh_kwp_yr"]), F_INPUT, NUM0)
        put(ws, f"G{r}", float(yv["poa_kwh_m2_yr"]), F_INPUT, NUM0)
        put(ws, f"H{r}", f"=F{r}*{'OMN_YIELD_CAL' if t['country'] == 'Oman' else 'YIELD_CAL'}", fmt=NUM0)
        put(ws, f"I{r}", f"=H{r}/8760", fmt=PCT)
        if t["id"] == "IBRI3":
            bk.name("E_OMN", f"Yield!$H${r}")
    # Calibration: delivered kWh per kWac over PVGIS kWh per kWp, one plant a row
    header(ws, 4, ["Plant", "MWac", "GWh a year", "PVGIS kWh/kWp", "Factor", "Basis"], start=11)
    mw_of = lambda i: f"INDEX(Tracker!$H:$H,MATCH({i},Tracker!$A:$A,0))"
    cal = [("SAKAKA", "SAKAKA_GWH"), ("SUDAIR", "PLAN_GWH_SUDAIR"), ("ARRASS1", "PLAN_GWH_ARRASS1"),
           ("SHUAIBAH1", "PLAN_GWH_SHUAIBAH1"), ("JEDDAH", "PLAN_GWH_JEDDAH"), ("RABIGH1", "PLAN_GWH_RABIGH1"),
           ("QURAYYAT", "PLAN_GWH_QURAYYAT"), ("IBRI2", "IBRI2_GWH_2025"), ("MANAH2", "MANAH2_GWH_2025"),
           ("MANAH1", "MANAH1_GWH_2025")]
    basis = {"IBRI2": "Bought in 2025, fourth full year", "MANAH2": "Bought in 2025, probably with ramp-up: a floor",
             "MANAH1": "Bought from 5 March 2025: part year, not used"}
    for i, (pid, gwh) in enumerate(cal):
        r = 5 + i
        put(ws, f"K{r}", pid)
        put(ws, f"L{r}", f"={mw_of(f'K{r}')}", F_LINK, NUM0)
        put(ws, f"M{r}", f"={gwh}", F_LINK, NUM0)
        put(ws, f"N{r}", f"=INDEX($F:$F,MATCH(K{r},$A:$A,0))", F_LINK, NUM0)
        put(ws, f"O{r}", f"=M{r}*1000/L{r}/N{r}", fmt="0.000")
        put(ws, f"P{r}", basis.get(pid, "Planned output, published December 2021"), F_NOTE)
        bk.name(f"CAL_{pid}", f"Yield!$O${r}")
    for i, (label, f, name) in enumerate([("Saudi factor, mean of seven", "=AVERAGE(O5:O11)", "YIELD_CAL_KSA7"),
                                          ("Omani factor, midpoint of two", "=AVERAGE(O12:O13)", "YIELD_CAL_OMN2")]):
        put(ws, f"K{16 + i}", label, bold=True)
        put(ws, f"O{16 + i}", f, fmt="0.000", fill=FILL_OUT)
        bk.name(name, f"Yield!$O${16 + i}")
    put(ws, "K18", "Manah II over Ibri II, output per MWp")
    put(ws, "O18", "=M13/MANAH2_MWP/(M12/IBRI2_MWP)", fmt=PCT)
    g = 4 + len(y_rows) + 3
    put(ws, f"A{g}", "PVGIS grid: one-degree samples over Saudi Arabia and Oman (same settings as column F)", bold=True)
    grid = load("yield_grid.csv")
    g_top, g_bot = g + 12, g + 11 + len(grid)
    gr = lambda c: f"${c}${g_top}:${c}${g_bot}"
    site = lambda i: f'INDEX($F$5:$F${4 + len(y_rows)},MATCH("{i}",$A$5:$A${4 + len(y_rows)},0))'
    beats = lambda i, cty: f'=COUNTIFS({gr("C")},"{cty}",{gr("D")},"<"&{site(i)})/COUNTIF({gr("C")},"{cty}")'
    stats = [("GRID_CELLS", "Grid samples", f'=COUNT({gr("D")})', "0"),
             ("GRID_SAU_MIN", "Lowest Saudi sample", f'=_xlfn.MINIFS({gr("D")},{gr("C")},"SAU")', NUM0),
             ("GRID_SAU_MAX", "Highest Saudi sample", f'=_xlfn.MAXIFS({gr("D")},{gr("C")},"SAU")', NUM0),
             ("GRID_OMN_MAX", "Highest Omani sample", f'=_xlfn.MAXIFS({gr("D")},{gr("C")},"OMN")', NUM0),
             ("GRID_NAJRAN_BEATS", "Share of Saudi samples Najran beats", beats("NAJRAN", "SAU"), PCT),
             ("GRID_SAMTAH_BEATS", "Share of Saudi samples Samtah beats", beats("SAMTAH", "SAU"), PCT),
             ("GRID_IBRI_BEATS_SAU", "Share of Saudi samples Ibri beats", beats("IBRI3", "SAU"), PCT),
             ("GRID_IBRI_BEATS_OMN", "Share of Omani samples Ibri beats", beats("IBRI3", "OMN"), PCT)]
    for i, (name, label, f, fmt) in enumerate(stats):
        put(ws, f"B{g + 1 + i}", label)
        put(ws, f"F{g + 1 + i}", f, fmt=fmt, fill=FILL_OUT)
        bk.name(name, f"Yield!$F${g + 1 + i}")
    header(ws, g_top - 1, ["Lat", "Lon", "Country", "PVGIS yield kWh/kWp-yr"])
    for i, p in enumerate(grid):
        rr = g_top + i
        put(ws, f"A{rr}", float(p["lat"]), F_INPUT, "0.0")
        put(ws, f"B{rr}", float(p["lon"]), F_INPUT, "0.0")
        put(ws, f"C{rr}", p["country"])
        put(ws, f"D{rr}", float(p["yield_kwh_kwp_yr"]), F_INPUT, NUM0)
    bk.name("YIELD_GRID", f"Yield!$A${g_top}:$D${g_bot}")
    ws.freeze_panes = "C5"

    # Capex ------------------------------------------------------------
    ws = bk.sheet("Capex", "Capex triangulation (USD per kWac)",
                  "Four independent views of what a 2025-26 Saudi GW-scale PV plant costs.",
                  widths=[14, 32, 8, 8, 11, 9, 8, 9, 9, 11, 12])
    header(ws, 4, ["ID", "Project", "Country", "MWac", "Total cost", "Currency", "PPA yrs", "Vintage",
                   "Source", "USD m", "USD/kWac"])
    for i, e in enumerate(capex_ev):
        r = 5 + i
        put(ws, f"A{r}", e["id"])
        put(ws, f"B{r}", e["project"])
        put(ws, f"C{r}", e["country"])
        put(ws, f"D{r}", float(e["mw_ac"]), F_INPUT, NUM0)
        put(ws, f"E{r}", float(e["total_cost"]), F_INPUT, NUM0)
        put(ws, f"F{r}", e["currency"])
        put(ws, f"G{r}", num(e["ppa_years"]), F_INPUT)
        put(ws, f"H{r}", int(e["vintage"]), F_INPUT, "0")
        put(ws, f"I{r}", e["source_id"])
        put(ws, f"J{r}", f'=IF(F{r}="SAR m",E{r}/FX_SAR,E{r})', fmt=NUM0)
        put(ws, f"K{r}", f"=J{r}*1000/D{r}", fmt=NUM0)
    ev_last = 4 + len(capex_ev)
    rng = lambda c: f"Capex!${c}$5:${c}${ev_last}"

    r = ev_last + 2
    put(ws, f"A{r}", "Saudi disclosed cost by vintage (simple average)", bold=True)
    header(ws, r + 1, ["Vintage", "USD/kWac", "Projects"])
    vin_top = r + 2
    for i, yr in enumerate(range(2021, 2026)):
        rr = vin_top + i
        put(ws, f"A{rr}", yr, F_INPUT, "0")
        put(ws, f"B{rr}", f'=AVERAGEIFS({rng("K")},{rng("H")},A{rr},{rng("C")},"KSA")', fmt=NUM0)
        put(ws, f"C{rr}", f'=COUNTIFS({rng("H")},A{rr},{rng("C")},"KSA")', fmt="0")
    vin_bot = vin_top + 4
    bk.name("CX_VIN", f"Capex!$A${vin_top}:$A${vin_bot}")
    bk.name("CX_AVG", f"Capex!$B${vin_top}:$B${vin_bot}")
    bk.name("CX_VIN_TABLE", f"Capex!$A${vin_top}:$C${vin_bot}")

    r = vin_bot + 2
    put(ws, f"A{r}", "Bottom-up build at 2026 prices", bold=True)
    header(ws, r + 1, ["Item", "", "", "", "Base", "Low", "High"])
    items = [("Modules", "MODULE_PRICE*1000*DCAC"), ("Freight and duties", "CB_FREIGHT"),
             ("Single-axis trackers", "CB_TRACKER*DCAC"), ("Inverters and MV", "CB_INVERTER"),
             ("Electrical BoS and civils", "CB_BOS"), ("Installation and EPC margin", "CB_EPC"),
             ("Development and owner's costs", "CB_SOFT"), ("Financing fees and IDC", "CB_FIN")]
    top = r + 2
    for i, (label, f) in enumerate(items):
        rr = top + i
        put(ws, f"A{rr}", label)
        put(ws, f"E{rr}", "=" + f, fmt=NUM0)
        lo = f.replace("MODULE_PRICE", "MODULE_PRICE_LO").replace("CB_TRACKER", "CB_TRACKER_LO").replace("*DCAC", "*DCAC_LO")
        hi = f.replace("MODULE_PRICE", "MODULE_PRICE_HI").replace("CB_TRACKER", "CB_TRACKER_HI").replace("*DCAC", "*DCAC_HI")
        if f.startswith("CB_") and "*" not in f:
            lo, hi = f + "_LO", f + "_HI"
        put(ws, f"F{rr}", "=" + lo, fmt=NUM0)
        put(ws, f"G{rr}", "=" + hi, fmt=NUM0)
    tot = top + len(items)
    cb_top, cb_tot = top, tot
    put(ws, f"A{tot}", "Total", bold=True)
    for c in "EFG":
        put(ws, f"{c}{tot}", f"=SUM({c}{top}:{c}{tot - 1})", fmt=NUM0, fill=FILL_OUT, bold=True)

    r = tot + 2
    put(ws, f"A{r}", "Football field (USD/kWac)", bold=True)
    header(ws, r + 1, ["Method", "", "", "", "Low", "High", "Point"])
    ff = r + 2
    k25 = f'{rng("H")},2025,{rng("C")},"KSA"'
    k24 = f'{rng("H")},2024,{rng("C")},"KSA"'
    football = [
        ("Disclosed, 2025 PPAs", f"=_xlfn.MINIFS({rng('K')},{k25})", f"=_xlfn.MAXIFS({rng('K')},{k25})",
         f"=AVERAGEIFS({rng('K')},{k25})"),
        ("Disclosed, 2024 financial closes", f"=_xlfn.MINIFS({rng('K')},{k24})",
         f"=_xlfn.MAXIFS({rng('K')},{k24})", f"=AVERAGEIFS({rng('K')},{k24})"),
        ("Bottom-up at 2026 prices", f"=F{tot}", f"=G{tot}", f"=E{tot}"),
        ("IRENA Saudi 2025 (commissioned)", "=IRENA_TIC_KSA*DCAC_LO", "=IRENA_TIC_KSA*DCAC_HI",
         "=IRENA_TIC_KSA*DCAC"),
        ("Implied by 2025 tariffs at hurdle WACC", "=_xlfn.MINIFS(Engine!$T:$T,Engine!$G:$G,2025)",
         "=_xlfn.MAXIFS(Engine!$T:$T,Engine!$G:$G,2025)", "=AVERAGEIFS(Engine!$T:$T,Engine!$G:$G,2025)"),
    ]
    for i, (label, lo, hi, pt) in enumerate(football):
        rr = ff + i
        put(ws, f"A{rr}", label)
        put(ws, f"E{rr}", lo, fmt=NUM0)
        put(ws, f"F{rr}", hi, fmt=NUM0)
        put(ws, f"G{rr}", pt, fmt=NUM0, fill=FILL_OUT)
    bk.name("FF_TABLE", f"Capex!$A${ff}:$G${ff + len(football) - 1}")
    bk.name("CX_DISCLOSED_2025", f"Capex!$G${ff}")
    bk.name("CX_BOTTOMUP", f"Capex!$G${ff + 2}")
    bk.name("CX_IMPLIED_2025", f"Capex!$G${ff + 4}")

    # Engine -----------------------------------------------------------
    ws = bk.sheet("Engine", "LCOE engine: what each awarded tariff implies",
                  "One row per tariff. Closed-form after-tax LCOE at the award-date hurdle WACC (December 2025 swap, the nearest to Round 6). Implied capex = the capex at which the tariff earns exactly the hurdle; IRR = return at the disclosed cost of that project, or its vintage average where none is published.",
                  widths=[12, 24, 7, 9, 6, 9, 8, 7, 7, 10, 10, 8, 8, 8, 9, 8, 9, 9, 8, 11, 11, 11, 10, 10, 8, 9, 10, 11])
    hdr = ["ID", "Project", "Country", "Track", "Round", "Date", "Vintage", "MWac", "PPA yrs",
           "Tariff USc/kWh", "Energy kWh/kWac", "AC CF", "Hurdle WACC", "q energy", "PV factor energy",
           "q O&M", "PV factor O&M", "Dep. annuity", "Tax shield", "Implied capex USD/kWac",
           "Required tariff at base capex (USc)", "Disclosed capex (own, else vintage avg)", "Implied vs disclosed",
           "Project IRR at disclosed capex", "q real", "PV factor real", "Real-equivalent tariff (USc)",
           "Tariff at reference yield (USc)"]
    header(ws, 4, hdr)
    eng = [t for t in tracker if t["in_analysis"] == "Y" and t["id"] in yields]
    e_top, e_bot = 5, 4 + len(eng)
    tr = lambda c: f"Tracker!${c}$5:${c}${last_tr}"
    for i, t in enumerate(eng):
        r = e_top + i
        m = f"MATCH($A{r},{tr('A')},0)"
        put(ws, f"A{r}", t["id"])
        put(ws, f"B{r}", t["project"])
        for c, src in (("C", "C"), ("D", "E"), ("E", "F"), ("F", "M"), ("H", "H"), ("I", "S")):
            put(ws, f"{c}{r}", f"=INDEX({tr(src)},{m})", F_LINK, NUM0 if c in "HI" else None)
        put(ws, f"G{r}", f"=VALUE(LEFT(F{r},4))", fmt="0")
        put(ws, f"J{r}", f"=INDEX({tr('X')},{m})", F_LINK, CENTS)
        put(ws, f"K{r}", f"=INDEX(Yield!$H:$H,MATCH($A{r},Yield!$A:$A,0))", F_LINK, NUM0)
        put(ws, f"L{r}", f"=K{r}/8760", fmt=PCT)
        put(ws, f"M{r}", "=WACC_KSA_AWARD", F_LINK, PCT2)
        put(ws, f"N{r}", f"=(1-DEGR)/(1+M{r})", fmt="0.0000")
        put(ws, f"O{r}", f"=N{r}*(1-N{r}^I{r})/((1-N{r})*(1-DEGR))", fmt=NUM3)
        put(ws, f"P{r}", f"=(1+OPEX_ESC)/(1+M{r})", fmt="0.0000")
        put(ws, f"Q{r}", f"=P{r}*(1-P{r}^I{r})/((1-P{r})*(1+OPEX_ESC))", fmt=NUM3)
        put(ws, f"R{r}", f"=(1-(1+M{r})^-DEP_YEARS)/M{r}", fmt=NUM3)
        put(ws, f"S{r}", f"=TAX_KSA*R{r}/DEP_YEARS", fmt="0.0000")
        put(ws, f"T{r}", f"=(1-TAX_KSA)*(J{r}/100*K{r}*O{r}-OPEX*Q{r})/(1-S{r})", fmt=NUM0, fill=FILL_OUT)
        put(ws, f"U{r}", f"=100*(CAPEX*(1-S{r})+(1-TAX_KSA)*OPEX*Q{r})/((1-TAX_KSA)*K{r}*O{r})", fmt=CENTS)
        put(ws, f"V{r}", f'=IFERROR(INDEX({rng("K")},MATCH(A{r},{rng("A")},0)),IFERROR(INDEX(CX_AVG,MATCH(G{r},CX_VIN,0)),""))',
            F_LINK, NUM0)
        put(ws, f"W{r}", f'=IF(V{r}="","",T{r}/V{r}-1)', fmt=PCT)
        put(ws, f"X{r}", f'=IF(V{r}="","",Engine_CF!$AP{r})', F_LINK, PCT, FILL_OUT)
        put(ws, f"Y{r}", f"=(1-DEGR)*(1+US_CPI)/(1+M{r})", fmt="0.0000")
        put(ws, f"Z{r}", f"=Y{r}*(1-Y{r}^I{r})/((1-Y{r})*(1-DEGR))", fmt=NUM3)
        put(ws, f"AA{r}", f"=J{r}*O{r}/Z{r}", fmt=CENTS)
        put(ws, f"AB{r}", f"=J{r}*K{r}/E_REF", fmt=CENTS)
        bk.name(f"E_{t['id']}", f"Engine!$K${r}")
        bk.name(f"T_{t['id']}", f"Engine!$J${r}")
        bk.name(f"IMPL_{t['id']}", f"Engine!$T${r}")
        bk.name(f"IRR_{t['id']}", f"Engine!$X${r}")
        bk.name(f"REAL_{t['id']}", f"Engine!$AA${r}")
    ref = e_bot + 2
    put(ws, f"A{ref}", "Reference yield (Saudi rows, mean)")
    put(ws, f"K{ref}", f'=AVERAGEIFS(K{e_top}:K{e_bot},C{e_top}:C{e_bot},"KSA")', fmt=NUM0, fill=FILL_OUT)
    bk.name("E_REF", f"Engine!$K${ref}")
    ws.freeze_panes = "C5"

    # Engine_CF --------------------------------------------------------
    ws = bk.sheet("Engine_CF", "Unlevered after-tax cash flows at the disclosed cost of each vintage (USD/kWac)",
                  "Feeds Engine column X. Year 0 = capex; years 1..PPA = EBITDA less tax on (EBITDA - depreciation).",
                  widths=[12, 10, 10, 10, 8] + [7] * (YEARS + 1) + [9])
    header(ws, 4, ["ID", "Tariff USD/kWh", "Energy kWh/kWac", "Capex USD/kWac", "PPA yrs"]
           + [str(t) for t in range(YEARS + 1)] + ["IRR"])
    for t in range(YEARS + 1):
        put(ws, f"{col(6 + t)}3", t, fmt="0")
    for i, t in enumerate(eng):
        r = e_top + i
        put(ws, f"A{r}", t["id"])
        put(ws, f"B{r}", f"=Engine!J{r}/100", F_LINK, "0.00000")
        put(ws, f"C{r}", f"=Engine!K{r}", F_LINK, NUM0)
        put(ws, f"D{r}", f"=Engine!V{r}", F_LINK, NUM0)
        put(ws, f"E{r}", f"=Engine!I{r}", F_LINK, NUM0)
        put(ws, f"F{r}", f'=IF($D{r}="","",-$D{r})', fmt=NUM1)
        for k in range(1, YEARS + 1):
            c = col(6 + k)
            put(ws, f"{c}{r}",
                f'=IF($D{r}="","",IF({c}$3<=$E{r},($B{r}*$C{r}*(1-DEGR)^({c}$3-1)-OPEX*(1+OPEX_ESC)^({c}$3-1))*(1-TAX_KSA)'
                f'+TAX_KSA*IF({c}$3<=DEP_YEARS,$D{r}/DEP_YEARS,0),0))', fmt=NUM1)
        put(ws, f"AP{r}", f'=IF($D{r}="","",IRR(F{r}:{col(6 + YEARS)}{r}))', fmt=PCT2, fill=FILL_OUT)
    ws.freeze_panes = "F5"

    # PF_Model ---------------------------------------------------------
    ws = bk.sheet("PF_Model", "Single-asset project finance model (per kWac)",
                  "Pick a project in C4. Debt is sculpted to the minimum DSCR on CFADS after unlevered tax, then capped by gearing. No circular references.",
                  widths=[3, 34, 12] + [8] * YEARS)
    put(ws, "B4", "Project", bold=True)
    put(ws, "C4", "NAJRAN", F_INPUT, fill=FILL_KEY)
    dv = DataValidation(type="list", formula1=f"=Engine!$A${e_top}:$A${e_bot}", allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("C4")
    pf_in = [
        ("Tariff (USD/kWh)", "=INDEX(Engine!$J:$J,MATCH($C$4,Engine!$A:$A,0))/100", "0.00000"),
        ("AC energy year 1 (kWh/kWac)", "=INDEX(Engine!$K:$K,MATCH($C$4,Engine!$A:$A,0))", NUM0),
        ("PPA years", "=INDEX(Engine!$I:$I,MATCH($C$4,Engine!$A:$A,0))", NUM0),
        ("Capex (USD/kWac): disclosed for vintage, else base",
         '=IF(INDEX(Engine!$V:$V,MATCH($C$4,Engine!$A:$A,0))="",CAPEX,INDEX(Engine!$V:$V,MATCH($C$4,Engine!$A:$A,0)))', NUM0),
        ("Cost of debt, at award", "=KD_KSA_AWARD", PCT2), ("Debt tenor (yrs)", "=TENOR", NUM0), ("Minimum DSCR", "=DSCR", "0.00x"),
        ("Maximum gearing", "=GEAR_MAX", PCT), ("Tax rate", "=TAX_KSA", PCT), ("Depreciation years", "=DEP_YEARS", NUM0),
    ]
    for i, (label, f, fmt) in enumerate(pf_in):
        put(ws, f"B{5 + i}", label)
        put(ws, f"C{5 + i}", f, F_LINK, fmt)
    T, E, N, CAP, KDc, TEN, DS, GM, TX, DEP = (f"$C${5 + i}" for i in range(10))
    Y = 17
    put(ws, f"B{Y}", "Year", bold=True)
    put(ws, f"C{Y}", 0, fmt="0", bold=True)
    for k in range(1, YEARS + 1):
        put(ws, f"{col(3 + k)}{Y}", k, fmt="0", bold=True)
    rows = [
        (18, "Operating flag", "=IF({c}$17<={N},1,0)", "0"),
        (19, "Energy (kWh/kWac)", "={E}*(1-DEGR)^({c}$17-1)*{c}18", NUM0),
        (20, "Revenue", "={c}19*{T}", NUM1),
        (21, "O&M", "=OPEX*(1+OPEX_ESC)^({c}$17-1)*{c}18", NUM1),
        (22, "EBITDA", "={c}20-{c}21", NUM1),
        (23, "Tax depreciation", "=IF({c}$17<={DEP},{CAP}/{DEP},0)", NUM1),
        (24, "Unlevered tax", "={TX}*MAX(0,{c}22-{c}23)", NUM1),
        (25, "CFADS", "={c}22-{c}24", NUM1),
        (26, "Target debt service (CFADS / DSCR)", "=IF({c}$17<={TEN},{c}25/{DS},0)", NUM1),
        (27, "Discount factor at cost of debt", "=1/(1+{KD_KSA})^{c}$17", "0.000"),
        (33, "Debt service", "={c}26*$C$32", NUM1),
        (34, "Opening balance", None, NUM1),
        (35, "Interest", "={c}34*{KD_KSA}", NUM1),
        (36, "Principal", "={c}33-{c}35", NUM1),
        (37, "Closing balance", "={c}34-{c}36", NUM1),
        (38, "Taxable income", "={c}22-{c}23-{c}35", NUM1),
        (39, "Cash tax", "={TX}*MAX(0,{c}38)", NUM1),
        (40, "Equity cash flow", "={c}22-{c}33-{c}39", NUM1),
        (41, "DSCR", '=IF({c}33>0,{c}25/{c}33,"")', "0.00x"),
        (42, "Project cash flow (unlevered, after tax)", "={c}25", NUM1),
    ]
    for rr, label, f, fmt in rows:
        put(ws, f"B{rr}", label)
        for k in range(1, YEARS + 1):
            c = col(3 + k)
            if rr == 34:
                fx = "=$C$30" if k == 1 else f"={col(2 + k)}37"
            else:
                fx = f.format(c=c, N=N, E=E, T=T, DEP=DEP, CAP=CAP, TX=TX, TEN=TEN, DS=DS, KD_KSA=KDc)
            put(ws, f"{c}{rr}", fx, fmt=fmt)
    last = col(3 + YEARS)
    summary = [
        (29, "Debt capacity at target service", f"=SUMPRODUCT(D26:{last}26,D27:{last}27)", NUM1),
        (30, "Debt raised", f"=MIN(C29,{GM}*{CAP})", NUM1),
        (31, "Gearing", f"=C30/{CAP}", PCT),
        (32, "Debt service scale", "=IF(C29>0,C30/C29,0)", "0.000"),
    ]
    for rr, label, f, fmt in summary:
        put(ws, f"B{rr}", label, bold=True)
        put(ws, f"C{rr}", f, fmt=fmt)
    put(ws, "C40", f"=-({CAP}-C30)", fmt=NUM1)
    put(ws, "C42", f"=-{CAP}", fmt=NUM1)
    outs = [
        (44, "Equity IRR", f"=IFERROR(IRR(C40:{last}40),\"n/a\")", PCT2, "PF_EQ_IRR"),
        (45, "Project IRR (unlevered, after tax)", f"=IRR(C42:{last}42)", PCT2, "PF_PROJ_IRR"),
        (46, "Minimum DSCR", f"=MIN(D41:{last}41)", "0.00x", "PF_MIN_DSCR"),
        (47, "Debt balance at end of tenor", f"=INDEX(D37:{last}37,{TEN})", NUM3, "PF_END_BAL"),
        (48, "Gearing", "=C31", PCT, "PF_GEARING"),
    ]
    for rr, label, f, fmt, name in outs:
        put(ws, f"B{rr}", label, bold=True)
        put(ws, f"C{rr}", f, fmt=fmt, fill=FILL_OUT, bold=True)
        bk.name(name, f"PF_Model!$C${rr}")
    ws.freeze_panes = "D18"

    # Sensitivity ------------------------------------------------------
    ws = bk.sheet("Sensitivity", "Najran: required tariff at the award-date hurdle WACC, one driver at a time",
                  "Each row recomputes the closed-form tariff with one input at its Low or High value. Base row equals Engine column U for Najran.",
                  widths=[30] + [10] * 16)
    drivers = [("CAPEX", 0), ("YIELD_CAL", 1), ("OPEX", 2), ("DEGR", 3), ("SWAP10_DEC25", 5), ("MARGIN", 5),
               ("EQ_HURDLE", 6), ("TAX_KSA", 8), ("PPA_YEARS", 9)]
    base_n = list(BASE)
    base_n[1], base_n[5] = "=E_NAJRAN", "=KD_KSA_AWARD"
    srows = [("Base", base_n)]
    for d, idx in drivers:
        for side in ("LO", "HI"):
            v = list(base_n)
            if d == "YIELD_CAL":
                v[1] = f"=E_NAJRAN/YIELD_CAL*YIELD_CAL_RANGE_{side}"
            elif d == "SWAP10_DEC25":
                v[5] = f"=SWAP10_DEC25_{side}+MARGIN"
            elif d == "MARGIN":
                v[5] = f"=SWAP10_DEC25+MARGIN_{side}"
            else:
                v[idx] = f"={d}_{side}"
            srows.append((f"{d} {side.lower()}", v))
    sens = scenario_table(ws, 4, srows)
    bk.name("SENS_BASE", sens["Base"])

    r = 4 + len(srows) + 3
    put(ws, f"A{r}", "Tornado summary (USc/kWh)", bold=True)
    header(ws, r + 1, ["Driver", "Low input", "High input", "Swing"])
    for i, (d, _) in enumerate(drivers):
        rr = r + 2 + i
        put(ws, f"A{rr}", d)
        put(ws, f"B{rr}", f"={sens[d + ' lo']}", F_LINK, CENTS)
        put(ws, f"C{rr}", f"={sens[d + ' hi']}", F_LINK, CENTS)
        put(ws, f"D{rr}", f"=ABS(C{rr}-B{rr})", fmt=CENTS)
    bk.name("TORNADO", f"Sensitivity!$A${r + 2}:$D${r + 1 + len(drivers)}")
    t1, t9 = r + 2, r + 1 + len(drivers)
    plain = ["Capex", "Yield factor", "O&M", "Degradation", "Swap rate at award", "Debt margin", "Equity hurdle", "Tax", "PPA length"]
    at = lambda c, i: f"INDEX(${c}${t1}:${c}${t9},MATCH(LARGE($D${t1}:$D${t9},$T{t1 + i}),$D${t1}:$D${t9},0))"
    helper(ws, 19, r + 1, ["Driver", "Rank", "Driver, by swing", "Low input", "High input"],
           [(p, i + 1, f"={at('S', i)}", f"={at('B', i)}-SENS_BASE", f"={at('C', i)}-SENS_BASE") for i, p in enumerate(plain)], {1: "0"})
    add_chart(ws, f"F{r}", "Change in Najran's required tariff at each input's low and high value (USc/kWh)", f"$U${t1}:$U${t9}",
              [(f"$V${r + 1}", f"$V${t1}:$V${t9}", C_TEAL, False), (f"$W${r + 1}", f"$W${t1}:$W${t9}", C_AMBER, False)],
              size=(20, 7), kind="bar", stacked=True, axis_fmt="+0.0;-0.0;0", gap=40, low_labels=True, zero=False)

    r = r + 2 + len(drivers) + 2
    put(ws, f"A{r}", "Required tariff (USc/kWh) at Najran's yield: capex (rows) x after-tax WACC (columns)", bold=True)
    hr = r + 1
    waccs = [0.03 + 0.005 * k for k in range(13)]
    capexes = [350 + 25 * k for k in range(13)]
    for k, w in enumerate(waccs):
        put(ws, f"{col(2 + k)}{hr}", w, F_INPUT, PCT)
    for j, cx in enumerate(capexes):
        rr = hr + 1 + j
        put(ws, f"A{rr}", cx, F_INPUT, NUM0)
        for k in range(len(waccs)):
            c = col(2 + k)
            w = f"{c}${hr}"
            pe, po = pvf(w, "PPA_YEARS", "-DEGR"), pvf(w, "PPA_YEARS", "OPEX_ESC")
            sh = f"(TAX_KSA*{annuity(w, 'DEP_YEARS')}/DEP_YEARS)"
            put(ws, f"{c}{rr}", f"=100*($A{rr}*(1-{sh})+(1-TAX_KSA)*OPEX*{po})/((1-TAX_KSA)*E_NAJRAN*{pe})", fmt="0.00")
    bk.name("HEATMAP", f"Sensitivity!$A${hr}:${col(1 + len(waccs))}${hr + len(capexes)}")

    # Bridge -----------------------------------------------------------
    ws = bk.sheet("Bridge", "From IRENA's global average to Najran: Shapley attribution (USD/MWh, real, per kWdc)",
                  "Both ends on IRENA's basis: per kWdc, real terms, no tax, no degradation. Each driver's bar is its average marginal effect over every order of change.",
                  widths=[34, 14, 14, 10, 10, 10, 10, 12, 10, 12, 12, 12, 12])
    header(ws, 4, ["Endpoint input", "A: IRENA global 2025", "B: Najran (implied)"])
    br = {
        "capex": (5, "Capex (USD/kWdc)", "=IRENA_TIC", "=CAPEX/DCAC", NUM0),
        "energy": (6, "Energy (kWh/kWdc-yr)", "=IRENA_CF*8760", "=E_NAJRAN/DCAC", NUM0),
        "opex": (7, "O&M (USD/kWdc-yr)", "=IRENA_OM", "=OPEX/DCAC", NUM1),
        "life": (8, "Life (yrs)", "=IRENA_LIFE", "=PPA_YEARS", NUM0),
    }
    for rr, label, a, b, fmt in br.values():
        put(ws, f"A{rr}", label)
        put(ws, f"B{rr}", a, F_LINK, fmt)
        put(ws, f"C{rr}", b, F_LINK, fmt)
    put(ws, "A9", "Real-equivalent tariff (USD/MWh, no degradation)")
    put(ws, "B9", "=IRENA_LCOE", F_LINK, NUM1)
    put(ws, "C9", f"=T_NAJRAN*10*{annuity('WACC_KSA_AWARD', 'PPA_YEARS')}/{annuity('REAL_KSA', 'PPA_YEARS')}", fmt=NUM1)
    put(ws, "A10", "Implied real return (solves to the tariff)")
    for c in "BC":
        put(ws, f"{c}10", f"=RATE({c}8,{c}9/1000*{c}6-{c}7,-{c}5)", fmt=PCT2, fill=FILL_OUT)
    bk.name("BR_RATE_A", "Bridge!$B$10")
    bk.name("BR_RATE_B", "Bridge!$C$10")

    put(ws, "A12", "Shapley table: 1 = driver at Najran value", bold=True)
    header(ws, 13, ["Mask", "Capex", "Energy", "O&M", "Return+life", "Drivers moved", "Weight",
                    "LCOE USD/MWh", "Capex effect", "Energy effect", "O&M effect", "Return effect"])
    fac = [("capex", 5), ("energy", 6), ("opex", 7)]
    for m in range(16):
        rr = 14 + m
        put(ws, f"A{rr}", m, fmt="0")
        for b in range(4):
            put(ws, f"{col(2 + b)}{rr}", (m >> b) & 1, F_INPUT, "0")
        put(ws, f"F{rr}", f"=SUM(B{rr}:E{rr})", fmt="0")
        put(ws, f"G{rr}", f"=IF(F{rr}<4,FACT(F{rr})*FACT(3-F{rr})/FACT(4),0)", fmt="0.000")
        cap, en, om = (f"IF({col(2 + b)}{rr}=1,$C${row},$B${row})" for b, (_, row) in enumerate(fac))
        rate = f"IF(E{rr}=1,$C$10,$B$10)"
        life = f"IF(E{rr}=1,$C$8,$B$8)"
        put(ws, f"H{rr}", f"=1000*({cap}*{rate}/(1-(1+{rate})^-{life})+{om})/{en}", fmt=NUM1)
        for b in range(4):
            c = col(9 + b)
            flag = col(2 + b)
            put(ws, f"{c}{rr}", f"=IF({flag}{rr}=0,G{rr}*(INDEX($H$14:$H$29,A{rr}+{2 ** b}+1)-H{rr}),0)", fmt=NUM1)
    put(ws, "A31", "Waterfall (USD/MWh)", bold=True)
    header(ws, 32, ["Step", "Value"])
    steps = [("IRENA global average 2025", "=H14"), ("Capex", "=SUM(I14:I29)"), ("Energy yield", "=SUM(J14:J29)"),
             ("O&M", "=SUM(K14:K29)"), ("Return accepted (and life)", "=SUM(L14:L29)"),
             ("Najran, real equivalent", "=H29"), ("Flat nominal vs real basis", "=T_NAJRAN*10-H29"),
             ("Najran awarded tariff", "=T_NAJRAN*10")]
    for i, (label, f) in enumerate(steps):
        put(ws, f"A{33 + i}", label)
        put(ws, f"B{33 + i}", f, fmt=NUM1, fill=FILL_OUT if i in (0, 5, 7) else None)
    bk.name("WATERFALL", "Bridge!$A$33:$B$40")
    rows = []
    for i, (label, _) in enumerate(steps):
        q, total = 33 + i, i in (0, 5, 7)
        rows.append((f"=A{q}", f"=B{q}" if total else f"=P{q - 1}+B{q}", None if total else f"=MIN(P{q - 1},P{q})",
                     f"=B{q}" if total else None, None if total else f"=MAX(-B{q},0)", None if total else f"=MAX(B{q},0)"))
    helper(ws, 15, 32, ["Step", "Level", "Base", "Total", "Lower", "Higher"], rows,
           {1: "0.0", 2: "0.0", 3: "0.0", 4: "-0.0;;", 5: "+0.0;;"})
    add_chart(ws, "D31", "From IRENA's global average to Najran's tariff (USD/MWh)", "$O$33:$O$40",
              [("$Q$32", "$Q$33:$Q$40", None, False), ("$R$32", "$R$33:$R$40", C_GREY, True),
               ("$S$32", "$S$33:$S$40", C_AMBER, True), ("$T$32", "$T$33:$T$40", C_TEAL, True)],
              size=(21, 9), stacked=True, axis_fmt="0", gap=45)

    # Oman -------------------------------------------------------------
    ws = bk.sheet("Oman", "Replicability: could Nama PWP (Oman) reach a Saudi-style tariff?",
                  "Same closed-form engine, at today's rates (December 2026 swap) and base capex. Today's module price and freight come on top, on the Drivers tab. Oman's financing = KSA terms plus the sovereign spread and country risk premium gap (Damodaran, Jan 2026).",
                  widths=[58] + [11] * 16)
    ksa = list(BASE)
    ksa[1] = "=E_NAJRAN"
    omn = ["=OMN_CAPEX", "=E_OMN", "=OMN_OPEX", "=DEGR", "=OPEX_ESC",
           "=KD_OMN", "=KE_OMN", "=GEAR_WACC", "=TAX_OMN", "=OMN_PPA", "=OMN_PPA"]
    markets = scenario_table(ws, 4, [("KSA (Najran site, hurdle returns)", ksa), ("Oman (Ibri site, hurdle returns)", omn)])
    bk.name("OMN_COMMERCIAL", markets["Oman (Ibri site, hurdle returns)"])
    bk.name("KSA_COMMERCIAL", markets["KSA (Najran site, hurdle returns)"])

    groups = {"Resource": [1], "Capex and scale": [0, 2], "Financing and tax": [5, 6, 8],
              "Contract tenor": [9, 10]}
    names = list(groups)
    shap_rows = []
    for m in range(16):
        v = [ksa[k] for k in range(11)]
        for b, g in enumerate(names):
            if (m >> b) & 1:
                for k in groups[g]:
                    v[k] = omn[k]
        shap_rows.append((f"mask {m}", v))
    put(ws, "A9", "Shapley: KSA -> Oman (each row switches the flagged driver groups to Oman)", bold=True)
    shap = scenario_table(ws, 10, shap_rows)
    header(ws, 10, ["Resource", "Capex and scale", "Financing and tax", "Contract tenor", "Moved", "Weight",
                    "Resource effect", "Capex effect", "Financing effect", "Tenor effect"], start=19)
    put(ws, "R10", "Mask", F_HEAD, fill=FILL_HEAD)
    for m in range(16):
        rr = 11 + m
        put(ws, f"R{rr}", m, F_INPUT, "0")
        for b in range(4):
            put(ws, f"{col(19 + b)}{rr}", (m >> b) & 1, F_INPUT, "0")
        put(ws, f"W{rr}", f"=SUM(S{rr}:V{rr})", fmt="0")
        put(ws, f"X{rr}", f"=IF(W{rr}<4,FACT(W{rr})*FACT(3-W{rr})/FACT(4),0)", fmt="0.000")
        for b in range(4):
            put(ws, f"{col(25 + b)}{rr}",
                f"=IF({col(19 + b)}{rr}=0,X{rr}*(INDEX($Q$11:$Q$26,$R{rr}+{2 ** b}+1)-Q{rr}),0)", fmt="0.000")
    put(ws, "A29", "KSA -> Oman bridge (USc/kWh)", bold=True)
    header(ws, 30, ["Step", "Value", "Portable?"])
    obr = [("KSA at hurdle returns", f"={shap['mask 0']}", ""),
           ("Resource", "=SUM(Y11:Y26)", "Inherited"),
           ("Capex and scale", "=SUM(Z11:Z26)", "Designable: tender size and site preparation, in both capex and O&M"),
           ("Financing and tax", "=SUM(AA11:AA26)", "Partly designable: offtaker credit support"),
           ("Contract tenor", "=SUM(AB11:AB26)", "Designable: PPA length"),
           ("Oman at hurdle returns", f"={shap['mask 15']}", "")]
    for i, (label, f, note) in enumerate(obr):
        put(ws, f"A{31 + i}", label)
        put(ws, f"B{31 + i}", f, fmt=CENTS, fill=FILL_OUT if i in (0, 5) else None)
        put(ws, f"C{31 + i}", note, F_NOTE)
    bk.name("OMN_BRIDGE", "Oman!$A$31:$C$36")

    # Cases run in the order Nama PWP controls them: lot size, contract length, then credit, which a third party must sell it.
    put(ws, "A39", "Oman tariff cases (USc/kWh), cumulative, in the order Nama PWP controls them", bold=True)
    big = list(omn)
    big[0], big[2] = "=CAPEX", "=OPEX"
    scaled = list(big)
    scaled[9], scaled[10] = "=PPA_YEARS", "=PPA_YEARS"
    credit = list(scaled)
    credit[5], credit[6] = "=KD_KSA+GUAR_FEE", "=EQ_HURDLE+GUAR_FEE"
    record = list(scaled)
    record[6], record[7] = "=IRR_NAJRAN", "=0"
    cases = scenario_table(ws, 40, [
        ("1. As today: 500 MW, 20-yr PPA, Oman risk", omn),
        ("2. Plus GW-scale tenders", big),
        ("3. Plus 25-yr PPAs", scaled),
        ("4. Plus multilateral credit cover, net of its fee", credit),
        ("5. Plus a Najran-style sponsor return", record),
    ])
    for i, k in enumerate(cases):
        bk.name(f"OMN_CASE{i + 1}", cases[k])
    bk.name("OMN_CASES", "Oman!$A$41:$Q$45")
    bk.name("OMN_WACC", "Oman!$M$41:$M$45")
    bk.name("OMN_MARKETS", "Oman!$A$5:$Q$6")
    free, capex_only, no_om, low_om = list(credit), list(big), list(scaled), list(omn)
    free[5], free[6], capex_only[2] = "=KD_KSA", "=EQ_HURDLE", "=OMN_OPEX"
    no_om[2], low_om[2] = "=OMN_OPEX", "=OPEX"
    memo = scenario_table(ws, 47, [
        ("Memo: case 4 if the cover cost nothing", free),
        ("Memo: case 2 if O&M stays at the 500 MW level", capex_only),
        ("Test: case 3 if O&M stays at the 500 MW level", no_om),
        ("Test: case 1 if O&M were already at the GW level", low_om),
    ])
    bk.name("OMN_CASE4_FREE", memo["Memo: case 4 if the cover cost nothing"])
    bk.name("OMN_CASE2_CAPEX", memo["Memo: case 2 if O&M stays at the 500 MW level"])
    bk.name("OMN_CASE3_OM", memo["Test: case 3 if O&M stays at the 500 MW level"])
    bk.name("OMN_CASE1_OM", memo["Test: case 1 if O&M were already at the GW level"])

    put(ws, "A52", "Moves (each is the step between two cases, so they add up)", bold=True)
    header(ws, 53, ["Move", "USc/kWh saved", "USD m a year on uncontracted 2031 solar", "Who decides"])
    moves = [("GW-scale tenders", 1, "Nama PWP. Issue 20 already plans ten 1 GW lots, so this is under way"),
             ("25-yr PPAs", 2, "Nama PWP"),
             ("Multilateral credit cover, net of its fee", 3, ("A multilateral such as MIGA, at its price. Nama PWP is rated level "
              "with Oman, so a state guarantee adds nothing")),
             ("Najran-style sponsor return", 4, "The bidders")]
    for i, (label, k, who_) in enumerate(moves):
        put(ws, f"A{54 + i}", label)
        put(ws, f"B{54 + i}", f"=OMN_CASE{k}-OMN_CASE{k + 1}", fmt=CENTS)
        put(ws, f"C{54 + i}", f"=B{54 + i}*OMN_OPEN_TWH_2031*10", fmt=NUM0)
        put(ws, f"D{54 + i}", who_, F_NOTE)
    put(ws, "A58", "First three moves", bold=True)
    put(ws, "B58", "=SUM(B54:B56)", fmt=CENTS, fill=FILL_OUT)
    put(ws, "C58", "=SUM(C54:C56)", fmt=NUM0, fill=FILL_OUT)
    bk.name("OMN_MOVES", "Oman!$A$54:$D$57")
    bk.name("OMN_MOVES_SUM", "Oman!$B$58")
    bk.name("OMN_MOVES_USDM", "Oman!$C$58")

    put(ws, "A61", "Avoided cost of gas-fired power in Oman (USc/kWh)", bold=True)
    put(ws, "A62", "Fuel at the regulated power-sector gas price")
    put(ws, "B62", "=OMN_GAS*OMN_HR/10", fmt=CENTS, fill=FILL_OUT)
    put(ws, "A63", "Fuel at LNG export netback (opportunity cost)")
    put(ws, "B63", "=(BRENT*LNG_SLOPE-LNG_NETBACK_COST)*OMN_HR_HHV/10", fmt=CENTS, fill=FILL_OUT)
    put(ws, "A64", "Fuel at the price Omani industry pays for the same gas")
    put(ws, "B64", "=OMN_GAS_IND*OMN_HR_HHV/10", fmt=CENTS, fill=FILL_OUT)
    put(ws, "A65", "Spot price of power, 2025 average (all hours, not midday)")
    put(ws, "B65", "=OMN_SMP_2025/FX_OMR/10", fmt=CENTS, fill=FILL_OUT)
    put(ws, "C62", "Price and heat rate both on the accounts' basis (lower heating value), so the product is the fuel cost paid", F_NOTE)
    put(ws, "C63", "Heat rate converted to the higher heating value, the basis LNG is sold on", F_NOTE)
    bk.name("OMN_AVOIDED_IND", "Oman!$B$64")
    bk.name("OMN_SPOT", "Oman!$B$65")
    bk.name("OMN_AVOIDED_GAS", "Oman!$B$62")
    bk.name("OMN_AVOIDED_LNG", "Oman!$B$63")
    put(ws, "A67", "Gas price at which solar matches the fuel cost of gas power (USD/MMBtu)", bold=True)
    for i, (k, label) in enumerate(((1, "Case 1: Oman as today"), (3, "Case 3: GW-scale tenders and 25-yr PPAs"),
                                    (4, "Case 4: with credit cover as well"))):
        put(ws, f"A{68 + i}", label)
        put(ws, f"B{68 + i}", f"=OMN_CASE{k}*10/OMN_HR", fmt="0.00", fill=FILL_OUT)
        bk.name(f"OMN_BE_GAS{k}", f"Oman!$B${68 + i}")

    helper(ws, 19, 30, ["Case or benchmark", "Solar", "What it is compared with"],
           [(t, f"=OMN_CASE{i}", None) for i, t in enumerate(("1. As today", "2. Plus GW-scale tenders", "3. Plus 25-year PPAs",
                                                              "4. Plus credit cover, net", "5. Plus a Najran-style return"), 1)]
           + [("Gas fuel, regulated price", None, "=OMN_AVOIDED_GAS"), ("Spot price 2025", None, "=OMN_SPOT")], {})
    add_chart(ws, "D66", "Oman's solar tariff by case, beside gas fuel and the spot price (USc/kWh)", "$S$31:$S$37",
              [("$T$30", "$T$31:$T$37", C_TEAL, True), ("$U$30", "$U$31:$U$37", C_GREY, True)],
              size=(21, 9), kind="bar", stacked=True, gap=40)

    # Impact -----------------------------------------------------------
    ws = bk.sheet("Impact", "Economic impact: what solar is worth to Saudi Arabia, and to Oman",
                  "Solar output at a full-year rate x heat rate / energy per barrel, times a liquids share that falls as solar uses up the oil burned in daylight. A saving against what would have burned, not a fall in recorded burn.",
                  widths=[74, 18, 18, 60])
    header(ws, 4, ["Saudi Arabia", "Installed solar (KAPSARC, Aug 2026)", "Contracted utility PV", "Logic"])
    imp = [
        ("Capacity (GW)", "=KSA_SOLAR_INSTALLED", "=KSA_PV_AWARDED_GW", "0.0", "KAPSARC; tracker total. Its count equals the official end-2025 solar fleet plus all 5.9 GW due in 2026, so part of it may not be running yet"),
        ("Output (TWh/yr)", "={c}5*E_REF/1000", "={c}5*E_REF/1000", "0.0", "GW x average Saudi energy per kWac"),
        ("Oil displaced (million bbl/yr)", "={c}8*365/1000", None, "0.0", "Crude and fuel oil"),
        ("Oil displaced (kb/d)", "=IMP_POOL*(1-EXP(-LIQ_SHARE*{c}6*HR_OIL/BBL_MMBTU*1000/365/IMP_POOL))", None, NUM0,
         "Each extra MWh meets less oil: the share is 80% x (1 - displaced / oil burned in daylight)"),
        ("Share of 2025 oil burn", "={c}8/KSA_OIL_BURN_2025", None, PCT, "MEES: 991 kb/d of crude and fuel oil in 2025"),
        ("Value of that oil at Brent less discount (USD bn/yr)", "={c}7*(BRENT-OIL_DISC)/1000", None, "0.0", "EIA forecast for 2027"),
        ("Value at the severe Hormuz Brent (USD bn/yr)", "={c}7*(BRENT_HI-OIL_DISC)/1000", None, "0.0", "World Bank severe case"),
        ("Tariff payments (USD bn/yr)", "={c}6*AVG_TARIFF_KSA/100", None, "0.00", "TWh x MW-weighted Saudi tariff"),
        ("Oil value per dollar of tariff (x)", "={c}10/{c}12", None, "0.0x", ""),
        ("CO2 avoided (Mt/yr)", "={c}7*CO2_BBL", None, "0.0", "0.43 tCO2 per barrel; oil only, gas saved is extra"),
        ("Average share of output that displaces oil", "={c}8/({c}6*HR_OIL/BBL_MMBTU*1000/365)", None, PCT, "Falls from 80% as the fleet grows"),
        ("Share for the next plant", "=LIQ_SHARE*(1-{c}8/IMP_POOL)", None, PCT, ""),
    ]
    for i, (label, f, f2, fmt, note) in enumerate(imp):
        rr = 5 + i
        put(ws, f"A{rr}", label)
        for c in "BC":
            fx = (f2 if f2 and c == "C" else f).format(c=c)
            put(ws, f"{c}{rr}", fx, fmt=fmt, fill=FILL_OUT if rr in (8, 10, 13) else None)
        put(ws, f"D{rr}", note, F_NOTE)
    names = ["GW", "TWH", "MBBL", "KBD", "SHARE", "VALUE", "VALUE_HI", "COST", "RATIO", "CO2", "AVG_SHARE", "NEXT_SHARE"]
    for i, n in enumerate(names):
        bk.name(f"IMP_OP_{n}", f"Impact!$B${5 + i}")
        bk.name(f"IMP_CT_{n}", f"Impact!$C${5 + i}")
    put(ws, "A30", "How much oil solar can reach, and two outside checks", bold=True)
    pool = [("Crude and fuel oil burned in 2025 (kb/d)", "=KSA_OIL_BURN_2025", NUM0, None, "Already lowered by the renewables then running"),
            ("Plus oil displaced by 2025's renewables (kb/d)", "=KSA_RE_TWH_2025*HR_OIL/BBL_MMBTU*1000/365*LIQ_SHARE", NUM0, None, ""),
            ("Burned while the sun is up: the ceiling (kb/d)", "=(B31+B32)*DAY_SHARE", NUM0, "IMP_POOL", "Without batteries, solar cannot free more than this"),
            ("Upper bound: contracted fleet on SaudiEnergy's arithmetic (kb/d)", "=C6*SE_KBD_2030/SE_TWH_2030", NUM0, "IMP_CT_KBD_SE",
             "Counts every MWh as oil, with conversions and batteries in place"),
            ("After gas conversions finish: gas saved by the contracted fleet (million MMBtu/yr)", "=C6*HR_GAS", NUM0, "IMP_CT_GAS",
             "SaudiEnergy plans zero oil burn by 2030. From then solar frees gas, not oil, and the oil value above ends")]
    for i, (label, f, fmt, name, note) in enumerate(pool):
        put(ws, f"A{31 + i}", label)
        put(ws, f"B{31 + i}", f, fmt=fmt, fill=FILL_OUT if name else None)
        put(ws, f"D{31 + i}", note, F_NOTE)
        if name:
            bk.name(name, f"Impact!$B${31 + i}")
    header(ws, 17, ["Oman (Nama PWP plan)", "2030", "2031", "Logic"])
    omn_imp = [
        ("Solar output (TWh/yr)", "=OMN_SOLAR_TWH_2030", "=OMN_SOLAR_TWH_2031", "0.0", "PWP 7-Year Statement 2026-2032, whole country"),
        ("of which already under PPA", "=OMN_CONTRACTED_GW*E_OMN/1000", None, "0.0",
         "Five 500 MW plants at the Omani yield; their terms cannot change"),
        ("of which not yet contracted", "={c}18-{c}19", None, "0.0", "The only output the moves can touch"),
        ("Gas saved (million MMBtu/yr, higher heating value)", "={c}18*OMN_HR_HHV", None, NUM0, "TWh x CCGT heat rate x 1.114"),
        ("Value at the regulated gas price (USD m/yr)", "={c}21*OMN_GAS/GAS_HHV", None, NUM0, "Price converted to the same basis"),
        ("Value at the LNG export netback (USD m/yr)", "={c}21*(BRENT*LNG_SLOPE-LNG_NETBACK_COST)", None, NUM0, ""),
        ("Saving from moves 1-3 on uncontracted solar (USD m/yr)", "={c}20*(OMN_CASE1-OMN_CASE4)*10", None, NUM0,
         "TWh x USc/kWh saved x 10 = USD m"),
        ("Saving per 0.1 USc/kWh on uncontracted solar (USD m/yr)", "={c}20", None, NUM0, "0.1 USc on 1 TWh = USD 1m"),
        ("Moves 1-3 if tenders already out keep their terms (USD m/yr)",
         "=({c}20-OMN_TENDERED_GW*E_OMN/1000)*(OMN_CASE1-OMN_CASE4)*10", None, NUM0, "Sinaw and Al Kamil II, bids due by February 2027"),
    ]
    for i, (label, f, f2, fmt, note) in enumerate(omn_imp):
        rr = 18 + i
        put(ws, f"A{rr}", label)
        for c in "BC":
            fx = (f2 if f2 and c == "C" else f).format(c=c)
            put(ws, f"{c}{rr}", fx, fmt=fmt, fill=FILL_OUT if rr in (20, 22, 23, 24) else None)
        put(ws, f"D{rr}", note, F_NOTE)
    bk.name("OMN_OPEN_TWH_2031", "Impact!$C$20")
    for i, n in enumerate(["TWH", "CONTRACTED", "OPEN", "MMBTU", "GAS", "LNG", "MOVES", "PER01", "MOVES_LATE"]):
        bk.name(f"OMN_IMP_{n}_2031", f"Impact!$C${18 + i}")
        bk.name(f"OMN_IMP_{n}_2030", f"Impact!$B${18 + i}")

    # Value_chain ------------------------------------------------------
    ws = bk.sheet("Value_chain", "Value chain: where Najran's tariff goes, what has to be true, and how long it takes",
                  "Cost stack for Najran at base capex. Cost before financing = lifetime capex and O&M over lifetime energy, "
                  "with no return and no tax; financing and tax are what the hurdle WACC adds.",
                  widths=[40, 14, 14, 14, 14, 14, 14, 50])
    put(ws, "A4", "Lifetime energy (kWh/kWac)")
    put(ws, "B4", "=E_NAJRAN*(1-(1-DEGR)^PPA_YEARS)/DEGR", fmt=NUM0)
    put(ws, "A5", "Lifetime O&M (USD/kWac)")
    put(ws, "B5", "=OPEX*((1+OPEX_ESC)^PPA_YEARS-1)/OPEX_ESC", fmt=NUM0)
    put(ws, "A6", "Required tariff at the hurdle WACC, before tax (USc)")
    pe, po = pvf("WACC_KSA_AWARD", "PPA_YEARS", "-DEGR"), pvf("WACC_KSA_AWARD", "PPA_YEARS", "OPEX_ESC")
    put(ws, "B6", f"=100*(CAPEX+OPEX*{po})/(E_NAJRAN*{pe})", fmt=CENTS)
    header(ws, 8, ["Najran cost stack", "USc/kWh", "Share", "", "", "", "", "Who captures it"])
    who = {r["segment"]: f'{r["who"]}: {r["example"]} ({r["source_id"]})' for r in load("value_chain.csv")}
    stack = [(label, f"=100*Capex!E{cb_top + i}*CAPEX/Capex!E{cb_tot}/$B$4",
              who["Modules"] if i == 0 else (who["EPC"] if i == 5 else "Equipment and service suppliers"))
             for i, (label, _) in enumerate(items)]
    stack += [("O&M (25 years)", "=100*$B$5/$B$4", "Plant operator, often a sponsor affiliate"),
              ("Return on capital at the hurdle WACC", "=$B$6-100*(CAPEX+$B$5)/$B$4", who["Debt"] + " | " + who["Equity"]),
              ("Tax and Zakat", f"={sens['Base']}-$B$6", "The state (ZATCA)")]
    vc_top = 9
    for i, (label, f, w) in enumerate(stack):
        rr = vc_top + i
        put(ws, f"A{rr}", label)
        put(ws, f"B{rr}", f, fmt="0.000", fill=FILL_OUT if i >= len(items) else None)
        put(ws, f"C{rr}", f"=B{rr}/$B${vc_top + len(stack)}", fmt=PCT)
        put(ws, f"H{rr}", w, F_NOTE)
    vc_tot = vc_top + len(stack)
    put(ws, f"A{vc_tot}", "Required tariff at the hurdle (sum)", bold=True)
    put(ws, f"B{vc_tot}", f"=SUM(B{vc_top}:B{vc_tot - 1})", fmt=CENTS, fill=FILL_OUT, bold=True)
    put(ws, f"A{vc_tot + 1}", "Cost before financing and tax (capex + O&M)")
    put(ws, f"B{vc_tot + 1}", f"=SUM(B{vc_top}:B{vc_top + len(items)})", fmt=CENTS, fill=FILL_OUT)
    put(ws, f"A{vc_tot + 2}", "Najran awarded tariff")
    put(ws, f"B{vc_tot + 2}", "=T_NAJRAN", F_LINK, CENTS)
    put(ws, f"A{vc_tot + 3}", "Left for financing and tax at the bid")
    put(ws, f"B{vc_tot + 3}", f"=B{vc_tot + 2}-B{vc_tot + 1}", fmt=CENTS, fill=FILL_OUT)
    bk.name("VC_STACK", f"Value_chain!$A${vc_top}:$C${vc_tot - 1}")
    bk.name("VC_TOTAL", f"Value_chain!$B${vc_tot}")
    bk.name("VC_PRE_FIN", f"Value_chain!$B${vc_tot + 1}")
    bk.name("VC_LEFT", f"Value_chain!$B${vc_tot + 3}")

    r = vc_tot + 6
    put(ws, f"A{r}", "What has to be true: capex Najran's tariff supports (USD/kWac), by plant life (rows) and WACC (columns)",
        bold=True)
    wh = r + 1
    put(ws, f"A{wh}", "Life (yrs) \\ WACC")
    for k, w in enumerate(["0.03", "0.04", "0.05", "=WACC_KSA_AWARD", "0.07"]):
        put(ws, f"{col(2 + k)}{wh}", float(w) if w[0] != "=" else w, F_INPUT if w[0] != "=" else F_LINK, PCT)
    for j, life in enumerate([25, 30, 35]):
        rr = wh + 1 + j
        put(ws, f"A{rr}", life, F_INPUT, "0")
        for k in range(5):
            c = col(2 + k)
            w = f"{c}${wh}"
            pe_, po_ = pvf(w, f"$A{rr}", "-DEGR"), pvf(w, f"$A{rr}", "OPEX_ESC")
            sh = f"(TAX_KSA*{annuity(w, 'DEP_YEARS')}/DEP_YEARS)"
            put(ws, f"{c}{rr}", f"=(1-TAX_KSA)*(T_NAJRAN/100*E_NAJRAN*{pe_}-OPEX*{po_})/(1-{sh})", fmt=NUM0)
    bk.name("WHTBT", f"Value_chain!$A${wh}:$F${wh + 3}")
    from openpyxl.formatting.rule import CellIsRule
    ws.conditional_formatting.add(f"B{wh + 1}:F{wh + 3}",
                                  CellIsRule(operator="greaterThanOrEqual", formula=["CX_DISCLOSED_2025"], fill=FILL_OUT))
    put(ws, f"A{wh + 4}", "Green = supports the 2025 disclosed cost. Plant life beyond 25 years assumes the PPA is extended at the same tariff.",
        F_NOTE)

    r = wh + 7
    put(ws, f"A{r}", "Timeline: from tender to first power", bold=True)
    header(ws, r + 1, ["Project", "Track", "Milestone", "Date", "Month index", "Months from first step", "Source"])
    ms = load("milestones.csv")
    ms_top = r + 2
    ms_bot = ms_top + len(ms) - 1
    for i, mrow in enumerate(ms):
        rr = ms_top + i
        put(ws, f"A{rr}", mrow["project"])
        put(ws, f"B{rr}", mrow["track"])
        put(ws, f"C{rr}", mrow["milestone"])
        put(ws, f"D{rr}", mrow["date"], F_INPUT)
        put(ws, f"E{rr}", f"=VALUE(LEFT(D{rr},4))*12+VALUE(MID(D{rr},6,2))", fmt="0")
        put(ws, f"F{rr}", f"=E{rr}-_xlfn.MINIFS($E${ms_top}:$E${ms_bot},$A${ms_top}:$A${ms_bot},A{rr})", fmt="0")
        put(ws, f"G{rr}", mrow["source_id"])
    bk.name("TIMELINE", f"Value_chain!$A${ms_top}:$G${ms_bot}")
    r = ms_bot + 3
    put(ws, f"A{r}", "Who captures each part (text for the case page)", bold=True)
    header(ws, r + 1, ["Part", "Who", "", "", "", "", "", "Sources"])
    who_rows = [v for v in load("value_chain.csv") if v["part"]]
    for i, v in enumerate(who_rows):
        put(ws, f"A{r + 2 + i}", v["part"])
        put(ws, f"B{r + 2 + i}", v["page"])
        put(ws, f"H{r + 2 + i}", v["source_id"], F_NOTE)
    bk.name("VC_WHO", f"Value_chain!$A${r + 2}:$B${r + 1 + len(who_rows)}")

    # Changes ----------------------------------------------------------
    ws = bk.sheet("Changes", "What changed 2018-2026: rates, costs, delivery and storage",
                  "Yearly view of what moved Saudi tariffs, then where the programme stands now.",
                  widths=[34, 14, 16, 16, 12, 50])
    header(ws, 4, ["Year", "US 10-yr Treasury (avg)", "Avg Saudi PV tariff awarded (USc)", "Disclosed Saudi capex (USD/kWac)",
                   "Saudi awards"])
    eng_rng = lambda c: f"Engine!${c}${e_top}:${c}${e_bot}"
    rates = {int(x["year"]): float(x["ust10_pct"]) for x in load("rates.csv")}
    for i, yr in enumerate(range(2018, 2027)):
        rr = 5 + i
        put(ws, f"A{rr}", yr, F_INPUT, "0")
        put(ws, f"B{rr}", rates[yr] / 100, F_INPUT, PCT2)
        put(ws, f"C{rr}", f'=IFERROR(AVERAGEIFS({eng_rng("J")},{eng_rng("G")},A{rr},{eng_rng("C")},"KSA"),"")', fmt=CENTS)
        put(ws, f"D{rr}", f'=IFERROR(INDEX(CX_AVG,MATCH(A{rr},CX_VIN,0)),"")', F_LINK, NUM0)
        put(ws, f"E{rr}", f'=COUNTIFS({eng_rng("G")},A{rr},{eng_rng("C")},"KSA")', fmt="0")
        if yr in (2019, 2025, 2026):
            bk.name(f"UST10_{yr}", f"Changes!$B${rr}")
    bk.name("CHANGES_TABLE", "Changes!$A$5:$E$13")
    put(ws, "A16", "Delivery: contracted is not connected (Aug 2026, GW)", bold=True)
    deliv = [("Installed (solar and wind)", "=KSA_RE_INSTALLED"), ("Under development", "=KSA_RE_DEV"),
             ("Tendered", "=KSA_RE_TENDERED"), ("Scheduled to commission in 2026", "=KSA_COMMISSION_2026"),
             ("2030 target (upper end)", "=KSA_TARGET_2030"), ("GlobalData 2030 forecast", "=KSA_FORECAST_2030"),
             ("Gap to target if the forecast holds", "=B21-B22")]
    for i, (label, f) in enumerate(deliv):
        put(ws, f"A{17 + i}", label)
        put(ws, f"B{17 + i}", f, F_LINK if i < 6 else F_BASE, "0.0", FILL_OUT if i == 6 else None)
    bk.name("DELIVERY_GAP", "Changes!$B$23")
    put(ws, "A26", "Storage: the next price signal", bold=True)
    store = [("First SPPC battery round (GWh)", "=BESS_R1_GWH"), ("Second round at qualification (GWh)", "=BESS_R2_GWH"),
             ("2030 battery target (GWh)", "=BESS_TARGET_GWH"),
             ("Firm solar-plus-storage cost 2025, low (USD/MWh)", "=FIRM_LO"),
             ("Firm solar-plus-storage cost 2025, high (USD/MWh)", "=FIRM_HI"),
             ("Najran PV-only tariff (USD/MWh)", "=T_NAJRAN*10")]
    for i, (label, f) in enumerate(store):
        put(ws, f"A{27 + i}", label)
        put(ws, f"B{27 + i}", f, F_LINK, NUM1)

    # Forecast ---------------------------------------------------------
    ws = bk.sheet("Forecast", "Forecasts: Round 7 frozen on 19 November 2026, and new dated rows for Round 8 and Oman before bids close",
                  "Same closed form as Engine column U, at the 2025 disclosed cost and each site's yield. Returns are the "
                  "project IRRs Round 6 winners accepted (Engine column X). The scorecard at the foot holds the dated forecasts; the block above it "
                  "reruns the same method on today's inputs and is not the forecast.",
                  widths=[34, 18, 8, 10, 8, 9, 9, 11, 9, 9, 14, 13, 10, 10, 10, 10, 10, 10, 60, 60])
    put(ws, "A4", "Return accepted in Round 6 (project IRR at the 2025 disclosed cost)", bold=True)
    rates_r7 = [("Low: Najran, the most aggressive Round 6 bid", "=IRR_NAJRAN"),
                ("Mid: Round 6 average, weighted by MW",
                 f'=SUMPRODUCT(--({eng_rng("E")}="R6"),{eng_rng("H")},{eng_rng("X")})/SUMIFS({eng_rng("H")},{eng_rng("E")},"R6")'),
                ("High: the highest Round 6 return", f'=_xlfn.MAXIFS({eng_rng("X")},{eng_rng("E")},"R6")')]
    for i, (label, f) in enumerate(rates_r7):
        put(ws, f"A{5 + i}", label)
        put(ws, f"B{5 + i}", f, fmt=PCT2, fill=FILL_OUT)
    for i, k in enumerate(("RND7_LIVE_RATE_LO", "RND7_LIVE_RATE_MID", "RND7_LIVE_RATE_HI")):
        bk.name(k, f"Forecast!$B${5 + i}")
    header(ws, 9, ["ID", "Project", "MWac", "Energy kWh/kWac", "Case", "Return", "q energy", "PV factor energy", "q O&M",
                   "PV factor O&M", "Dep. annuity", "Tax shield", "Capex USD/kWac", "Tariff (USc)"])
    sites = [t for t in tracker if t["round"] == "R7" and t["id"] in yields]
    calc = [(t, case, f"=$B${5 + j}") for t in sites for j, case in enumerate(("Low", "Mid", "High"))]
    calc.append(({"id": "NAJRAN", "project": "Najran (parity)"}, "Najran", "=IRR_NAJRAN"))
    f_top = 10
    for i, (t, case, rate) in enumerate(calc):
        r = f_top + i
        put(ws, f"A{r}", t["id"])
        put(ws, f"B{r}", t["project"])
        put(ws, f"C{r}", f"=INDEX({tr('H')},MATCH($A{r},{tr('A')},0))", F_LINK, NUM0)
        put(ws, f"D{r}", f"=INDEX(Yield!$H:$H,MATCH($A{r},Yield!$A:$A,0))", F_LINK, NUM0)
        put(ws, f"E{r}", case)
        put(ws, f"F{r}", rate, F_LINK, PCT2)
        put(ws, f"G{r}", f"=(1-DEGR)/(1+F{r})", fmt="0.0000")
        put(ws, f"H{r}", f"=G{r}*(1-G{r}^PPA_YEARS)/((1-G{r})*(1-DEGR))", fmt=NUM3)
        put(ws, f"I{r}", f"=(1+OPEX_ESC)/(1+F{r})", fmt="0.0000")
        put(ws, f"J{r}", f"=I{r}*(1-I{r}^PPA_YEARS)/((1-I{r})*(1+OPEX_ESC))", fmt=NUM3)
        put(ws, f"K{r}", f"=(1-(1+F{r})^-DEP_YEARS)/F{r}", fmt=NUM3)
        put(ws, f"L{r}", f"=TAX_KSA*K{r}/DEP_YEARS", fmt="0.0000")
        put(ws, f"M{r}", "=CX_DISCLOSED_2025", F_LINK, NUM0)
        put(ws, f"N{r}", f"=100*(M{r}*(1-L{r})+(1-TAX_KSA)*OPEX*J{r})/((1-TAX_KSA)*D{r}*H{r})", fmt=CENTS, fill=FILL_OUT)
    parity = f_top + len(calc) - 1
    bk.name("RND7_PARITY", f"Forecast!$N${parity}")
    s_top = parity + 3
    put(ws, f"A{s_top - 1}", "The same method on today's inputs, by site (USc/kWh)", bold=True)
    header(ws, s_top, ["ID", "Project", "MWac", "Energy kWh/kWac", "Low", "Mid", "High"])
    for i, t in enumerate(sites):
        r, src = s_top + 1 + i, f_top + 3 * i
        put(ws, f"A{r}", t["id"])
        put(ws, f"B{r}", t["project"])
        put(ws, f"C{r}", f"=C{src}", fmt=NUM0)
        put(ws, f"D{r}", f"=D{src}", fmt=NUM0)
        for j, c in enumerate("EFG"):
            put(ws, f"{c}{r}", f"=N{src + j}", fmt=CENTS, fill=FILL_OUT)
    s_bot = s_top + len(sites)
    bk.name("RND7_LIVE", f"Forecast!$A${s_top + 1}:$G${s_bot}")
    put(ws, f"A{s_bot + 1}", "Round 7, weighted by MW")
    for c in "EFG":
        put(ws, f"{c}{s_bot + 1}", f"=SUMPRODUCT($C${s_top + 1}:$C${s_bot},{c}{s_top + 1}:{c}{s_bot})/SUM($C${s_top + 1}:$C${s_bot})",
            fmt=CENTS, fill=FILL_OUT)
    bk.name("RND7_LIVE_MID", f"Forecast!$F${s_bot + 1}")

    k2 = "AL_KAMIL1"  # Al Kamil II sits beside Al Kamil I
    put(ws, f"A{s_bot + 4}", "Al Kamil II (1 GW, Oman): the working behind its dated row", bold=True)
    life = lambda ret: ["=CAPEX", f"=INDEX(Yield!$H:$H,MATCH(\"{k2}\",Yield!$A:$A,0))", "=OPEX", "=DEGR", "=OPEX_ESC", "=KD_OMN", ret, "=0",
                        "=TAX_OMN", "=IBRI2_LIFE", "=IBRI2_LIFE"]
    hurdle = [*life("=KE_OMN")[:7], "=GEAR_WACC", "=TAX_OMN", "=OMN_PPA", "=OMN_PPA"]
    ak = scenario_table(ws, s_bot + 5, [("Low: Ibri II's 30-year return", life("=BT_IRR_LIFE")),
                                        ("Mid: plus the rise in the US 10-year since 2019", life("=BT_IRR_LIFE+UST10_DEC26-UST10_2019")),
                                        ("High: commercial returns, 20-year contract", hurdle)])
    for k, c_ in zip(("AK2_LO", "AK2_MID", "AK2_HI"), ak.values()):
        bk.name(k, c_)

    fc = load("forecasts.csv")
    f0 = s_bot + 12
    put(ws, f"A{f0 - 1}", "Scorecard: dated forecasts, frozen once made (USc/kWh)", bold=True)
    header(ws, f0, ["ID", "Project", "MWac", "Energy kWh/kWac", "Low", "Mid", "High", "Made", "Round", "Actual", "Winner", "Status",
                    "Actual over mid", "Inside range", "Capex USD/kWac", "Return: low", "Return: mid", "Return: high", "Basis",
                    "What scores it if no tariff is published"])
    for i, x in enumerate(fc):
        r = f0 + 1 + i
        for c, k, fmt in (("A", "site", None), ("B", "project", None), ("C", "mw_ac", NUM0), ("D", "energy", NUM0), ("E", "low", CENTS),
                          ("F", "mid", CENTS), ("G", "high", CENTS), ("H", "made", None), ("I", "round", None), ("J", "actual", CENTS),
                          ("K", "winner", None), ("L", "status", None), ("O", "capex", NUM0), ("P", "ret_low", PCT2), ("Q", "ret_mid", PCT2),
                          ("R", "ret_high", PCT2), ("S", "basis", None), ("T", "score_if_unpublished", None)):
            put(ws, f"{c}{r}", num(x[k]) if fmt else x[k], F_NOTE if c in "ST" else F_INPUT if fmt or c == "H" else F_BASE, fmt)
        put(ws, f"M{r}", f'=IF(J{r}="","",J{r}/F{r}-1)', fmt=PCT)
        put(ws, f"N{r}", f'=IF(J{r}="","",AND(J{r}>=E{r},J{r}<=G{r}))')
    bk.name("SCORECARD", f"Forecast!$A${f0 + 1}:$T${f0 + len(fc)}")
    f1, f2 = f0 + 1, f0 + sum(x["round"] == "R7" for x in fc)
    bk.name("RND7_TABLE", f"Forecast!$A${f1}:$G${f2}")
    for k, c in zip(("RND7_RATE_LO", "RND7_RATE_MID", "RND7_RATE_HI", "RND7_CAPEX"), "PQRO"):
        bk.name(k, f"Forecast!${c}${f1}")
    r = f0 + len(fc) + 2
    for i, (name, label, f) in enumerate([
            ("RND7_MID_AVG", "Round 7 as frozen, weighted by MW", f"=SUMPRODUCT(C{f1}:C{f2},F{f1}:F{f2})/SUM(C{f1}:C{f2})"),
            ("RND7_LO_MIN", "Lowest site forecast", f"=MIN(E{f1}:E{f2})"), ("RND7_HI_MAX", "Highest site forecast", f"=MAX(G{f1}:G{f2})")]):
        put(ws, f"A{r + i}", label)
        put(ws, f"F{r + i}", f, fmt=CENTS, fill=FILL_OUT)
        bk.name(name, f"Forecast!$F${r + i}")
    put(ws, f"A{r + 3}", "How far off this method was last time: Round 6 from Round 5 returns, average site error")
    put(ws, f"F{r + 3}", "=BT_R6_MAE", F_LINK, PCT)
    fc_bot = r + 3

    extents = {"Forecast": f"A4:T{fc_bot}"}  # tab -> used range, for the error check

    # Credit -----------------------------------------------------------
    ws = bk.sheet("Credit", "Credit: closing the rating gap would save Oman less than plant scale does, and a cover fee would take more than half of it",
                  "Who carries each risk under a Gulf solar PPA, the ratings behind the buyer, and Oman case 3 (GW-scale, 25-yr PPA) re-priced "
                  "at every notch from Saudi Arabia's Aa3 to one notch below Oman.",
                  widths=[16, 10, 10, 10, 10, 11, 10, 10, 10, 11, 10, 10, 10, 10, 10, 10, 11, 10])
    put(ws, "A4", "Who carries each risk (Carries = bears the loss; Shares = takes part of it)", bold=True)
    header(ws, 5, ["Risk", "Market", "Buyer", "Sponsor", "Lender", "Government", "Mechanism", "", "", "", "", "",
                   "Sources", "Carriers"])
    risks = load("risks.csv")
    rk_top, rk_bot = 6, 5 + len(risks)
    for i, k in enumerate(risks):
        rr = rk_top + i
        for c, key in zip("ABCDEFGM", ("risk", "market", "buyer", "sponsor", "lender", "government", "mechanism", "source_ids")):
            put(ws, f"{c}{rr}", k[key], F_NOTE if c == "M" else F_BASE)
        put(ws, f"N{rr}", f'=COUNTIF(C{rr}:F{rr},"Carries")', fmt="0")
    bk.name("RISK_MATRIX", f"Credit!$A${rk_top}:$G${rk_bot}")
    r = rk_bot + 2
    put(ws, f"A{r}", "Ratings behind each market's buyer", bold=True)
    header(ws, r + 1, ["Entity", "Role", "Agency", "Rating", "Outlook", "Date", "Sources"])
    ratings = load("ratings.csv")
    for i, k in enumerate(ratings):
        for c, key in zip("ABCDEFG", ("entity", "role", "agency", "rating", "outlook", "date", "source_ids")):
            put(ws, f"{c}{r + 2 + i}", k[key])
    bk.name("CR_RATINGS", f"Credit!$A${r + 2}:$G${r + 1 + len(ratings)}")
    r += 3 + len(ratings)
    put(ws, f"A{r}", "Rating ladder on Oman case 3 (GW-scale tender, 25-yr PPA): only the buyer's credit changes", bold=True)
    put(ws, f"A{r + 1}", "Debt pays the Saudi cost plus the default spread gap; equity adds the same gap scaled by Oman's "
                         "country-risk-to-spread ratio, so Baa3 is case 3 and Aa3 is what free cover would give.", F_NOTE)
    rungs = [("Aa3", "DS_KSA"), ("A1", "DS_A1"), ("A2", "DS_A2"), ("A3", "DS_A3"), ("Baa1", "DS_BAA1"),
             ("Baa2", "DS_BAA2"), ("Baa3", "DS_OMN"), ("Ba1", "DS_BA1")]
    lad = []
    for rating, ds in rungs:
        v = list(scaled)
        v[5] = f"=KD_KSA+{ds}-DS_KSA"
        v[6] = f"=EQ_HURDLE+({ds}-DS_KSA)*(CRP_OMN-CRP_KSA)/(DS_OMN-DS_KSA)"
        lad.append((rating, v))
    lt = r + 2
    ladder = scenario_table(ws, lt, lad)
    put(ws, f"R{lt}", "Default spread", F_HEAD, fill=FILL_HEAD)
    for i, (_, ds) in enumerate(rungs):
        put(ws, f"R{lt + 1 + i}", f"={ds}", F_LINK, PCT2)
    l_top, l_bot = lt + 1, lt + len(rungs)
    bk.name("CR_LADDER", f"Credit!$A${l_top}:$Q${l_bot}")
    aa3, baa3, ba1 = ladder["Aa3"], ladder["Baa3"], ladder["Ba1"]
    baa3_row = l_top + [k for k, _ in rungs].index("Baa3")
    r = l_bot + 2
    cr = [("CR_NOTCHES", "Notches from Aa3 to Baa3", f'=MATCH("Baa3",$A${l_top}:$A${l_bot},0)-MATCH("Aa3",$A${l_top}:$A${l_bot},0)', "0"),
          ("CR_SUPPORT", "Tariff saved by Saudi-grade credit before any fee (Baa3 less Aa3, USc/kWh)", f"={baa3}-{aa3}", CENTS),
          ("CR_PER_NOTCH", "Average cost of one notch (USc/kWh)", "=CR_SUPPORT/CR_NOTCHES", CENTS),
          ("CR_SUPPORT_USDM", "The same on uncontracted 2031 solar (USD m/yr)", "=CR_SUPPORT*OMN_OPEN_TWH_2031*10", NUM0),
          ("CR_SUPPORT_NET", "Left after the guarantee fee (USc/kWh)", "=OMN_CASE3-OMN_CASE4", CENTS),
          ("CR_SUPPORT_NET_USDM", "Left after the fee, on uncontracted 2031 solar (USD m/yr)", "=CR_SUPPORT_NET*OMN_OPEN_TWH_2031*10", NUM0),
          ("CR_FEE_MAX", "Fee at which credit cover saves nothing (share a year)",
           ("=GEAR_WACC*(DS_OMN-DS_KSA)*(1-TAX_OMN)/(GEAR_WACC*(1-TAX_OMN)+1-GEAR_WACC)"
           "+(1-GEAR_WACC)*(CRP_OMN-CRP_KSA)/(GEAR_WACC*(1-TAX_OMN)+1-GEAR_WACC)"), PCT2),
          ("CR_DOWNGRADE", "Cost of a downgrade from Baa3 to Ba1 (USc/kWh)", f"={ba1}-{baa3}", CENTS)]
    for i, (name, label, f, fmt) in enumerate(cr):
        put(ws, f"A{r + i}", label)
        put(ws, f"B{r + i}", f, fmt=fmt, fill=FILL_OUT)
        bk.name(name, f"Credit!$B${r + i}")
    extents["Credit"] = f"A1:R{r + len(cr)}"
    add_chart(ws, f"D{l_bot + 2}", "Oman case 3 re-priced at each rating of the buyer (USc/kWh)", f"$A${l_top}:$A${l_bot}",
              [(f"$Q${lt}", f"$Q${l_top}:$Q${l_bot}", C_BLUE, True)], size=(21, 8), kind="line", axis_fmt="0.00", legend=False, zero=False)

    # Drivers ----------------------------------------------------------
    ws = bk.sheet("Drivers", "Drivers: dearer modules, war risk and higher rates lift the next Saudi round above Najran",
                  "Najran's bid re-priced one driver at a time from its own return and 2025 cost, then Oman's 25-yr, GW-scale "
                  "tender with the same steps. All steps run from the October 2025 award to December 2026.",
                  widths=[44] + [11] * 17)
    put(ws, "A4", "What moved since the Najran bid", bold=True)
    header(ws, 5, ["Driver", "Value"])
    mv = [("DRV_MOD_STEP", "Module price move, OPIS October 2025 to December 2026 (USD/kWac)",
           "=(MODULE_PRICE-MOD_OCT25_OPIS)*1000*DCAC", NUM1),
          ("DRV_MOD_CHECK", "Memo: InfoLink over the same months, different regions (USD/kWac)",
           "=(MOD_DEC26-MOD_OCT25_INFO)*1000*DCAC", NUM1),
          ("DRV_RATE_MOVE", "US 10-yr Treasury, December 2026 less October 2025 (monthly averages)",
           "=UST10_DEC26-UST10_OCT25", PCT2),
          ("DRV_RATE_ADD", "Added to Najran's return (both debt and equity move with the long rate)",
           "=DRV_RATE_MOVE*(GEAR_WACC*(1-TAX_KSA)+1-GEAR_WACC)", PCT2),
          ("DRV_RATE_OMN", "Added to Oman's cost of debt: 10-yr swap, December 2025 to 2026", "=BASE_RATE-SWAP10_DEC25", PCT2),
          ("DRV_R7_E", "Round 7 sites, MW-weighted energy (kWh/kWac)",
           "=SUMPRODUCT(INDEX(RND7_LIVE,0,3),INDEX(RND7_LIVE,0,4))/SUM(INDEX(RND7_LIVE,0,3))", NUM0),
          ("DRV_FED", "Memo: US fed funds upper bound", "=FED_UPPER", PCT2),
          ("DRV_SAMA", "Memo: SAMA repo rate", "=SAMA_REPO", PCT2),
          ("DRV_CBO", "Memo: Central Bank of Oman repo rate", "=OMN_REPO", PCT2)]
    for i, (name, label, f, fmt) in enumerate(mv):
        put(ws, f"A{6 + i}", label)
        put(ws, f"B{6 + i}", f, F_LINK if f[1:].isidentifier() else F_BASE, fmt)
        bk.name(name, f"Drivers!$B${6 + i}")
    put(ws, "C6", "One index at both dates, but its module class changed from above 600 W to below 655 W in between, so part "
                  "of the step may be a change of product.", F_NOTE)
    # Najran at its bid return: no gearing, so the scenario WACC is the return itself.
    bid = ["=CX_DISCLOSED_2025", "=E_NAJRAN", "=OPEX", "=DEGR", "=OPEX_ESC", "=KD_KSA", "=IRR_NAJRAN", "=0", "=TAX_KSA",
           "=PPA_YEARS", "=DEP_YEARS"]
    steps = ["Start", "Module price", "War-risk premium", "Long rates", "Site sun"]

    def walk(start, rate, sun, war="WAR_RISK"):
        """Cumulative rows: each step changes one driver; `rate` maps input column -> name added for the rate move."""
        v, out = list(start), [("Start", list(start))]
        v[0] += "+DRV_MOD_STEP"
        out.append(("Module price", list(v)))
        v[0] += "+" + war
        out.append(("War-risk premium", list(v)))
        for k, add in rate.items():
            v[k] += "+" + add
        out.append(("Long rates", list(v)))
        v[1] = sun or v[1]
        out.append(("Site sun", list(v)))
        return out

    put(ws, "A15", "Saudi Arabia: Najran's bid re-priced one driver at a time", bold=True)
    ksa_bridge = scenario_table(ws, 16, walk(bid, {6: "DRV_RATE_ADD"}, "=DRV_R7_E"))
    put(ws, "A23", "Oman's GW-scale, 25-yr tender with the same steps: 2025 cost and swap to today's (Ibri keeps its own sun)", bold=True)
    omn_2025 = list(scaled)
    omn_2025[0], omn_2025[5] = "=CX_DISCLOSED_2025", "=KD_OMN-DRV_RATE_OMN"
    omn_bridge = scenario_table(ws, 24, walk(omn_2025, {5: "DRV_RATE_OMN"}, None))
    put(ws, "A31", "Hormuz scenarios for the next Saudi round (war-risk premium only)", bold=True)
    scen = [(label, walk(bid, {6: "DRV_RATE_ADD"}, "=DRV_R7_E", war)[-1][1]) for label, war in
            (("Normal shipping", "WAR_RISK_LO"), ("Partial disruption", "WAR_RISK"), ("Strait closed", "WAR_RISK_HI"))]
    scen_out = scenario_table(ws, 32, scen)
    r = 37
    put(ws, f"A{r}", "Bridge (USc/kWh)", bold=True)
    header(ws, r + 1, ["Step", "Saudi tariff", "Saudi change", "Oman tariff", "Oman change"])
    for i, label in enumerate(steps):
        rr = r + 2 + i
        put(ws, f"A{rr}", label)
        put(ws, f"B{rr}", f"={ksa_bridge[label]}", F_LINK, CENTS)
        put(ws, f"C{rr}", "" if i == 0 else f"=B{rr}-B{rr - 1}", fmt=CENTS)
        put(ws, f"D{rr}", f"={omn_bridge[label]}", F_LINK, CENTS)
        put(ws, f"E{rr}", "" if i == 0 else f"=D{rr}-D{rr - 1}", fmt=CENTS)
    b_bot = r + 1 + len(steps)
    bk.name("DRV_BRIDGE", f"Drivers!$A${r + 2}:$E${b_bot}")
    bk.name("DRV_R8_NOW", f"Drivers!$B${b_bot}")
    bk.name("DRV_OMN_NOW", f"Drivers!$D${b_bot}")
    r = b_bot + 2
    header(ws, r, ["Hormuz scenario", "War risk USD/kWac", "Tariff (USc)"])
    for i, (label, war) in enumerate((("Normal shipping", "WAR_RISK_LO"), ("Partial disruption", "WAR_RISK"),
                                      ("Strait closed", "WAR_RISK_HI"))):
        put(ws, f"A{r + 1 + i}", label)
        put(ws, f"B{r + 1 + i}", f"={war}", F_LINK, NUM0)
        put(ws, f"C{r + 1 + i}", f"={scen_out[label]}", F_LINK, CENTS, FILL_OUT)
    bk.name("DRV_SCEN", f"Drivers!$A${r + 1}:$C${r + 3}")
    r += 6
    put(ws, f"A{r - 1}", "Oman with today's module price and freight on top of the base capex", bold=True)
    now_1, now_3 = list(omn), list(omn_2025)
    now_1[0] += "+DRV_MOD_STEP+WAR_RISK"
    now_3[0], now_3[2], now_3[5] = now_3[0] + "+DRV_MOD_STEP+WAR_RISK", "=OMN_OPEX", "=KD_OMN"
    now = scenario_table(ws, r, [("Case 1, as today", now_1), ("Case 3, with O&M still at the 500 MW level", now_3)])
    bk.name("DRV_OMN1_NOW", now["Case 1, as today"])
    bk.name("DRV_OMN3_NOW_OM", now["Case 3, with O&M still at the 500 MW level"])
    extents["Drivers"] = f"A1:Q{r + 2}"

    # Roadmap ----------------------------------------------------------
    ws = bk.sheet("Roadmap", "Roadmap: Saudi rounds keep coming while Oman's grid, storage and link decide how much solar it can absorb",
                  "Dated tender, regulation, credit, grid, storage and trade events. Quantities are links to Inputs; event "
                  "text carries none.", widths=[13, 11, 8, 11, 70, 11, 12, 10, 9, 14])
    header(ws, 4, ["ID", "Date", "Country", "Stream", "Event", "Linked value", "Unit", "Month index", "Status", "Sources"])
    road = load("roadmap.csv")
    rd_top, rd_bot = 5, 4 + len(road)
    for i, e in enumerate(road):
        rr = rd_top + i
        for c, key in zip("ABCDEIJ", ("id", "date", "country", "stream", "event", "status", "source_ids")):
            put(ws, f"{c}{rr}", e[key], F_INPUT if c == "B" else F_BASE)
        if e["value_id"]:
            put(ws, f"F{rr}", f"={e['value_id']}", F_LINK, "#,##0.###")
            put(ws, f"G{rr}", units[e["value_id"]])
        put(ws, f"H{rr}", f"=VALUE(LEFT(B{rr},4))*12+VALUE(MID(B{rr},6,2))", fmt="0")
        if e["id"] == "ASOF":
            bk.name("ASOF", f"Roadmap!$B${rr}")
    bk.name("ROADMAP", f"Roadmap!$A${rd_top}:$J${rd_bot}")
    r = rd_bot + 2
    put(ws, f"A{r}", "Oman's grid: demand, solar share, storage and the link", bold=True)
    put(ws, f"B{r + 1}", 2025, F_INPUT, "0")
    put(ws, f"C{r + 1}", 2032, F_INPUT, "0")
    put(ws, f"A{r + 1}", "7-Year Statement base and end year")
    grd = [("OMN_PEAK_CAGR_CALC", "MIS peak growth, 2025 to 2032 (calculated)",
            f"=(OMN_PEAK_2032/OMN_PEAK_2025)^(1/(C{r + 1}-B{r + 1}))-1", PCT2),
           ("OMN_PEAK_CAGR_REP", "MIS peak growth reported by Nama PWP", "=OMN_PEAK_CAGR", PCT2),
           ("OMN_PEAK_GROWTH_2025", "MIS peak growth in 2025 (actual)", "=OMN_PEAK_2025/OMN_PEAK_2024-1", PCT2),
           ("OMN_SOLAR_SHARE_2031", "National solar as a share of national demand, 2031 (main grid plus Dhofar)",
            "=OMN_SOLAR_TWH_2031/OMN_DEMAND_NAT_2031", PCT),
           ("OMN_DEMAND_NAT_2031", "National demand 2031 (TWh)", "=OMN_DEMAND_2031+OMN_DPS_DEMAND_2031", "0.0"),
           ("OMN_RE_SHARE_2031", "All renewables, share of 2031 generation (PWP plan)", "=OMN_RE_2031", PCT),
           ("OMN_SOLAR_GW_2031", "Solar capacity that output implies at Ibri's yield (GW)", "=OMN_SOLAR_TWH_2031*1000/E_OMN",
            "0.0"),
           ("OMN_SOLAR_PEAK_SHARE", "That capacity over the main grid's 2031 peak (curtailment flag; Dhofar's peak is not in the data)",
            "=OMN_SOLAR_GW_2031*1000/OMN_PEAK_2031", PCT),
           ("OMN_LINK_PEAK_SHARE", "GCCIA link net capacity as a share of 2031 peak", "=GCCIA_OMN_MW/OMN_PEAK_2031", PCT),
           ("KSA_BESS_HOURS", "Saudi battery groups: hours of storage per MW", "=(BESS_R1_GWH+BESS_R2_GWH)/(BESS_G1_GW+BESS_G2_GW)",
            "0.0"),
           ("KSA_BESS_PER_SOLAR", "Saudi battery GWh per GW of operating solar", "=(BESS_R1_GWH+BESS_R2_GWH)/KSA_SOLAR_INSTALLED",
            "0.00")]
    for i, (name, label, f, fmt) in enumerate(grd):
        put(ws, f"A{r + 2 + i}", label)
        put(ws, f"B{r + 2 + i}", f, fmt=fmt, fill=FILL_OUT)
        bk.name(name, f"Roadmap!$B${r + 2 + i}")
    bk.name("ROAD_GRID", f"Roadmap!$A${r + 2}:$B${r + 1 + len(grd)}")
    extents["Roadmap"] = f"A1:J{r + 1 + len(grd)}"

    # Trade ------------------------------------------------------------
    ws = bk.sheet("Trade", "Trade: solar frees oil and gas worth far more than its tariff, and Oman pays four times Najran for power today",
                  "Deal terms from public financial closes, the export value of fuel solar frees at three oil prices, "
                  "Nama PWP's average power cost, and the shipping routes the war has squeezed.",
                  widths=[13, 26, 8, 8, 9, 9, 9, 9, 9, 10, 22, 60, 16])
    header(ws, 4, ["ID", "Project", "Country", "MWac", "Award", "Financial close", "COD", "Months award to FC",
                   "Debt USD m", "Debt USD/kWac", "EPC", "Lenders", "Sources"])
    deals = load("deals.csv")
    dl_top, dl_bot = 5, 4 + len(deals)
    for i, d in enumerate(deals):
        rr = dl_top + i
        m = f"MATCH($A{rr},{tr('A')},0)"
        put(ws, f"A{rr}", d["id"])
        for c, src, fmt in (("B", "B", None), ("C", "C", None), ("D", "H", NUM0), ("E", "M", None)):
            put(ws, f"{c}{rr}", f"=INDEX({tr(src)},{m})", F_LINK, fmt)
        put(ws, f"F{rr}", d["fc_date"], F_INPUT)
        put(ws, f"G{rr}", d["cod_date"], F_INPUT)
        put(ws, f"H{rr}", f'=IF(F{rr}="","",VALUE(LEFT(F{rr},4))*12+VALUE(MID(F{rr},6,2))-VALUE(LEFT(E{rr},4))*12-VALUE(MID(E{rr},6,2)))',
            fmt="0")
        put(ws, f"I{rr}", num(d["debt_usd_m"]), F_INPUT, NUM1)
        put(ws, f"J{rr}", f'=IF(I{rr}="","",I{rr}*1000/D{rr})', fmt=NUM0)
        put(ws, f"K{rr}", d["epc"])
        put(ws, f"L{rr}", d["lenders"])
        put(ws, f"M{rr}", d["source_ids"], F_NOTE)
    bk.name("DEALS", f"Trade!$A${dl_top}:$M${dl_bot}")
    r = dl_bot + 2
    put(ws, f"A{r}", "Export value of the crude Saudi solar frees (USD bn/yr, Brent less the saved-barrel discount)", bold=True)
    header(ws, r + 1, ["Fleet", "Barrels (m/yr)", "", "", "Base Brent", "Brent Nov 2026", "Brent 2026 peak"])
    for i, (label, p) in enumerate((("Installed solar (KAPSARC, Aug 2026)", "OP"), ("Contracted utility PV", "CT"))):
        rr = r + 2 + i
        put(ws, f"A{rr}", label)
        put(ws, f"B{rr}", f"=IMP_{p}_MBBL", F_LINK, NUM1)
        for c, b in zip("EFG", ("BRENT", "BRENT_NOV26", "BRENT_PEAK26")):
            put(ws, f"{c}{rr}", f"=$B{rr}*({b}-OIL_DISC)/1000", fmt="0.00", fill=FILL_OUT)
        bk.name(f"TR_OIL_{p}_BASE", f"Trade!$E${rr}")
    bk.name("TR_OIL", f"Trade!$A${r + 2}:$G${r + 3}")
    put(ws, f"A{r + 4}", "Crude freed by operating solar as a share of oil moved on bypass routes")
    put(ws, f"E{r + 4}", "=IMP_OP_KBD/1000/HORMUZ_BYPASS_MBD", fmt=PCT, fill=FILL_OUT)
    bk.name("TR_BYPASS_SHARE", f"Trade!$E${r + 4}")
    r += 6
    put(ws, f"A{r}", "Oman: gas that 2031 solar frees, against LNG exports (LNG values need liquefaction capacity Oman does not have spare)", bold=True)
    gas = [("TR_LNG_MMBTU", "LNG exports 2025 (million MMBtu)", "=OMN_LNG_MT_2025*MMBTU_PER_T_LNG", NUM0),
           ("TR_GAS_SAVED", "Gas saved by 2031 solar (million MMBtu)", "=OMN_IMP_MMBTU_2031", NUM0),
           ("TR_LNG_SHARE", "Gas saved as a share of LNG exports", "=TR_GAS_SAVED/TR_LNG_MMBTU", PCT),
           ("TR_GAS_BASE", "Value at the oil-linked netback, base Brent (USD m/yr)",
            "=TR_GAS_SAVED*(BRENT*LNG_SLOPE-LNG_NETBACK_COST)", NUM0),
           ("TR_GAS_NOV26", "Value at the oil-linked netback, Brent Nov 2026 (USD m/yr)",
            "=TR_GAS_SAVED*(BRENT_NOV26*LNG_SLOPE-LNG_NETBACK_COST)", NUM0),
           ("TR_GAS_JKM", "Value at the JKM spot netback, 18 December 2026 (USD m/yr)", "=TR_GAS_SAVED*(JKM_DEC26-LNG_NETBACK_COST)", NUM0),
           ("TR_GAS_IND", "Value at the price Omani industry pays (USD m/yr)", "=TR_GAS_SAVED*OMN_GAS_IND", NUM0)]
    oman_rows = [("NAMA_AVG_C", "Nama PWP average MIS power cost 2025 (USc/kWh)",
                 "=100*NAMA_COST_OMR_M/FX_OMR/NAMA_GWH_2025", CENTS),
                ("NAMA_X_NAJRAN", "Nama's average cost over Najran's tariff (x)", "=NAMA_AVG_C/T_NAJRAN", "0.0x"),
                ("NAMA_X_OMN3", "Nama's average cost over Oman case 3 (x)", "=NAMA_AVG_C/OMN_CASE3", "0.0x"),
                ("HYDROM_X", "Hydrom's hydrogen renewables over Oman's 2031 peak demand (x)",
                 "=HYDROM_GW*1000/OMN_PEAK_2031", "0.0x"),
                ("LINK_TWH", "GCCIA link exports at the assumed load factor (TWh/yr)",
                 "=GCCIA_OMN_MW*8760*LINK_LF/1000000", "0.0"),
                ("LINK_VALUE_USDM", "Ceiling on link export value at the LNG-netback fuel cost (USD m/yr)",
                 "=LINK_TWH*OMN_AVOIDED_LNG*10", NUM0)]
    for i, (name, label, f, fmt) in enumerate(gas):
        put(ws, f"A{r + 1 + i}", label)
        put(ws, f"E{r + 1 + i}", f, fmt=fmt, fill=FILL_OUT)
        bk.name(name, f"Trade!$E${r + 1 + i}")
    bk.name("TR_GAS", f"Trade!$A${r + 1}:$E${r + len(gas)}")
    r += len(gas) + 2
    put(ws, f"A{r}", "Oman's buyer, hydrogen and the link", bold=True)
    for i, (name, label, f, fmt) in enumerate(oman_rows):
        put(ws, f"A{r + 1 + i}", label)
        put(ws, f"E{r + 1 + i}", f, fmt=fmt, fill=FILL_OUT)
        bk.name(name, f"Trade!$E${r + 1 + i}")
    r += len(oman_rows) + 2
    put(ws, f"A{r}", "Routes for the map (paths are lon lat waypoints)", bold=True)
    header(ws, r + 1, ["ID", "Name", "Kind", "Status", "Capacity", "Unit", "Via", "", "", "", "", "Path", "Sources"])
    routes = load("routes.csv")
    for i, t in enumerate(routes):
        rr = r + 2 + i
        for c, key in zip("ABCDGLM", ("id", "name", "kind", "status", "via", "path", "source_ids")):
            put(ws, f"{c}{rr}", t[key], F_NOTE if c == "M" else F_BASE)
        if t["capacity_id"]:
            put(ws, f"E{rr}", f"={t['capacity_id']}", F_LINK, "#,##0.0")
            put(ws, f"F{rr}", units[t["capacity_id"]])
    bk.name("ROUTES", f"Trade!$A${r + 2}:$M${r + 1 + len(routes)}")
    extents["Trade"] = f"A1:M{r + 1 + len(routes)}"

    # Backtest ---------------------------------------------------------
    ws = bk.sheet("Backtest", "Back-test: Oman already bought one plant well below commercial cost; Round 5 returns come close to Round 6 on average but miss single sites by up to a fifth",
                  "Ibri II's price is implied, not a contract tariff: its owner's audited revenue over the energy Nama PWP bought. The plant is "
                  "an operating lease, so revenue may be straight-lined and may hold small non-energy items.",
                  widths=[62] + [12] * 17)
    put(ws, "A4", "Ibri II as filed (500 MWac, 15-year PPA from June 2021)", bold=True)
    filed = [("BT_REV_C", "Implied revenue 2025 (USc/kWh)", "=100*IBRI2_REV_2025/FX_SAR/IBRI2_GWH_2025", CENTS),
             ("BT_E", "Energy bought in 2025 (kWh/kWac)", f"=IBRI2_GWH_2025*1000/{mw_of('\"IBRI2\"')}", NUM0),
             ("BT_CAPEX", "Cost (USD/kWac), ACWA Power's file", f"=IBRI2_COST_USDM*1000/{mw_of('\"IBRI2\"')}", NUM0),
             ("BT_OM25", "O&M 2025: revenue less operating profit before depreciation (USD/kWac)",
              f"=(IBRI2_REV_2025-IBRI2_EBITDA_2025)/FX_SAR*1000/{mw_of('\"IBRI2\"')}", NUM1),
             ("BT_OM24", "The same in 2024", f"=(IBRI2_REV_2024-IBRI2_EBITDA_2024)/FX_SAR*1000/{mw_of('\"IBRI2\"')}", NUM1),
             ("BT_KD", "Finance charges over average debt 2025", "=IBRI2_FIN_2025/AVERAGE(IBRI2_DEBT_2024,IBRI2_DEBT_2025)", PCT2),
             ("BT_DSCR", "Operating profit over interest plus debt repaid, 2025 (x)",
              "=IBRI2_EBITDA_2025/(IBRI2_FIN_2025+IBRI2_DEBT_2024-IBRI2_DEBT_2025)", "0.00x"),
             ("BT_LIFE", "Life the owner's depreciation implies (years)", "=IBRI2_COST_USDM*FX_SAR/IBRI2_DEP_2025", NUM1),
             ("BT_PPA", "Contract length (years)", "=INDEX(Tracker!$S:$S,MATCH(\"IBRI2\",Tracker!$A:$A,0))", "0"),
             ("BT_OM_MBR5", "Beside it, 900 MW in Dubai: MBR Phase 5's O&M in 2025 on the same count (USD/kWac)",
              f"=(MBR5_REV_2025-MBR5_EBITDA_2025)/FX_SAR*1000/{mw_of('\"MBR5\"')}", NUM1)]
    for i, (name, label, f, fmt) in enumerate(filed):
        put(ws, f"A{5 + i}", label)
        put(ws, f"B{5 + i}", f, fmt=fmt, fill=FILL_OUT if i == 0 else None)
        bk.name(name, f"Backtest!$B${5 + i}")
    own = ["=BT_CAPEX", "=BT_E", "=OMN_OPEX", "=DEGR", "=OPEX_ESC", "=BT_KD", "=KE_OMN", "=GEAR_WACC", "=TAX_OMN", "=BT_PPA", "=BT_PPA"]
    own_life = [*own[:9], "=IBRI2_LIFE", "=IBRI2_LIFE"]
    put(ws, "A15", "What the model says Ibri II needs at commercial returns: its own cost, output, O&M and filed cost of debt", bold=True)
    bt = scenario_table(ws, 16, [("Over the 15-year contract", own), ("Over a 30-year life", own_life)])
    bk.name("BT_MODEL_PPA", bt["Over the 15-year contract"])
    bk.name("BT_MODEL_LIFE", bt["Over a 30-year life"])
    put(ws, "A20", "Implied revenue against the contract-length tariff")
    put(ws, "B20", "=BT_REV_C/BT_MODEL_PPA-1", fmt=PCT, fill=FILL_OUT)
    put(ws, "A21", "Implied revenue against the 30-year tariff")
    put(ws, "B21", "=BT_REV_C/BT_MODEL_LIFE-1", fmt=PCT, fill=FILL_OUT)
    bk.name("BT_GAP_PPA", "Backtest!$B$20")
    bk.name("BT_GAP_LIFE", "Backtest!$B$21")

    put(ws, "A23", "Return each plant earns at its own price, unlevered and after tax", bold=True)
    header(ws, 24, ["Case", "Price USc/kWh", "Energy kWh/kWac", "O&M USD/kWac", "Capex USD/kWac", "Tax", "Years", "Return",
                    "US 10-yr, award year", "Return less US 10-yr", "First-year profit / capex"])
    ibri = ["=BT_REV_C", "=BT_E", "=OMN_OPEX", "=BT_CAPEX", "=TAX_OMN"]
    naj = ["=T_NAJRAN", "=E_NAJRAN", "=OPEX", "=CX_DISCLOSED_2025", "=TAX_KSA"]
    u19, u25 = "=UST10_2019", "=UST10_OCT25"
    rets = [("Ibri II, 15-year contract", ibri, "=BT_PPA", u19, "BT_IRR_PPA"), ("Ibri II, extended to 30 years", ibri, "=IBRI2_LIFE", u19, "BT_IRR_LIFE"),
            ("Ibri II at USD 400m, 15-year contract", [*ibri[:3], f"=IBRI2_COST_USDM_LO*1000/{mw_of('\"IBRI2\"')}", ibri[4]], "=BT_PPA", u19, "BT_IRR_PPA400"),
            ("Ibri II at USD 400m, extended to 30 years", [*ibri[:3], f"=IBRI2_COST_USDM_LO*1000/{mw_of('\"IBRI2\"')}", ibri[4]], "=IBRI2_LIFE", u19, "BT_IRR_LIFE400"),
            ("Najran, 25-year contract", naj, "=PPA_YEARS", u25, "BT_NAJ_PPA"), ("Najran, extended to 30 years", naj, "=IBRI2_LIFE", u25, "BT_NAJ_LIFE")]
    put(ws, "L24", "Yearly cash flow, USD/kWac: year 0 onwards", F_HEAD, fill=FILL_HEAD)
    for t in range(YEARS + 1):
        put(ws, f"{col(12 + t)}23", t, fmt="0")
    cf_end = col(12 + YEARS)
    for i, (label, src, yrs, ust, name) in enumerate(rets):
        r = 25 + i
        put(ws, f"A{r}", label)
        for c, f, fmt in zip("BCDEF", src, (CENTS, NUM0, NUM1, NUM0, PCT)):
            put(ws, f"{c}{r}", f, F_LINK, fmt)
        put(ws, f"G{r}", yrs, F_LINK, "0")
        put(ws, f"H{r}", f"=IRR(L{r}:{cf_end}{r},0.01)", fmt=PCT2, fill=FILL_OUT)
        put(ws, f"I{r}", ust, F_LINK, PCT2)
        put(ws, f"J{r}", f"=H{r}-I{r}", fmt=PCT2)
        put(ws, f"K{r}", f"=(B{r}/100*C{r}-D{r})/E{r}", fmt=PCT)
        put(ws, f"L{r}", f"=-E{r}", fmt=NUM1)
        for t in range(1, YEARS + 1):
            c = col(12 + t)
            put(ws, f"{c}{r}", f"=IF({c}$23<=$G{r},($B{r}/100*$C{r}*(1-DEGR)^({c}$23-1)-$D{r}*(1+OPEX_ESC)^({c}$23-1))*(1-$F{r})"
                               f"+$F{r}*$E{r}/$G{r},0)", fmt=NUM1)
        bk.name(name, f"Backtest!$H${r}")
    bk.name("BT_RETURNS", f"Backtest!$A$25:$K${24 + len(rets)}")
    put(ws, "A32", "O&M for Ibri II is OMN_OPEX, the mean of its 2024 and 2025 accounts. Extension assumes the same price after the contract, which "
                   "nobody has promised. Returns exclude what sponsors earn on fees, O&M contracts and refinancing.", F_NOTE)

    put(ws, "A34", "Round 6 predicted from Round 5 returns, the way Round 7 is predicted from Round 6", bold=True)
    r5 = f'SUMPRODUCT(--({eng_rng("E")}="R5"),{eng_rng("H")},{eng_rng("X")})/SUMIFS({eng_rng("H")},{eng_rng("E")},"R5")'
    put(ws, "A35", "Round 5 return, weighted by MW, at each project's disclosed cost or the 2024 average")
    put(ws, "B35", f"={r5}", fmt=PCT2, fill=FILL_OUT)
    bk.name("BT_R5_RATE", "Backtest!$B$35")
    bk.name("CX_DISCLOSED_2024", f"Capex!$G${ff + 1}")
    r6 = [t for t in tracker if t["round"] == "R6" and t["in_analysis"] == "Y" and t["id"] in yields]
    pred = lambda cx: [(f"{t['project']}{' ' * (cx == 'CX_DISCLOSED_2025')}", [f"={cx}", f"=E_{t['id']}", "=OPEX", "=DEGR", "=OPEX_ESC",
                        "=KD_KSA_AWARD", "=BT_R5_RATE", "=0", "=TAX_KSA", "=PPA_YEARS", "=DEP_YEARS"]) for t in r6]
    then_, hind = scenario_table(ws, 36, pred("CX_DISCLOSED_2024")), scenario_table(ws, 42, pred("CX_DISCLOSED_2025"))
    header(ws, 48, ["Site", "MWac", "Actual USc", "Predicted, 2024 cost known then", "Error", "Predicted, 2025 cost", "Error"])
    for i, t in enumerate(r6):
        r = 49 + i
        put(ws, f"A{r}", t["project"])
        put(ws, f"B{r}", f"=INDEX(Engine!$H:$H,MATCH(\"{t['id']}\",Engine!$A:$A,0))", F_LINK, NUM0)
        put(ws, f"C{r}", f"=T_{t['id']}", F_LINK, CENTS)
        put(ws, f"D{r}", f"={then_[t['project']]}", F_LINK, CENTS)
        put(ws, f"F{r}", f"={hind[t['project'] + ' ']}", F_LINK, CENTS)
    b, e_ = 49, 48 + len(r6)
    put(ws, f"A{e_ + 1}", "Round 6, weighted by MW", bold=True)
    for c in "CDF":
        put(ws, f"{c}{e_ + 1}", f"=SUMPRODUCT($B{b}:$B{e_},{c}{b}:{c}{e_})/SUM($B{b}:$B{e_})", fmt=CENTS, fill=FILL_OUT)
    for r in range(b, e_ + 2):
        put(ws, f"E{r}", f"=D{r}/C{r}-1", fmt=PCT)
        put(ws, f"G{r}", f"=F{r}/C{r}-1", fmt=PCT)
    put(ws, f"A{e_ + 2}", "Average size of the site errors")
    for c in "EG":
        put(ws, f"{c}{e_ + 2}", f"=SUMPRODUCT(ABS({c}{b}:{c}{e_}))/COUNT({c}{b}:{c}{e_})", fmt=PCT, fill=FILL_OUT)
    bk.name("BT_R6", f"Backtest!$A${b}:$G${e_ + 1}")
    bk.name("BT_R6_ERR", f"Backtest!$E${e_ + 1}")
    bk.name("BT_R6_ERR25", f"Backtest!$G${e_ + 1}")
    bk.name("BT_R6_MAE", f"Backtest!$E${e_ + 2}")
    bk.name("BT_R6_MAE25", f"Backtest!$G${e_ + 2}")
    r = e_ + 5
    put(ws, f"A{r}", "Does design still matter if Oman's bidders take Ibri II's return? Next tenders at a 30-year life (USc/kWh)", bold=True)
    thin = lambda start, ret: [*start[:5], start[5], ret, "=0", "=TAX_OMN", "=IBRI2_LIFE", "=IBRI2_LIFE"]
    des = scenario_table(ws, r + 1, [
        ("500 MW, at Ibri II's 30-year return", thin(omn, "=BT_IRR_LIFE")),
        ("GW scale, at Ibri II's 30-year return", thin(scaled, "=BT_IRR_LIFE")),
        ("500 MW, that return plus the rise in the US 10-year since 2019", thin(omn, "=BT_IRR_LIFE+UST10_DEC26-UST10_2019")),
        ("GW scale, that return plus the rise in the US 10-year since 2019", thin(scaled, "=BT_IRR_LIFE+UST10_DEC26-UST10_2019"))])
    for k, c_ in zip(("BT_THIN_500", "BT_THIN_GW", "BT_THIN_500_NOW", "BT_THIN_GW_NOW"), des.values()):
        bk.name(k, c_)
    extents["Backtest"] = f"A1:{cf_end}{r + 5}"
    helper(ws, 20, 4, ["Case", "Return", "US 10-year Treasury, award year"],
           [(t, f"=H{q}", f"=I{q}") for t, q in (("Ibri II, 15-year contract", 25), ("Ibri II, 30-year life", 26),
                                                 ("Najran, 25-year contract", 29), ("Najran, 30-year life", 30))], {1: PCT, 2: PCT})
    add_chart(ws, "D4", "Return each plant earns at its own price, beside the US 10-year Treasury", "$T$5:$T$8",
              [("$U$4", "$U$5:$U$8", C_AMBER, True), ("$V$4", "$V$5:$V$8", C_GREY, True)], size=(21, 5.7), axis_fmt="0%", low_labels=True, zero=False)
    add_chart(ws, "I47", "Round 6: actual tariff and the one predicted from Round 5 returns (USc/kWh)", f"$A${b}:$A${e_}",
              [("$C$48", f"$C${b}:$C${e_}", C_AMBER, True), ("$D$48", f"$D${b}:$D${e_}", C_BLUE, True)], size=(20, 6))

    # Supply_chain -----------------------------------------------------
    ws = bk.sheet("Supply_chain", "Supply chain, polysilicon to grid: the Gulf makes polysilicon and trackers today; wafers, cells and modules are still only announced",
                  "Who makes or does each step, where, and its share of what Najran needs at commercial returns (Value_chain). GW a year is module "
                  "capacity at full output. A share appears once a step, on its first row.",
                  widths=[7, 44, 46, 14, 14, 66, 10, 13, 10, 36, 12, 14, 60])
    sc = load("supply_chain.csv")
    header(ws, 4, ["Step", "Stage", "Plant or party", "Place", "Country", "Owner", "GW a year", "Status", "Date", "Cost line on Value_chain",
                   "Share of Najran's cost", "Sources", "Note"])
    for i, x in enumerate(sc):
        r = 5 + i
        put(ws, f"A{r}", int(x["step"]), F_INPUT, "0")
        for c, k in zip("BCDEFHIJLM", ("stage", "plant", "place", "country", "owner", "status", "date", "cost_part", "source_ids", "note")):
            put(ws, f"{c}{r}", x[k], F_NOTE if c in "LM" else F_BASE)
        put(ws, f"G{r}", num(x["gw_per_year"]), F_INPUT, "0")
        put(ws, f"K{r}", f'=IF(J{r}="","",INDEX(VC_STACK,MATCH(J{r},INDEX(VC_STACK,0,1),0),3))', F_LINK, PCT)
    s_bot = 4 + len(sc)
    bk.name("SUPPLY_CHAIN", f"Supply_chain!$A$5:$M${s_bot}")
    put(ws, f"A{s_bot + 1}", "Total", bold=True)
    put(ws, f"K{s_bot + 1}", f"=SUM(K5:K{s_bot})", fmt=PCT, fill=FILL_OUT)
    bk.name("SC_SHARE_SUM", f"Supply_chain!$K${s_bot + 1}")
    r = s_bot + 3
    put(ws, f"A{r}", "Gulf capacity by status (GW a year); announced plants are not counted as supply", bold=True)
    header(ws, r + 1, ["", "Stage", "Operating", "Under construction", "Announced"])
    made = list(dict.fromkeys(x["stage"] for x in sc if x["gw_per_year"]))
    for i, stage in enumerate(made):
        put(ws, f"B{r + 2 + i}", stage)
        for c, st in zip("CDE", ("operating", "construction", "announced")):
            put(ws, f"{c}{r + 2 + i}", f'=SUMIFS($G$5:$G${s_bot},$B$5:$B${s_bot},$B{r + 2 + i},$H$5:$H${s_bot},"{st}")', fmt="0", fill=FILL_OUT)
    bk.name("SC_BY_STATUS", f"Supply_chain!$B${r + 2}:$E${r + 1 + len(made)}")
    r += 3 + len(made)
    put(ws, f"B{r}", "Oman's whole planned 2031 solar fleet (GWac)")
    put(ws, f"C{r}", "=OMN_SOLAR_GW_2031", F_LINK, "0.0")
    extents["Supply_chain"] = f"A1:M{r}"

    # System -----------------------------------------------------------
    ws = bk.sheet("System", "System value: scale and tenor leave Oman's solar room for some curtailment before gas fuel is cheaper; today's terms leave none",
                  "Delivered cost = tariff / (1 - curtailment), because the buyer pays for output it cannot use. Solar saves fuel in daylight; it "
                  "does not replace the gas plant needed at night.",
                  widths=[62, 14, 14, 14, 14, 14, 14, 14])
    header(ws, 4, ["Curtailment", "Oman today", "Scale and tenor", "Plus credit cover", "Gas fuel, regulated price", "Spot price 2025",
                   "Gas at the industrial price", "Gas at LNG netback"])
    marks = ("OMN_AVOIDED_GAS", "OMN_SPOT", "OMN_AVOIDED_IND", "OMN_AVOIDED_LNG")
    for i in range(9):
        r = 5 + i
        put(ws, f"A{r}", 0.05 * i, F_INPUT, "0%")
        for c, k in zip("BCD", (1, 3, 4)):
            put(ws, f"{c}{r}", f"=OMN_CASE{k}/(1-$A{r})", fmt=CENTS)
        for c, k in zip("EFGH", marks):
            put(ws, f"{c}{r}", f"={k}", F_LINK, CENTS)
    bk.name("SYS_CURVE", "System!$A$5:$H$13")
    put(ws, "A16", "Curtailment at which solar stops being cheaper (0% = already dearer)", bold=True)
    header(ws, 17, ["Against", "Oman today", "Scale and tenor", "Plus credit cover"])
    for i, (label, k) in enumerate(zip(("Gas fuel, regulated price", "Spot price 2025", "Gas at the industrial price", "Gas at LNG netback"), marks)):
        put(ws, f"A{18 + i}", label)
        for c, n in zip("BCD", (1, 3, 4)):
            put(ws, f"{c}{18 + i}", f"=MAX(0,1-OMN_CASE{n}/{k})", fmt=PCT, fill=FILL_OUT)
    bk.name("SYS_BREAKEVEN", "System!$A$18:$D$21")
    bk.name("SYS_BE_GAS3", "System!$C$18")
    bk.name("SYS_BE_SPOT3", "System!$C$19")
    put(ws, "A24", "Power after dark: what solar with storage costs (USc/kWh)", bold=True)
    firm = [("IRENA 2025, round-the-clock solar plus storage in the best regions, low", "=FIRM_LO/10", "SYS_FIRM_LO", "S57"),
            ("The same, high", "=FIRM_HI/10", "SYS_FIRM_HI", "S57"),
            ("Dubai MBR Phase 7: 3.2 GW with six-hour batteries (bid, not firm)",
             "=INDEX(Tracker!$X:$X,MATCH(\"MBR7\",Tracker!$A:$A,0))", "SYS_MBR7", "S121"),
            ("Nama PWP's average purchase cost 2025, all plants, capacity included", "=NAMA_AVG_C", "SYS_NAMA", "S84")]
    for i, (label, f, name, s_) in enumerate(firm):
        put(ws, f"A{25 + i}", label)
        put(ws, f"B{25 + i}", f, F_LINK, CENTS)
        put(ws, f"C{25 + i}", s_, F_NOTE)
        bk.name(name, f"System!$B${25 + i}")
    put(ws, "A29", "Firm solar, low end, over gas fuel at the regulated price (x)")
    put(ws, "B29", "=SYS_FIRM_LO/OMN_AVOIDED_GAS", fmt="0.0x", fill=FILL_OUT)
    bk.name("SYS_FIRM_X", "System!$B$29")
    put(ws, "A31", "No curtailment forecast is made: Nama PWP publishes none and no hourly load data was found. The warning sign is on the "
                   "Roadmap tab: planned solar capacity against the main grid's peak.", F_NOTE)
    extents["System"] = "A1:H31"

    # Uncertainty ------------------------------------------------------
    ws = bk.sheet("Uncertainty", "Uncertainty: on today's terms Oman's solar is more likely dearer than gas fuel than cheaper; with scale and tenor it is almost always cheaper, and usually cheaper even if large plants save nothing on O&M",
                  "Percentiles are inputs from src/nrep/simulate.py: 10,000 draws, fixed seed, each input triangular over its low, base and high, drawn "
                  "independently. Inputs that move together would widen or narrow these ranges.",
                  widths=[56, 14, 12, 12, 12, 12, 14, 14, 14] + [11] * 9)
    header(ws, 4, ["Headline", "Unit", "Base (live)", "P10", "P50", "P90", "All inputs at their low end for this output",
                   "All inputs at their high end", "Share of draws above zero", "Base when simulated"])
    unc = load("uncertainty.csv")
    for i, u in enumerate(unc):
        r = 5 + i
        f_ = PCT2 if u["unit"] == "share" else CENTS if u["unit"] == "USc/kWh" else NUM0
        put(ws, f"A{r}", u["label"])
        put(ws, f"B{r}", u["unit"])
        put(ws, f"C{r}", f"={u['live']}", F_LINK, f_)
        for c, k in zip("DEFGHJ", ("p10", "p50", "p90", "corner_low", "corner_high", "base")):
            put(ws, f"{c}{r}", float(u[k]), F_INPUT, f_)
        put(ws, f"I{r}", num(u["share_above_zero"]), F_INPUT, PCT)
        bk.name(f"UNC_{u['id']}", f"Uncertainty!$C${r}:$I${r}")
    u_bot = 4 + len(unc)
    bk.name("UNC_TABLE", f"Uncertainty!$A$5:$I${u_bot}")
    put(ws, f"A{u_bot + 1}", "The low and high columns are not a forecast range: they need every input to miss in the same direction at once. "
                             "Medians sit away from the base because several ranges are lopsided.", F_NOTE)

    r = u_bot + 3
    put(ws, f"A{r}", "Oman tornado: one input at a time, live formulas (USc/kWh)", bold=True)
    swings = [("Capex", 0, {1: "OMN_CAPEX", 3: "CAPEX"}), ("Yield factor", 1, None), ("O&M", 2, {1: "OMN_OPEX", 3: "OPEX"}),
              ("Degradation", 3, {1: "DEGR", 3: "DEGR"}), ("Swap rate", 5, "BASE_RATE"), ("Debt margin", 5, "MARGIN"),
              ("Equity hurdle", 6, None)]
    t_rows = []
    for k, start in ((1, omn), (3, scaled)):
        for label, idx, ids in swings:
            for side in ("LO", "HI"):
                v = list(start)
                if label == "Yield factor":
                    v[1] = f"=E_OMN/OMN_YIELD_CAL*OMN_YIELD_RANGE_{side}"
                elif label == "Equity hurdle":
                    v[6] = f"=KE_OMN+EQ_HURDLE_{side}-EQ_HURDLE"
                elif idx == 5:
                    v[5] = f"=KD_OMN+{ids}_{side}-{ids}"
                else:
                    v[idx] = f"={ids[k]}_{side}"
                t_rows.append((f"Case {k}: {label} {side.lower()}", v))
    top_t = r + 4 + len(swings)
    header(ws, r + 1, ["Input", "Today: low", "Today: high", "Swing", "Scale and tenor: low", "Scale and tenor: high", "Swing"])
    tor = scenario_table(ws, top_t, t_rows)
    for i, (label, _, _) in enumerate(swings):
        rr = r + 2 + i
        put(ws, f"A{rr}", label)
        for c, k, side in (("B", 1, "lo"), ("C", 1, "hi"), ("E", 3, "lo"), ("F", 3, "hi")):
            put(ws, f"{c}{rr}", f"={tor[f'Case {k}: {label} {side}']}", F_LINK, CENTS)
        put(ws, f"D{rr}", f"=ABS(C{rr}-B{rr})", fmt=CENTS)
        put(ws, f"G{rr}", f"=ABS(F{rr}-E{rr})", fmt=CENTS)
    bk.name("OMN_TORNADO", f"Uncertainty!$A${r + 2}:$G${r + 1 + len(swings)}")
    r = top_t + len(t_rows) + 2
    put(ws, f"A{r}", "Capex at which solar only matches gas fuel cost (USD/kWac)", bold=True)
    for i, k in enumerate((1, 3)):
        o_ = f"Oman!${{}}${40 + k}".format
        put(ws, f"A{r + 1 + i}", {1: "Oman today", 3: "With GW-scale tenders and 25-yr PPAs"}[k])
        put(ws, f"B{r + 1 + i}", f"=(1-TAX_OMN)*(OMN_AVOIDED_GAS/100*{o_('C')}*{o_('N')}-{o_('D')}*{o_('O')})/(1-{o_('P')})", fmt=NUM0, fill=FILL_OUT)
        bk.name(f"OMN_PARITY_CAPEX{k}", f"Uncertainty!$B${r + 1 + i}")
    extents["Uncertainty"] = f"A1:Q{r + 2}"
    top_u = u_bot + 4
    pick = [(t, next(5 + i for i, u in enumerate(unc) if u["id"] == k)) for t, k in (
        ("Oman today", "OMN_CASE1"), ("Scale and tenor", "OMN_CASE3"), ("Plus credit cover", "OMN_CASE4"), ("Gas fuel, regulated", "GAS"))]
    helper(ws, 19, top_u, ["Tariff or cost", "P10", "P10 to P50", "P50 to P90"],
           [(t, f"=D{q}", f"=E{q}-D{q}", f"=F{q}-E{q}") for t, q in pick], {})
    add_chart(ws, f"I{u_bot + 3}", "10,000 simulated draws (USc/kWh): pale is P10 to P50, dark is P50 to P90", f"$S${top_u + 1}:$S${top_u + len(pick)}",
              [(f"$T${top_u}", f"$T${top_u + 1}:$T${top_u + 4}", None, False), (f"$U${top_u}", f"$U${top_u + 1}:$U${top_u + 4}", C_AMBER_PALE, False),
               (f"$V${top_u}", f"$V${top_u + 1}:$V${top_u + 4}", C_AMBER, False)], size=(20, 5.7), kind="bar", stacked=True, gap=50, legend=False)

    # Plans ------------------------------------------------------------
    ws = bk.sheet("Plans", "Government plans against delivery: Saudi Arabia builds well below the pace its 2030 goal needs; Oman's plan is flat until 2028",
                  "Percentages are whole numbers. Pace is in the row's own unit per year: needed runs from the latest actual to the target, achieved "
                  "from the base year to the latest actual.",
                  widths=[16, 10, 18, 44, 60, 11, 18, 11, 11, 11, 11, 11, 12, 12, 11, 26, 11, 11, 24, 80])
    tg = load("targets.csv")
    header(ws, 4, ["ID", "Country", "Theme", "Document", "Target", "Value", "Unit", "Year", "Base", "Base year", "Actual", "Actual year",
                   "Pace needed", "Pace achieved", "Status", "Page", "Target from", "Actual from", "Sources", "Note"])
    for i, x in enumerate(tg):
        r = 5 + i
        for c, k in zip("ABCDEGOPQRST", ("id", "country", "theme", "document", "target", "unit", "status", "page", "evidence", "actual_evidence",
                                        "source_ids", "note")):
            put(ws, f"{c}{r}", x[k], F_NOTE if c in "ST" else F_BASE)
        for c, k in zip("FHIJKL", ("target_value", "target_year", "base_value", "base_year", "actual_value", "actual_year")):
            put(ws, f"{c}{r}", num(x[k]), F_INPUT, "0" if "year" in k else "#,##0.##")
        if x["pace_needed"]:
            put(ws, f"M{r}", f"=(F{r}-K{r})/(H{r}-L{r})", fmt="#,##0.00")
        if x["pace_achieved"]:
            put(ws, f"N{r}", f"=(K{r}-I{r})/(L{r}-J{r})", fmt="#,##0.00")
    r = 4 + len(tg)
    bk.name("TARGETS", f"Plans!$A$5:$T${r}")
    r += 2
    put(ws, f"A{r}", "Oman's planned energy mix (TWh), Nama PWP Issue 20, Figure 6: the printed share leaves out round-the-clock projects from 2030", bold=True)
    header(ws, r + 1, ["Year", "Solar", "Wind", "Round-the-clock", "Gas", "Printed share", "Share with all renewables", "", "Sources"])
    mix = load("oman_energy_mix.csv")
    for i, x in enumerate(mix):
        q = r + 2 + i
        for c, k in zip("ABCDEF", ("year", "solar_twh", "wind_twh", "rtc_twh", "gas_twh", "printed_share")):
            put(ws, f"{c}{q}", num(x[k]), F_INPUT, "0" if c == "A" else PCT if c == "F" else "0.00")
        put(ws, f"G{q}", f"=SUM(B{q}:D{q})/SUM(B{q}:E{q})", fmt=PCT, fill=FILL_OUT)
        put(ws, f"I{q}", x["source_id"], F_NOTE)
    bk.name("OMN_MIX", f"Plans!$A${r + 2}:$G${r + 1 + len(mix)}")
    r += 3 + len(mix)
    put(ws, f"A{r}", "Oman's 2026 bulk supply tariff, main grid (OMR/MWh)", bold=True)
    bst = load("oman_bst_2026.csv")
    bands = list(dict.fromkeys(x["band"] for x in bst))
    header(ws, r + 1, ["Month", ""] + bands + ["", "Sources"])
    put(ws, f"A{r + 2}", "Hours")
    for c, b in zip("CDEF", bands):
        put(ws, f"{c}{r + 2}", next(x["hours"] for x in bst if x["band"] == b))
    for x in bst:
        q = r + 2 + int(x["month"])
        put(ws, f"A{q}", int(x["month"]), F_INPUT, "0")
        put(ws, f"{'CDEF'[bands.index(x['band'])]}{q}", num(x["omr_per_mwh"]), F_INPUT, "0")
        put(ws, f"H{q}", x["source_id"], F_NOTE)
    bk.name("OMN_BST", f"Plans!$A${r + 1}:$F${r + 14}")
    extents["Plans"] = f"A1:T{r + 14}"

    # Checks -----------------------------------------------------------
    ws = bk.sheet("Checks", "Model checks", "All must be TRUE. The Cover shows the combined result.",
                  widths=[60, 14, 10] + [7] * 36)
    put(ws, "A5", "Parity: cash flows at Najran's implied capex return exactly the hurdle WACC")
    put(ws, "D4", 0, fmt="0")
    for k in range(1, YEARS + 1):
        put(ws, f"{col(4 + k)}4", k, fmt="0")
    put(ws, "D5", "=-IMPL_NAJRAN", fmt=NUM1)
    for k in range(1, YEARS + 1):
        c = col(4 + k)
        put(ws, f"{c}5", f"=IF({c}$4<=PPA_YEARS,(T_NAJRAN/100*E_NAJRAN*(1-DEGR)^({c}$4-1)-OPEX*(1+OPEX_ESC)^({c}$4-1))*(1-TAX_KSA)"
                         f"+TAX_KSA*IF({c}$4<=DEP_YEARS,IMPL_NAJRAN/DEP_YEARS,0),0)", fmt=NUM1)
    put(ws, "B5", f"=IRR(D5:{col(4 + YEARS)}5)", fmt=PCT2)
    checks = [
        (5, "=ABS(B5-WACC_KSA_AWARD)<0.000001"),
        (6, "=ABS(SENS_BASE-INDEX(Engine!$U:$U,MATCH(\"NAJRAN\",Engine!$A:$A,0)))<0.000001"),
        (7, "=ABS(Bridge!H14-IRENA_LCOE)<0.000001"),
        (8, "=ABS(Bridge!H29-Bridge!C9)<0.000001"),
        (9, "=ABS(SUM(Bridge!I14:L29)-(Bridge!H29-Bridge!H14))<0.000001"),
        (10, "=ABS(SUM(Oman!B32:B35)-(Oman!B36-Oman!B31))<0.000001"),
        (11, "=ABS(Oman!B31-KSA_COMMERCIAL)<0.000001"),
        (12, "=ABS(PF_END_BAL)<0.001"),
        (13, "=PF_MIN_DSCR>=DSCR-0.000001"),
        (14, "=PF_GEARING<=GEAR_MAX+0.000001"),
        (15, f'=COUNTIFS(Tracker!$U$5:$U${last_tr},"Y",Tracker!$X$5:$X${last_tr},"")=0'),
        (16, f"=SUMPRODUCT(--ISERROR(Engine!A{e_top}:AB{e_bot}))+SUMPRODUCT(--ISERROR(Engine_CF!A{e_top}:AP{e_bot}))=0"),
        (17, "=ABS(VC_TOTAL-INDEX(Engine!$U:$U,MATCH(\"NAJRAN\",Engine!$A:$A,0)))<0.000001"),
        (18, ("=SUMPRODUCT(--ISERROR(Impact!A4:D36))+SUMPRODUCT(--ISERROR(Value_chain!A4:H60))"
             "+SUMPRODUCT(--ISERROR(Changes!A4:E40))=0")),
        (19, "=ABS(RND7_PARITY-T_NAJRAN)<0.000001"),
    ]
    labels = {6: "Sensitivity base equals Engine required tariff for Najran",
              7: "Bridge start reproduces IRENA's USD 44/MWh", 8: "Bridge end reproduces Najran's real-equivalent tariff",
              9: "Shapley effects sum to the IRENA-to-Najran gap", 10: "Oman bridge effects sum to the KSA-to-Oman gap",
              11: "Oman bridge starts at the KSA hurdle tariff", 12: "PF debt fully repaid by end of tenor",
              13: "PF minimum DSCR respects the covenant", 14: "PF gearing within the cap",
              15: "Every analysed tracker row has a tariff", 16: "No errors on Engine and Engine_CF",
              17: "Value-chain stack sums to Najran's required tariff", 18: "No errors on Impact, Value_chain, Changes",
              19: "Forecast at Najran's yield and return reproduces Najran's tariff"}
    for rr, f in checks:
        if rr != 5:
            put(ws, f"A{rr}", labels[rr])
        put(ws, f"C{rr}", f, fill=FILL_OUT)
    # A20 stays blank: the deck counts checks down to the first blank row in column A.
    put(ws, "A23", "Credit, drivers, roadmap and trade", bold=True)
    c_lad = "Credit!$Q${}:$Q${}"
    more = [
        ("Ladder at Aa3 equals Oman case 4 with free cover, and at Baa3 case 3",
         f"=AND(ABS({aa3}-OMN_CASE4_FREE)<0.000001,ABS({baa3}-OMN_CASE3)<0.000001)"),
        ("Ladder at Baa3 uses Oman's own cost of debt and equity",
         f"=AND(ABS(Credit!$G${baa3_row}-KD_OMN)<0.000001,ABS(Credit!$H${baa3_row}-KE_OMN)<0.000001)"),
        ("Ladder tariff rises at every notch",
         f"=SUMPRODUCT(--({c_lad.format(l_top + 1, l_bot)}<={c_lad.format(l_top, l_bot - 1)}))=0"),
        ("Drivers bridge starts at Najran's awarded tariff", f"=ABS({ksa_bridge['Start']}-T_NAJRAN)<0.000001"),
        ("Oman's drivers bridge ends on today's cost of debt", f"=ABS(Drivers!$G${24 + len(steps)}-KD_OMN)<0.000001"),
        ("Partial Hormuz scenario equals the bridge end", f"=ABS({scen_out['Partial disruption']}-DRV_R8_NOW)<0.000001"),
        ("Trade oil value at base Brent equals Impact",
         "=AND(ABS(TR_OIL_OP_BASE-IMP_OP_VALUE)<0.000001,ABS(TR_OIL_CT_BASE-IMP_CT_VALUE)<0.000001)"),
        ("Every risk has a carrier in each market", f"=COUNTIF(Credit!$N${rk_top}:$N${rk_bot},0)=0"),
        ("Oman peak growth recomputes within 0.1 point of the reported rate", "=ABS(OMN_PEAK_CAGR_CALC-OMN_PEAK_CAGR)<0.001"),
        ("No financial close before award", f'=COUNTIF(Trade!$H${dl_top}:$H${dl_bot},"<0")=0'),
        ("The liquids share falls as the Saudi fleet grows, and oil freed stays under the daylight ceiling",
         "=AND(IMP_OP_AVG_SHARE<LIQ_SHARE,IMP_CT_AVG_SHARE<IMP_OP_AVG_SHARE,IMP_CT_KBD<IMP_POOL)"),
        ("Back-test: Najran's contract return equals the Engine's", "=ABS(BT_NAJ_PPA-IRR_NAJRAN)<0.000001"),
        ("Delivered cost meets gas fuel exactly at the break-even curtailment",
         "=ABS(OMN_CASE3/(1-SYS_BE_GAS3)-OMN_AVOIDED_GAS)<0.000001"),
        ("Supply-chain shares cover Najran's whole cost once", "=ABS(SC_SHARE_SUM-1)<0.000001"),
        ("The simulation was run on today's inputs: its base values equal the live ones",
         f"=SUMPRODUCT(--(ABS(Uncertainty!$C$5:$C${u_bot}-Uncertainty!$J$5:$J${u_bot})>0.00001))=0"),
        ("Every simulated P10 to P90 range lies inside its corners",
         f"=SUMPRODUCT(--(Uncertainty!$D$5:$D${u_bot}<Uncertainty!$G$5:$G${u_bot}))+SUMPRODUCT(--(Uncertainty!$F$5:$F${u_bot}>Uncertainty!$H$5:$H${u_bot}))=0"),
        ("Oman's moves add up to the whole step, in cents and in dollars",
         "=AND(ABS(OMN_MOVES_SUM-(OMN_CASE1-OMN_CASE4))<0.000001,ABS(OMN_MOVES_USDM-OMN_IMP_MOVES_2031)<0.000001)"),
        ("No errors on Forecast and the tabs from Credit onwards",
         "=" + "+".join(f"SUMPRODUCT(--ISERROR({t}!{rng_}))" for t, rng_ in extents.items()) + "=0"),
    ]
    for i, (label, f) in enumerate(more):
        put(ws, f"A{24 + i}", label)
        put(ws, f"C{24 + i}", f, fill=FILL_OUT)
    put(ws, "A21", "All checks pass", bold=True)
    put(ws, "C21", f"=AND(C5:C19,C24:C{23 + len(more)})", fill=FILL_OUT, bold=True)
    bk.name("ALL_CHECKS", "Checks!$C$21")
    put(ws, "A22", "Number of checks")
    put(ws, "C22", f"=COUNTA(C5:C19)+COUNTA(C24:C{23 + len(more)})", fmt="0")
    bk.name("N_CHECKS", "Checks!$C$22")

    # Sources and Log --------------------------------------------------
    ws = bk.sheet("Sources", "Source register", "Accessed dates are when the figure was checked.",
                  widths=[6, 26, 60, 11, 70, 11, 70])
    header(ws, 4, ["ID", "Publisher", "Title", "Date", "URL", "Accessed", "Used for"])
    for i, s in enumerate(sources):
        for j, k in enumerate(["id", "publisher", "title", "date", "url", "accessed", "used_for"], start=1):
            ws.cell(row=5 + i, column=j, value=s[k]).font = F_BASE
    ws = bk.sheet("Log", "Method notes and version log", widths=[110])
    notes = [
        f"Built {date.today().isoformat()} from data/*.csv by src/nrep/build_model.py.",
        "Tariffs are flat nominal USD for the PPA term; the engine treats them as energy-only revenue with no merchant tail.",
        "Yield: PVGIS tracked yield x a factor for each country. Saudi sites use the mean of seven plants' planned output; Omani sites use energy bought in 2025 from Ibri II and Manah II.",
        "Implied capex uses the KSA hurdle WACC for every row, including UAE and Qatar comparators.",
        "Project IRR uses the disclosed cost of that project where published, else the Saudi average for its vintage; rows outside 2021-2025 show blank.",
        "Debt is sculpted on CFADS after unlevered tax to avoid a circular reference; the interest tax shield goes to equity.",
        "No loss carry-forward in the PF model; taxable profit is positive in all base runs.",
        "Bridge uses IRENA's basis (per kWdc, real, pre-tax, no degradation) at both ends; DC/AC ratio converts Saudi inputs.",
        "Oman financing adds the Baa3-Aa3 default spread gap to debt and the country risk premium gap to equity.",
        "Oman's moves are steps between cumulative cases, counted only on solar not yet under PPA. Credit is priced as multilateral cover with a yearly fee on debt and equity.",
        "Credit ladder: equity moves with the default spread gap scaled by Oman's country-risk-to-spread ratio, so the ends match Saudi and Omani financing.",
        "Two dated financing sets. Award-date (December 2025 swap) judges bids already made: Engine, PF_Model, Sensitivity, Bridge, Value_chain. Priced today (December 2026 swap) prices Oman and the next tenders: Oman, Credit, Drivers.",
        "Drivers: Najran's bid return is held, then modules, freight, the long rate and site energy move from October 2025 to December 2026 one at a time.",
    ]
    for i, n in enumerate(notes):
        put(ws, f"A{3 + i}", n)

    # Cover ------------------------------------------------------------
    ws = cover
    put(ws, "B3", "Case question", bold=True)
    put(ws, "D3", "A Gulf utility (Oman's Nama PWP) wants to know whether Saudi Arabia's record solar tariffs are "
                  "replicable in its market. What drives a ~1.1 USc/kWh bid, and how sensitive is it to capital cost, "
                  "capacity factor and financing?")
    ws["D3"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[3].height = 54
    put(ws, "B5", "Headline outputs", bold=True)
    key = [
        ("Najran awarded tariff (USc/kWh)", "=T_NAJRAN", CENTS),
        ("Najran real-equivalent tariff (USc/kWh)", "=REAL_NAJRAN", CENTS),
        ("Hurdle WACC, KSA, at Najran's award (nominal, after tax)", "=WACC_KSA_AWARD", PCT2),
        ("Capex Najran's tariff supports at the hurdle (USD/kWac)", "=IMPL_NAJRAN", USD0),
        ("Disclosed Saudi capex, 2025 PPAs (USD/kWac)", "=CX_DISCLOSED_2025", USD0),
        ("Najran project IRR at the 2025 disclosed cost", "=IRR_NAJRAN", PCT2),
        ("Equity IRR, project selected on PF_Model", "=PF_EQ_IRR", PCT2),
        ("IRENA global average LCOE 2025 (USD/MWh)", "=IRENA_LCOE", NUM1),
        ("Oman tariff at Oman hurdle returns (USc/kWh)", "=OMN_COMMERCIAL", CENTS),
        ("Oman avoided fuel cost, regulated gas (USc/kWh)", "=OMN_AVOIDED_GAS", CENTS),
        ("Oman avoided fuel cost, LNG netback (USc/kWh)", "=OMN_AVOIDED_LNG", CENTS),
        ("Oil displaced by installed Saudi solar (crude and fuel oil, kb/d)", "=IMP_OP_KBD", NUM0),
        ("Value of that oil vs tariff paid (x)", "=IMP_OP_RATIO", "0.0x"),
        ("Najran cost before financing and tax (USc/kWh)", "=VC_PRE_FIN", CENTS),
        ("Oman gas price at which solar matches gas, case 1 (USD/MMBtu)", "=OMN_BE_GAS1", "0.00"),
        ("Round 7 forecast made 19 November 2026, MW-weighted (USc/kWh)", "=RND7_MID_AVG", CENTS),
        ("Oman with GW-scale tenders and 25-yr PPAs (USc/kWh)", "=OMN_CASE3", CENTS),
        ("The same with credit cover, net of its fee (USc/kWh)", "=OMN_CASE4", CENTS),
        ("Share of simulated cases where Oman today beats gas fuel", "=INDEX(UNC_MARGIN1,1,7)", PCT),
        ("Share where Oman with scale and tenor beats gas fuel", "=INDEX(UNC_MARGIN3,1,7)", PCT),
        ("The same if large plants save nothing on O&M", "=INDEX(UNC_MARGIN3_OM,1,7)", PCT),
        ("Ibri II implied revenue, 2025 (USc/kWh, not a contract tariff)", "=BT_REV_C", CENTS),
        ("Ibri II return: 15-year contract, unlevered after tax", "=BT_IRR_PPA", PCT2),
        ("Ibri II return if it runs 30 years", "=BT_IRR_LIFE", PCT2),
        ("All model checks pass", "=ALL_CHECKS", None),
    ]
    for i, (label, f, fmt) in enumerate(key):
        put(ws, f"B{6 + i}", label)
        put(ws, f"C{6 + i}", f, F_LINK, fmt, FILL_OUT)
    r = 6 + len(key) + 1
    put(ws, f"B{r}", "Colour code", bold=True)
    put(ws, f"B{r + 1}", "Blue text: input or reported data", F_INPUT)
    put(ws, f"B{r + 2}", "Green text: link from another tab", F_LINK)
    put(ws, f"B{r + 3}", "Black text: calculation")
    put(ws, f"B{r + 4}", "Yellow fill: assumption without a direct source", fill=FILL_KEY)
    put(ws, f"B{r + 5}", "Green fill: key output", fill=FILL_OUT)
    r += 7
    put(ws, f"B{r}", "Tabs", bold=True)
    guide = [("Inputs", "Every assumption with low/high range, type and source"),
             ("Tracker", "Awarded tariffs, Saudi and GCC"), ("Yield", "PVGIS site yields and the Saudi and Omani calibration"),
             ("Capex", "Disclosed costs, bottom-up build, football field"),
             ("Engine", "What each tariff implies: capex at hurdle, IRR at disclosed cost, real equivalent"),
             ("Engine_CF", "Cash flows behind the Engine IRRs"), ("PF_Model", "Levered single-asset model"),
             ("Sensitivity", "Tornado and capex x WACC grid for Najran"),
             ("Bridge", "IRENA global average to Najran, Shapley attribution"),
             ("Oman", "Replicability bridge, Oman tariff cases and moves, avoided cost"),
             ("Impact", "Oil displaced and its value; Oman gas saved"),
             ("Value_chain", "Najran cost stack, what has to be true, timelines"),
             ("Changes", "Rates, costs, delivery gap, storage"), ("Checks", "Integrity checks"),
             ("Sources", "Source register"), ("Log", "Method notes"),
             ("Forecast", "Dated forecasts and scorecard: Round 7 (frozen), Round 8, Sinaw and Al Kamil II"),
             ("Credit", "Who carries each risk, ratings, and Oman case 3 at every rating notch"),
             ("Drivers", "Najran and Oman case 3 re-priced for modules, war risk, rates and sun; Hormuz cases"),
             ("Roadmap", "Dated tender, regulation, credit, grid, storage and trade events; Oman grid metrics"),
             ("Backtest", "Ibri II's implied price and return against the model and Najran; Round 6 predicted from Round 5"),
             ("Supply_chain", "Twelve steps from polysilicon to grid: plants, owners, GW a year, status and share of Najran's cost"),
             ("System", "Delivered cost against curtailment, beside gas, spot and industrial gas; solar with storage"),
             ("Uncertainty", "P10 to P90 for the headlines, their corners, an Oman tornado and gas-parity capex"),
             ("Plans", "Saudi and Omani targets against delivery, Oman's energy mix to 2032 and its 2026 bulk supply tariff"),
             ("Trade", "Deal terms, fuel freed at three oil prices, Nama PWP's cost, hydrogen, the link, routes")]
    for i, (tab, desc) in enumerate(guide):
        c = ws.cell(row=r + 1 + i, column=2, value=tab)
        c.hyperlink = f"#'{tab}'!A1"
        c.font = Font(name=ARIAL, size=10, color="1F4E79", underline="single")
        put(ws, f"D{r + 1 + i}", desc)

    for s in wb.worksheets:
        s.sheet_properties.tabColor = "1F2A36" if s.title in ("Cover", "Checks") else None
    wb.calculation.fullCalcOnLoad = True
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return out


if __name__ == "__main__":
    print(build())
