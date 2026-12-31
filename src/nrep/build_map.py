"""Two pictures from the recalculated workbook: the resource map with projects on top, and the IRENA-to-Najran bridge."""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.font_manager import fontManager
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "docs" / "map.png"
BRIDGE = ROOT / "docs" / "waterfall.png"
MODEL = ROOT / "model" / "NREP_Tariff_LCOE_Model.xlsx"
FONT = "Liberation Sans" if "Liberation Sans" in {f.name for f in fontManager.ttflist} else "Arial"  # same widths; Linux, Windows
INK, TEXT2, GRID = "#1F2A36", "#52514E", "#D9DEE3"
COLORS = {"SPPC": "#C2780B", "PIF": "#3A5FA8", "IPP tender": "#1A9A8A"}
LABELS = {"NAJRAN": "Najran", "SHUAIBAH1": "Shuaibah 1", "SAKAKA": "Sakaka", "SADAWI": "Al Sadawi",
          "BISHA": "Bisha", "SAMTAH": "Samtah", "IBRI3": "Ibri II and III", "MANAH1": "Manah I and II", "AL_KAMIL1": "Al Kamil I"}


def rows(name):
    return list(csv.DictReader((DATA / name).read_text().splitlines()))


def ring_paths(geom):
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return [MPath(p[0]) for p in polys]


def pad(points, step=0.5, reach=1.6):
    """Nearest-value cells just outside the sampled grid, so contours reach the borders (the fill is clipped to land)."""
    out = list(points)
    for i in range(int(28 / step)):
        for j in range(int(20 / step)):
            x, y = 33 + i * step, 14 + j * step
            d, z = min(((x - px) ** 2 + (y - py) ** 2, pz) for px, py, pz in points)
            if 0.75**2 < d <= reach**2:  # interior cells are all within 0.71 of a sample
                out.append((x, y, z))
    return out


