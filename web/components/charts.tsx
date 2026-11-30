"use client";

import { Plot } from "@/lib/plot";
import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";

// Colours live only in globals.css :root; each chart reads them when it draws.
const TOKENS = {
  ink: "ink", ink2: "ink-2", paper: "paper", rule: "rule", amber: "amber", blue: "blue", teal: "teal", grey: "grey", sun1: "sun-1",
  oil1: "oil-1", oil3: "oil-3",
} as const;
export type Palette = Record<keyof typeof TOKENS, string>;
const palette = (): Palette => {
  const s = getComputedStyle(document.documentElement);
  return Object.fromEntries(Object.entries(TOKENS).map(([k, v]) => [k, s.getPropertyValue(`--${v}`).trim()])) as Palette;
};
export const style = { fontFamily: "var(--sans)", fontSize: "13px", color: "var(--ink-2)", background: "transparent", overflow: "visible" };
export const track = (C: Palette, t: string, country = "KSA") => (country === "Oman" ? C.teal : t === "SPPC" ? C.amber : t === "PIF" ? C.blue : C.grey);

// The map needs WebGL and the window, so it never renders on the server.
export const GulfMap = dynamic(() => import("./GulfMap"), { ssr: false, loading: () => <div className="map-canvas" aria-busy="true" /> });

/** Draws a Plot figure into a div and redraws it when the div's width changes. */
export function Chart({ render, minHeight = 240 }: { render: (width: number, C: Palette) => Element; minHeight?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    let last = 0;
    const draw = () => {
      const w = Math.round(el.clientWidth);
      if (w < 200 || w === last) return; // ponytail: a container this narrow (a collapsed pane) gets no chart; margins alone exceed it
      last = w;
      el.replaceChildren(render(w, palette()));
    };
    draw();
    const ro = new ResizeObserver(draw);
    ro.observe(el);
    return () => ro.disconnect();
  }, [render]);
  return <div className="chart" ref={ref} style={{ minHeight }} />;
}

export const narrow = (w: number) => w < 640;
/** "2026-09" or "2026-09-16" as a UTC date. */
export const day = (s: string) => new Date(`${`${s}-01`.slice(0, 10)}T00:00:00Z`);
export const monthOf = (d: Date) => d.toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });

// Exhibit 1 -------------------------------------------------------------------------------------------
type Award = { id: string; project: string; country: string; track: string; date: string; t: number; mw: number; tariff: number };
export function HistoryChart({ points, irena, irenaKsa }: { points: Award[]; irena: number; irenaKsa: number }) {
  const show = new Set(["NAJRAN", "SHUAIBAH1", "SAKAKA"]);
  const late = Math.max(...points.map((d) => d.t)) - 1;
  return (
    <Chart
      render={(w, C) =>
        Plot.plot({
          width: w, height: narrow(w) ? 320 : 380, marginLeft: 40, marginRight: narrow(w) ? 12 : 150, style,
          x: { label: null, tickFormat: "d", ticks: 5, inset: 14 },
          y: { label: "US¢/kWh", grid: true, ticks: 5, zero: true, nice: true, tickFormat: (d: number) => d.toFixed(1) },
          marks: [
            Plot.ruleY([irena, irenaKsa], { stroke: C.grey, strokeDasharray: "4,3" }),
            ...([[irena, "IRENA global", -7], [irenaKsa, "IRENA Saudi", 7]] as const).map(([v, name, dy]) =>
              Plot.text([v], { y: (d: number) => d, frameAnchor: "right", dx: 6, dy, textAnchor: "start", fill: C.ink2, text: (d: number) => `${name} ${d.toFixed(1)}¢`, filter: () => !narrow(w) }),
            ),
            Plot.dot(points, {
              x: "t", y: "tariff", r: 5.5, fill: (d: Award) => track(C, d.track, d.country), stroke: C.paper, strokeWidth: 1.5,
              channels: { Project: "project", Awarded: "date", "US¢/kWh": "tariff", MWac: "mw" },
              tip: { format: { x: false, y: false, fill: false, Project: true, Awarded: true, "US¢/kWh": (v: number) => v.toFixed(3), MWac: true } },
            }),
            // On phones the right margin is too thin for a label right of a late dot, so those sit below-left instead
            ...[false, true].map((flip) =>
              Plot.text(points.filter((d) => show.has(d.id) && flip === (narrow(w) && d.t > late)), {
                x: "t", y: "tariff", text: (d: Award) => `${d.project} ${d.tariff.toFixed(2)}¢`,
                dx: flip ? 0 : 9, dy: flip ? 20 : 0, textAnchor: flip ? "end" : "start",
                fill: C.ink, stroke: C.paper, strokeWidth: 3,
              }),
            ),
          ],
        })
      }
    />
  );
}