def render(out=OUT, model=MODEL):
    plt.rcParams["font.family"] = FONT
    borders = json.loads((DATA / "raw" / "borders_mena.geojson").read_text())["features"]
    grid = rows("yield_grid.csv")
    tariffs = {r[0]: r[9] for r in load_workbook(model, data_only=True)["Engine"].iter_rows(min_row=5, values_only=True)
               if r[0]}

    fig, ax = plt.subplots(figsize=(7.6, 5.4), dpi=220)
    ax.set_xlim(34, 60.5)
    ax.set_ylim(15.5, 33)
    ax.set_aspect(1 / 0.93)  # rough cos(latitude) correction around 22N
    ax.axis("off")
    for f in borders:
        for p in ring_paths(f["geometry"]):
            ax.add_patch(PathPatch(p, facecolor="#F4F5F7", edgecolor="#C9CED4", lw=0.4, zorder=1))

    cmap = LinearSegmentedColormap.from_list("sun", ["#FFF4DC", "#F2C46E", "#C2780B"])
    xs, ys, zs = zip(*pad([(float(g["lon"]), float(g["lat"]), float(g["yield_kwh_kwp_yr"])) for g in grid]))
    levels = [2100 + 100 * k for k in range(8)]
    fill = ax.tricontourf(xs, ys, zs, levels=levels, cmap=cmap, zorder=2, extend="both")
    clip = [p for f in borders if f["properties"]["iso"] in ("SAU", "OMN") for p in ring_paths(f["geometry"])]
    verts, codes = [], []
    for p in clip:
        verts += list(p.vertices)
        codes += [MPath.MOVETO] + [MPath.LINETO] * (len(p.vertices) - 2) + [MPath.CLOSEPOLY]
    clip_patch = PathPatch(MPath(verts, codes), facecolor="none", edgecolor=INK, lw=0.6, zorder=3)
    ax.add_patch(clip_patch)
    fill.set_clip_path(clip_patch)

    for t in sorted(rows("tracker.csv"), key=lambda t: -float(t["mw_ac"])):  # small plants on top of large ones
        if not t["lat"] or t["tech"] not in ("PV", "PV+BESS") or t["country"] not in ("KSA", "Oman"):
            continue
        x, y, mw = float(t["lon"]), float(t["lat"]), float(t["mw_ac"])
        if t["status"] in ("bidding", "qualified"):  # Rounds 7 and 8: no award yet
            ax.scatter(x, y, s=mw / 9, facecolor="none", edgecolor=COLORS[t["track"]], lw=1.4, zorder=5)
            continue
        ax.scatter(x, y, s=mw / 9, color=COLORS[t["track"]], edgecolor="white", lw=0.8, alpha=0.9, zorder=5)
        if t["id"] in LABELS:
            tag = f"{LABELS[t['id']]}"
            if isinstance(tariffs.get(t["id"]), float):
                tag += f": {tariffs[t['id']]:.2f}¢"
            r = (mw / 9) ** 0.5 / 2  # marker radius in points
            ax.annotate(tag, (x, y), xytext=(r + 3, {"IBRI3": 7, "AL_KAMIL1": -9}.get(t["id"], 2)), textcoords="offset points", fontsize=7.5, color=INK, zorder=6,
                        path_effects=[pe.withStroke(linewidth=2.5, foreground="white")])

    for text_, x, y in (("Red Sea", 35.3, 24.3), ("Arabian Gulf", 51.2, 27.6), ("Strait of Hormuz", 55.2, 27.0)):
        ax.text(x, y, text_, fontsize=7, color=TEXT2, style="italic", zorder=6)
    cbar = fig.colorbar(fill, ax=ax, orientation="horizontal", fraction=0.04, pad=0.02, shrink=0.55)
    cbar.set_label("Tracked PV yield, kWh/kWp per year (PVGIS 5.3)", fontsize=8, color=TEXT2)
    cbar.ax.tick_params(labelsize=7, colors=TEXT2)
    cbar.outline.set_visible(False)
    for label, c in (("SPPC tender", COLORS["SPPC"]), ("PIF bilateral", COLORS["PIF"]), ("Oman (Nama PWP)", COLORS["IPP tender"])):
        ax.scatter([], [], s=60, color=c, edgecolor="white", label=label)
    ax.scatter([], [], s=60, facecolor="none", edgecolor=COLORS["SPPC"], lw=1.4, label="Rounds 7 and 8, no award")
    for mw in (500, 2000):
        ax.scatter([], [], s=mw / 9, facecolor="none", edgecolor=TEXT2, label=f"{mw:,} MW")
    ax.legend(loc="lower left", fontsize=7.5, frameon=False, labelspacing=0.8, borderpad=0.2)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def bridge(out=BRIDGE, model=MODEL):
    """The Bridge tab's waterfall, largest step first, as the deck draws it."""
    plt.rcParams["font.family"] = FONT
    v = {r[0].value: r[1].value for r in load_workbook(model, data_only=True)["Bridge"]["A33:B40"]}
    start, real, tariff = v["IRENA global average 2025"], v["Najran, real equivalent"], v["Najran awarded tariff"]
    names = {"Energy yield": "Energy yield", "Return accepted (and life)": "Return\naccepted", "Capex": "Capex", "O&M": "O&M"}
    bars, run = [("IRENA global\naverage 2025", 0, start, INK, f"{start:.1f}")], start
    for k in sorted(names, key=v.get):
        bars.append((names[k], run + v[k], run, COLORS["SPPC"], f"\N{MINUS SIGN}{-v[k]:.1f}"))
        run += v[k]
    bars += [("Najran, real\nequivalent", 0, real, INK, f"{real:.1f}"), ("Flat nominal\nbasis", real, tariff, "#A3ACB5", f"+{tariff - real:.1f}"),
             ("Najran awarded\ntariff", 0, tariff, INK, f"{tariff:.1f}")]
    fig, ax = plt.subplots(figsize=(9.6, 4.6), dpi=150)
    for i, (_, lo, hi, c, s) in enumerate(bars):
        ax.bar(i, hi - lo, bottom=lo, color=c, width=0.68, zorder=2)
        ax.text(i, hi + 0.6, s, ha="center", va="bottom", fontsize=11, color=INK, fontweight="bold" if c == INK else "normal",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2}, zorder=1)
    ax.set_xticks(range(len(bars)), [b[0] for b in bars], fontsize=9.5, color=INK)
    ax.set_ylim(0, start * 1.1)
    ax.tick_params(length=0, colors=TEXT2, labelsize=9.5)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.spines[:].set_visible(False)
    ax.set_title("From IRENA's global average to Najran's tariff, USD/MWh", loc="left", fontsize=12.5, fontweight="bold", color=INK, pad=12)
    fig.tight_layout()
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


if __name__ == "__main__":
    print(render())
    print(bridge())