// Exhibit 9 -------------------------------------------------------------------------------------------
type Bar = { fleet: string; series: string; value: number };
export function ImpactChart({ bars, series }: { bars: Bar[]; series: string[] }) {
  return (
    <Chart
      render={(w, C) =>
        Plot.plot({
          width: w, height: 340, marginLeft: 44, marginBottom: narrow(w) ? 48 : 36, style,
          fx: { label: null, padding: 0.14, domain: [...new Set(bars.map((b) => b.fleet))], axis: null },
          x: { axis: null, domain: series, padding: 0.12 },
          y: { label: null, grid: true, ticks: 5, nice: true },
          // Tariffs in grey; oil value on one light-to-dark ramp as Brent rises
          color: { domain: series, range: [C.grey, C.oil1, C.amber, C.oil3] },
          marks: [
            Plot.barY(bars, { fx: "fleet", x: "series", y: "value", fill: "series", rx: 2, tip: { format: { fx: true, x: false, y: (v: number) => `$${v.toFixed(1)}bn`, fill: true } } }),
            Plot.text(bars, { fx: "fleet", x: "series", y: "value", text: (d: Bar) => (narrow(w) ? d.value.toFixed(1) : `$${d.value.toFixed(1)}bn`), dy: -8, fill: C.ink }),
            Plot.ruleY([0], { stroke: C.ink }),
            Plot.axisFx({ lineWidth: narrow(w) ? 11 : 30, tickSize: 0, fill: C.ink, fontSize: 13, label: null }),
          ],
        })
      }
    />
  );
}

// Exhibit 3 -------------------------------------------------------------------------------------------
type Step = { name: string; x1: number; x2: number; kind: "part" | "total" | "hurdle" | "bid" };
export function ValueChainChart({ steps }: { steps: Step[] }) {
  return (
    <Chart
      render={(w, C) =>
        Plot.plot({
          width: w, height: 40 * steps.length + 40, marginLeft: narrow(w) ? 150 : 270, marginRight: 40, style,
          x: { label: null, grid: true, nice: true, ticks: narrow(w) ? 4 : 9, tickFormat: (d: number) => `${d.toFixed(1)}¢` },
          y: { domain: steps.map((s) => s.name), label: null, axis: null },
          marks: [
            Plot.axisY({ tickSize: 0, lineWidth: narrow(w) ? 11 : 24, fill: C.ink, fontSize: 13 }),
            Plot.barX(steps, {
              y: "name", x1: "x1", x2: "x2", fill: (d: Step) => ({ part: C.grey, total: C.ink, hurdle: C.sun1, bid: C.amber })[d.kind], insetTop: 4, insetBottom: 4,
              channels: { Value: (d: Step) => d.x2 - d.x1 },
              tip: { format: { x1: false, x2: false, y: true, fill: false, Value: (v: number) => `${v.toFixed(3)}¢` } },
            }),
            Plot.text(steps, {
              y: "name", x: "x2", text: (d: Step) => (d.x2 - d.x1).toFixed(2), dx: 6, textAnchor: "start", fill: C.ink,
            }),
          ],
        })
      }
    />
  );
}

// Exhibit 4 -------------------------------------------------------------------------------------------
type Pt = { life: string; wacc: number; capex: number };
export function WhtbtChart({ points, disclosed, hurdle }: { points: Pt[]; disclosed: number; hurdle: number }) {
  const lives = [...new Set(points.map((p) => p.life))];
  const first = lives.map((l) => points.find((p) => p.life === l)!);
  const atHurdle = points.find((p) => p.life === lives[0] && Math.abs(p.wacc - hurdle) < 1e-9)!;
  return (
    <Chart
      render={(w, C) =>
        Plot.plot({
          width: w, height: 390, marginLeft: 48, marginRight: 20, marginBottom: 48, style,
          // Domains come from the points; the left inset leaves room for the life labels
          x: { label: "After-tax cost of capital (WACC)", labelAnchor: "center", labelOffset: 40, labelArrow: "none", tickFormat: (d: number) => `${(d * 100).toFixed(0)}%`, ticks: 5, insetLeft: narrow(w) ? 12 : 118, insetRight: 12 },
          y: { label: "Capex the bid supports, USD/kWac", grid: true, nice: true, inset: 8 },
          color: { domain: lives, range: [C.grey, C.blue, C.amber] },
          marks: [
            Plot.ruleY([disclosed], { stroke: C.ink, strokeDasharray: "5,4" }),
            Plot.text([disclosed], { y: (d: number) => d, frameAnchor: "right", dy: -8, textAnchor: "end", fill: C.ink, text: (d: number) => `Disclosed cost: USD ${d}` }),
            Plot.line(points, { x: "wacc", y: "capex", stroke: "life", strokeWidth: 2 }),
            Plot.dot(points, {
              x: "wacc", y: "capex", fill: "life", r: 4.5, stroke: C.paper, strokeWidth: 1.5,
              tip: { format: { x: (v: number) => `${(v * 100).toFixed(1)}%`, y: (v: number) => `USD ${v.toFixed(0)}/kWac`, fill: true } },
            }),
            Plot.text(first, { x: "wacc", y: "capex", text: (d: Pt) => `${d.life}: ${d.capex.toFixed(0)}`, dx: -9, textAnchor: "end", fill: C.ink, filter: () => !narrow(w) }),
            Plot.text([atHurdle], { x: "wacc", y: "capex", text: (d: Pt) => `Hurdle ${(d.wacc * 100).toFixed(1)}%: ${d.capex.toFixed(0)}`, dy: 16, fill: C.ink, fontWeight: 600 }),
          ],
        })
      }
    />
  );
}

// Exhibit 5 -------------------------------------------------------------------------------------------
type Wf = { name: string; y1: number; y2: number; kind: "end" | "step" | "basis"; label: string };
export function BridgeChart({ steps }: { steps: Wf[] }) {
  return (
    <Chart
      render={(w, C) =>
        Plot.plot({
          width: w, height: narrow(w) ? 430 : 410, marginLeft: narrow(w) ? 64 : 44, marginBottom: narrow(w) ? 100 : 64, style,
          x: { domain: steps.map((s) => s.name), label: null, padding: 0.25 },
          y: { label: "USD/MWh (real)", grid: true, nice: true },
          marks: [
            narrow(w)
              ? Plot.axisX({ tickRotate: -45, tickSize: 0, fill: C.ink, textAnchor: "end" })
              : Plot.axisX({ lineWidth: w < 900 ? 6 : 9, tickSize: 0, fill: C.ink }),
            Plot.barY(steps, {
              x: "name", y1: "y1", y2: "y2", fill: (d: Wf) => ({ end: C.ink, step: C.amber, basis: C.grey })[d.kind], rx: 2,
              channels: { Effect: "label" }, tip: { format: { x: true, y1: false, y2: false, fill: false, Effect: true } },
            }),
            Plot.text(steps, { x: "name", y: (d: Wf) => Math.max(d.y1, d.y2), text: "label", dy: -8, fill: C.ink }),
            Plot.ruleY([0], { stroke: C.ink }),
          ],
        })
      }
    />
  );
}

// Exhibit 6 -------------------------------------------------------------------------------------------
type Range = { name: string; low: number; mid?: number; high: number; kind: "site" | "actual" };
export function RangeChart({ rows }: { rows: Range[] }) {
  return (
    <Chart
      render={(w, C) =>
        Plot.plot({
          width: w, height: 56 * rows.length + 40, marginLeft: narrow(w) ? 120 : 200, marginRight: narrow(w) ? 20 : 180, style,
          x: { label: null, grid: true, nice: true, inset: 8, ticks: narrow(w) ? 3 : 5, tickFormat: (d: number) => `${d.toFixed(1)}¢` },
          y: { domain: rows.map((r) => r.name), label: null, axis: null },
          marks: [
            Plot.axisY({ tickSize: 0, lineWidth: narrow(w) ? 9 : 16, fill: C.ink, fontSize: 13 }),
            Plot.barX(rows, {
              y: "name", x1: "low", x2: "high", fill: (d: Range) => (d.kind === "site" ? C.sun1 : C.grey), insetTop: 10, insetBottom: 10, rx: 2,
              tip: { format: { y: true, x1: (v: number) => `${v.toFixed(3)}¢`, x2: (v: number) => `${v.toFixed(3)}¢`, fill: false } },
            }),
            Plot.tickX(rows.filter((r) => r.mid !== undefined), { y: "name", x: "mid", stroke: C.ink, strokeWidth: 2.5, insetTop: 6, insetBottom: 6 }),
            Plot.text(rows, {
              y: "name", x: "high", dx: 8, textAnchor: "start", fill: C.ink,
              text: (d: Range) => (d.mid !== undefined ? `${d.low.toFixed(2)}-${d.high.toFixed(2)}, mid ${d.mid.toFixed(2)}` : `${d.low.toFixed(2)}-${d.high.toFixed(2)} actual`),
              filter: () => !narrow(w),
            }),
          ],
        })
      }
    />
  );
}

// Horizontal bars from zero: Oman cases, Hormuz scenarios, Nama's cost, crude flows --------------------
// kind picks the hue: Oman teal, Saudi amber, a reference in dark ink, context in grey
type HBar = { name: string; value: number; kind: "oman" | "ksa" | "ref" | "gas" };
export function HBarChart({ rows, unit = "¢", digits = 2, labelWidth = 280 }: { rows: HBar[]; unit?: string; digits?: number; labelWidth?: number }) {
  return (
    <Chart
      minHeight={44 * rows.length + 40}
      render={(w, C) =>
        Plot.plot({
          width: w, height: 44 * rows.length + 40, marginLeft: narrow(w) ? 130 : labelWidth, marginRight: unit.length > 1 ? 80 : 50, style,
          x: { label: unit.length > 1 ? unit.trim() : null, grid: true, nice: true, ticks: narrow(w) ? 3 : 6, tickFormat: (d: number) => (unit.length > 1 ? `${d}` : `${d}${unit}`) },
          y: { domain: rows.map((r) => r.name), label: null, axis: null },
          marks: [
            Plot.axisY({ tickSize: 0, lineWidth: narrow(w) ? 10 : labelWidth / 11, fill: C.ink, fontSize: 13 }),
            Plot.barX(rows, {
              y: "name", x: "value", fill: (d: HBar) => ({ oman: C.teal, ksa: C.amber, ref: C.ink2, gas: C.grey })[d.kind], insetTop: 8, insetBottom: 8, rx: 2,
              tip: { format: { y: true, x: (v: number) => `${v.toFixed(digits + 1)}${unit}`, fill: false } },
            }),
            Plot.text(rows, { y: "name", x: "value", text: (d: HBar) => `${d.value.toFixed(digits)}${unit}`, dx: 6, textAnchor: "start", fill: C.ink }),
            Plot.ruleX([0], { stroke: C.ink }),
          ],
        })
      }
    />
  );
}

// Najran to a bid priced today, and Oman's case: floating steps between two end markers ----------------
// Both bridges share one x span so equal steps read as equal lengths side by side
type BStep = { step: string; value: number; delta: number | null };
export function StepBridge({ steps, start, end, span, kind }: { steps: BStep[]; start: string; end: string; span: number; kind: "ksa" | "oman" }) {
  const v0 = steps[0].value;
  const last = steps[steps.length - 1].value;
  const rows = [
    { name: start, x1: v0, x2: v0, end: true, label: `${v0.toFixed(3)}¢` },
    ...steps.slice(1).map((s, i) => ({ name: s.step, x1: steps[i].value, x2: s.value, end: false, label: `+${(s.delta ?? 0).toFixed(3)}` })),
    { name: end, x1: last, x2: last, end: true, label: `${last.toFixed(3)}¢` },
  ];
  type Row = (typeof rows)[number];
  const links = rows.slice(0, -1).map((r, i) => ({ x: r.x2, a: r.name, b: rows[i + 1].name }));
  return (
    <Chart
      render={(w, C) =>
        Plot.plot({
          width: w, height: 46 * rows.length + 44, marginLeft: narrow(w) ? 118 : 150, marginRight: 64, style,
          x: { label: "US¢/kWh", domain: [v0 - span * 0.06, v0 + span * 1.06], grid: true, ticks: narrow(w) ? 3 : 5, tickFormat: (d: number) => d.toFixed(2) },
          y: { domain: rows.map((r) => r.name), label: null, axis: null },
          marks: [
            Plot.axisY({ tickSize: 0, lineWidth: narrow(w) ? 9 : 12, fill: C.ink, fontSize: 13 }),
            // Dotted leaders carry each level down to the next row
            Plot.link(links, { x1: "x", x2: "x", y1: "a", y2: "b", stroke: C.ink2, strokeDasharray: "2,3" }),
            Plot.barX(rows.filter((r) => !r.end), {
              y: "name", x1: "x1", x2: "x2", fill: kind === "ksa" ? C.amber : C.teal, insetTop: 10, insetBottom: 10,
              channels: { Adds: "label" }, tip: { format: { y: true, x1: false, x2: (v: number) => `${v.toFixed(3)}¢`, fill: false, Adds: true } },
            }),
            Plot.dot(rows.filter((r) => r.end), { y: "name", x: "x2", r: 6, fill: C.ink, stroke: C.paper, strokeWidth: 2 }),
            ...[true, false].map((e) => Plot.text(rows.filter((r: Row) => r.end === e), { y: "name", x: "x2", text: "label", dx: 10, textAnchor: "start", fill: C.ink, fontWeight: e ? 650 : 400 })),
          ],
        })
      }
    />
  );
}

// Credit ladder: the same Oman tender re-priced at each rating ------------------------------------------
type Rung = { rating: string; tariff: number; who: string; side: "ksa" | "oman" | "" };
export function LadderChart({ rungs }: { rungs: Rung[] }) {
  return (
    <Chart
      render={(w, C) =>
        Plot.plot({
          width: w, height: 340, marginLeft: 48, marginRight: 24, marginTop: 48, marginBottom: 48, style,
          x: { type: "point", domain: rungs.map((r) => r.rating), label: "Moody's rating behind the buyer", labelAnchor: "center", labelArrow: "none", labelOffset: 40, padding: 0.3 },
          y: { label: "US¢/kWh", grid: true, nice: true, ticks: 5, tickFormat: (d: number) => d.toFixed(2) },
          marks: [
            Plot.line(rungs, { x: "rating", y: "tariff", stroke: C.grey, strokeWidth: 2 }),
            Plot.dot(rungs.filter((r) => !r.side), { x: "rating", y: "tariff", r: 4.5, fill: C.ink2, stroke: C.paper, strokeWidth: 2 }),
            Plot.dot(rungs.filter((r) => r.side), { x: "rating", y: "tariff", r: 7.5, fill: (d: Rung) => (d.side === "ksa" ? C.amber : C.teal), stroke: C.paper, strokeWidth: 2 }),
            Plot.tip(rungs, Plot.pointerX({ x: "rating", y: "tariff", title: (d: Rung) => `${d.rating}${d.who ? `: ${d.who}` : ""}\n${d.tariff.toFixed(3)}¢ a kWh` })),
            // Saudi Arabia sits at the left end, so its label runs right; Oman's runs left
            ...(["ksa", "oman"] as const).map((side) => Plot.text(rungs.filter((r) => r.side === side), {
              x: "rating", y: "tariff", text: (d: Rung) => `${d.who}\n${d.tariff.toFixed(3)}¢`, lineAnchor: "bottom", dy: -14,
              textAnchor: side === "ksa" ? "start" : "end", dx: side === "ksa" ? -6 : 6,
              fill: C.ink, fontWeight: 600, stroke: C.paper, strokeWidth: 3,
            })),
          ],
        })
      }
    />
  );
}

// Roadmap: one row per stream, filled dots done, hollow dots planned, a rule at today ------------------
type Ev = { id: string; date: string; country: string; stream: string; text: string; label: string; planned: boolean };
export function RoadmapChart({ events, streams, today }: { events: Ev[]; streams: string[]; today: string }) {
  const pts = events.map((e) => ({ ...e, t: day(e.date) }));
  type Pt = (typeof pts)[number];
  const t0 = day(today);
  return (
    <Chart
      minHeight={streams.length * 66 + 48}
      render={(w, C) => {
        const col = (c: string) => (c === "KSA" ? C.amber : c === "Oman" ? C.teal : C.ink2);
        // Same transform for dots and labels, so each label lands beside its own dot
        const dodge = (o: object) => Plot.dodgeY("middle", { x: "t", fy: "stream", r: 5.5, padding: 1.5, ...o });
        // Label a dot only if the next dot to its right in the same row leaves room; later events win.
        // ponytail: width is estimated at 6.6px a character; a measured layout would need a second render pass
        const [ml, mr] = [narrow(w) ? 78 : 92, narrow(w) ? 16 : 40];
        const ts = [...pts.map((p) => +p.t), +t0];
        const [lo, hi] = [Math.min(...ts), Math.max(...ts)];
        const px = (t: Date) => ((+t - lo) / (hi - lo)) * (w - ml - mr - 20);
        const keep = new Set<string>();
        for (const s of streams) {
          let edge = Infinity;
          for (const p of pts.filter((q) => q.stream === s).sort((a, b) => +b.t - +a.t)) {
            if (p.label && px(p.t) + 10 + p.label.length * 6.6 < edge) keep.add(p.id);
            edge = Math.min(edge, px(p.t) - 8);
          }
        }
        return Plot.plot({
          width: w, height: streams.length * (narrow(w) ? 74 : 66) + 48, marginLeft: ml, marginRight: mr, marginTop: 30, style,
          x: { type: "utc", label: null, grid: true, ticks: narrow(w) ? 4 : 8, tickFormat: (d: Date) => monthOf(d), inset: 10 },
          fy: { domain: streams, label: null, axis: "left", padding: 0.06 },
          marks: [
            Plot.frame({ anchor: "bottom", stroke: C.rule }),
            Plot.ruleX([t0], { stroke: C.ink, strokeWidth: 1.5 }),
            Plot.text([{ t0, fy: streams[0] }], { x: "t0", fy: "fy", text: () => "Today", frameAnchor: "top", dy: -24, fill: C.ink, fontWeight: 650 }),
            Plot.dot(pts, dodge({
              fill: (d: Pt) => (d.planned ? C.paper : col(d.country)), stroke: (d: Pt) => col(d.country), strokeWidth: 2,
              channels: { Event: (d: Pt) => (d.label ? `${d.text} (${d.label})` : d.text), When: (d: Pt) => monthOf(d.t) },
              tip: { format: { x: false, fy: false, fill: false, stroke: false, Event: true, When: true } },
            })),
            Plot.text(pts, dodge({ text: (d: Pt) => (narrow(w) || !keep.has(d.id) ? "" : d.label), dx: 10, textAnchor: "start", fill: C.ink, stroke: C.paper, strokeWidth: 3, fontSize: 12 })),
          ],
        });
      }}
    />
  );
}

// Risk allocation: who carries each risk, with a market switch -------------------------------------------
type Risk = { risk: string; market: string; buyer: string | null; sponsor: string | null; lender: string | null; government: string | null; mechanism: string };
const PARTIES = [["buyer", "Buyer"], ["sponsor", "Sponsor"], ["lender", "Lenders"], ["government", "Government"]] as const;
function Share({ v }: { v: string | null }) {
  // Symbol and word together, so a cell never relies on colour or shape alone
  if (v === "Carries") return <span className="rk carries"><span aria-hidden="true">●</span> Carries</span>;
  if (v === "Shares") return <span className="rk shares"><span aria-hidden="true">◐</span> Shares</span>;
  return <span className="rk none"><span aria-hidden="true">○</span> None</span>;
}
export function RiskMatrix({ rows, markets }: { rows: Risk[]; markets: { id: string; label: string }[] }) {
  const [m, setM] = useState(markets[0].id);
  const label = markets.find((k) => k.id === m)!.label;
  return (
    <>
      <div className="presets switch" role="group" aria-label="Show the contracts of">
        {markets.map((k) => (
          <button key={k.id} type="button" className="preset" aria-pressed={m === k.id} onClick={() => setM(k.id)}>{k.label}</button>
        ))}
      </div>
      <div className="table-wrap">
        <table className="matrix">
          <caption className="sr">Who carries each risk under {label}&apos;s solar PPAs</caption>
          <thead>
            <tr><th scope="col">Risk</th>{PARTIES.map(([, h]) => <th key={h} scope="col">{h}</th>)}<th scope="col">How the contract handles it in {label}</th></tr>
          </thead>
          <tbody>
            {rows.filter((r) => r.market === m).map((r) => (
              <tr key={r.risk}>
                <th scope="row">{r.risk}</th>
                {PARTIES.map(([k]) => <td key={k}><Share v={r[k]} /></td>)}
                <td className="mech">{r.mechanism}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
