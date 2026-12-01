"use client";

import { Plot } from "@/lib/plot";
import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import { Flag, Icon, type IconName } from "./Icon";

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
// ponytail: text width is estimated at CH px a character of the 13px sans; measuring would need a second render pass
const CH = 7;
/** Greedy word wrap to lines of at most n characters (a longer word keeps a line to itself); Plot draws each "\n" line. */
const wrap = (s: string, n: number) =>
  s.split(" ").reduce<string[]>((ls, word) => {
    const i = ls.length - 1;
    if (i >= 0 && ls[i].length + 1 + word.length <= n) ls[i] += ` ${word}`;
    else ls.push(word);
    return ls;
  }, []).join("\n");
const lines = (s: string) => s.split("\n");
const widest = (s: string) => Math.max(...lines(s).map((l) => l.length)) * CH;
/** Nudges label centres (sorted ascending, in px) apart until labels of the given sizes stop overlapping, inside [lo, hi]. */
function spread(pos: number[], size: number[], lo: number, hi: number) {
  const p = [...pos];
  for (let k = 0; k < 200; k++) {
    let moved = false;
    for (let i = 1; i < p.length; i++) {
      const over = (size[i - 1] + size[i]) / 2 - (p[i] - p[i - 1]);
      if (over > 0.5) [p[i - 1], p[i], moved] = [p[i - 1] - over / 2, p[i] + over / 2, true];
    }
    p.forEach((v, i) => (p[i] = Math.min(hi - size[i] / 2, Math.max(lo + size[i] / 2, v))));
    if (!moved) break;
  }
  return p;
}
const signed = (v: number, d: number) => `${v < 0 ? "−" : "+"}${Math.abs(v).toFixed(d)}`;
export const flagSrc = (iso: string) => `/flags/${iso}.svg`;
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

// Vertical waterfall: totals and the bid stand on zero, steps float, thin rules carry each level across ---
type WStep = { name: string; from: number; to: number; kind: "total" | "step" | "hurdle" | "bid" };
export function Waterfall({ steps, unit = "¢", digits = 2, bracket }: {
  steps: WStep[]; unit?: string; digits?: number; bracket?: { from: string; to: string; label: string };
}) {
  const sym = unit.length <= 1; // a symbol such as ¢ rides on each value; a word such as USD/MWh labels the axis instead
  const cols = steps.map((s, i) => {
    const floats = s.kind === "step" || s.kind === "hurdle";
    const y1 = floats ? s.from : 0;
    const say = (d: number) => (floats ? signed(s.to - s.from, d) : `${s.to.toFixed(d)}${sym ? unit : ""}`);
    return { ...s, i, y1, top: Math.max(y1, s.to), text: say(digits), exact: say(digits + 1), bold: !floats };
  });
  type Col = (typeof cols)[number];
  const same = (a: number, b: number) => Math.abs(a - b) < 1e-9 * (1 + Math.abs(a));
  // A rule joins a column to the next only where the next one starts or ends at the same level
  const links = cols.slice(0, -1).filter((c, i) => same(c.to, cols[i + 1].y1) || same(c.to, cols[i + 1].to));
  const [lo, hi] = [Math.min(0, ...cols.map((c) => Math.min(c.y1, c.to))), Math.max(...cols.map((c) => c.top))];
  const [a, b] = [steps.findIndex((s) => s.name === bracket?.from), steps.findIndex((s) => s.name === bracket?.to)].sort((p, q) => p - q);
  const brk = a >= 0 ? bracket : undefined; // a bracket naming a missing step is dropped
  const fill = (C: Palette, c: Col) => ({ total: C.ink, step: C.grey, hurdle: C.amber, bid: C.blue })[c.kind];
  return (
    <Chart
      minHeight={400}
      render={(w, C) => {
        const n = cols.length;
        const [ml, mr, ih] = [sym ? 44 : 40, 8, narrow(w) ? 250 : 290];
        const sx = (w - ml - mr) / n;
        // Names wrap under their column; where columns are too thin for that they turn upright, two lines at most
        const turn = sx < 46;
        const per = Math.max(1, Math.floor(sx / 13));
        const names = steps.map(({ name }) => {
          if (!turn) return wrap(name, Math.max(6, Math.floor(sx / CH)));
          let k = Math.ceil(name.length / per);
          while (lines(wrap(name, k)).length > per) k++;
          return wrap(name, k);
        });
        const mb = turn ? Math.max(...names.map(widest)) * 0.86 + 14 : Math.max(...names.map((s) => lines(s).length)) * 15 + 12;
        // Values turn upright too when they are wider than a column
        const turnV = Math.max(...cols.map((c) => c.text.length)) * CH + 6 > sx;
        const head = turnV ? Math.max(...cols.map((c) => c.text.length)) * CH + 10 : 22;
        const tag = brk ? wrap(brk.label, Math.max(14, Math.floor(((b - a + 1) * sx) / CH))) : "";
        const mt = head + (brk ? lines(tag).length * 15 + 16 : 6) + (sym ? 0 : 18); // a worded unit gets its own line at the top
        const k = ih / (hi - lo); // px per unit
        const reach = brk ? Math.max(...cols.slice(a, b + 1).map((c) => c.top)) + (head + 4) / k : 0;
        const brace = brk ? [[a - 0.42, reach - 7 / k], [a - 0.42, reach], [b + 0.42, reach], [b + 0.42, reach - 7 / k]] : [];
        return Plot.plot({
          width: w, height: mt + ih + mb, marginLeft: ml, marginRight: mr, marginTop: mt, marginBottom: mb, style,
          x: { domain: [-0.5, n - 0.5], axis: null },
          y: { domain: [lo, hi], grid: true, ticks: 5, label: null, tickFormat: sym ? (d: number) => `${d}${unit}` : undefined },
          marks: [
            Plot.axisX({
              ticks: cols.map((c) => c.i), tickFormat: (i: number) => names[i], tickSize: 0, fill: C.ink, label: null,
              ...(turn ? { tickRotate: -90, textAnchor: "end", lineAnchor: "middle", fontSize: 12 } : {}),
            }),
            Plot.link(links, { x1: (c: Col) => c.i + 0.36, x2: (c: Col) => c.i + 0.64, y1: "to", y2: "to", stroke: C.ink2 }),
            Plot.rectY(cols, {
              x1: (c: Col) => c.i - 0.36, x2: (c: Col) => c.i + 0.36, y1: "y1", y2: "to", fill: (c: Col) => fill(C, c),
              channels: { Step: "name", Value: "exact" }, tip: { format: { x1: false, x2: false, y1: false, y2: false, fill: false, Step: true, Value: true } },
            }),
            Plot.ruleY([0], { stroke: C.ink }),
            ...[false, true].map((bold) => Plot.text(cols.filter((c) => c.bold === bold), {
              x: "i", y: "top", text: "text", fill: C.ink, fontWeight: bold ? 650 : 400,
              ...(turnV ? { rotate: -90, textAnchor: "start", dy: -6 } : { lineAnchor: "bottom", dy: -6 }),
            })),
            Plot.line(brace, { stroke: C.ink, strokeWidth: 1.25 }),
            Plot.text(sym ? [] : [unit], { frameAnchor: "top-left", dx: -ml, dy: 3 - mt, text: (d: string) => d, lineAnchor: "top", textAnchor: "start", fill: C.ink2 }),
            Plot.text(brk ? [(a + b) / 2] : [], { x: (d: number) => d, y: () => reach, text: () => tag, lineAnchor: "bottom", dy: -6, fill: C.ink, fontWeight: 600 }),
          ],
        });
      }}
    />
  );
}

// Price ladder: one number line with every price on it, labels nudged apart so close values never collide --
type Rung2 = { label: string; value: number; iso?: string; kind: "ksa" | "oman" | "ref" | "focus" };
export function PriceLadder({ marks, unit = "¢", digits = 2 }: { marks: Rung2[]; unit?: string; digits?: number }) {
  const top = Math.ceil(Math.max(...marks.map((m) => m.value)));
  const step = Math.max(1, Math.ceil(top / 8));
  const ticks = Array.from({ length: Math.floor(top / step) + 1 }, (_, i) => i * step);
  const rows = [...marks].sort((p, q) => p.value - q.value);
  const val = (v: number) => `${v.toFixed(digits)}${unit}`;
  return (
    <Chart
      minHeight={420}
      render={(w, C) => {
        const [ml, mr, mt, mb] = [40, 8, 18, 18];
        const ih = 420 - mt - mb;
        const k = ih / top;
        // x runs in pixels from the frame's left edge: spine, leader end, flag, value, label
        const [SPINE, LEAD, FLAG, VAL] = [10, 26, 38, 52];
        const LAB = VAL + Math.max(...rows.map((r) => val(r.value).length)) * CH + 10;
        const chars = Math.max(12, Math.floor((w - ml - mr - LAB) / CH));
        const labs = rows.map((r) => wrap(r.label, chars));
        const ys = spread(rows.map((r) => r.value * k), labs.map((l) => lines(l).length * 16 + 4), 4 - mb, ih + mt - 4);
        const pts = rows.map((r, i) => ({ ...r, ly: ys[i] / k, text: labs[i], val: val(r.value) }));
        type Pt = (typeof pts)[number];
        const col = (p: Pt) => ({ ksa: C.amber, oman: C.teal, ref: C.grey, focus: C.ink })[p.kind];
        return Plot.plot({
          width: w, height: 420, marginLeft: ml, marginRight: mr, marginTop: mt, marginBottom: mb, style,
          x: { domain: [0, w - ml - mr], axis: null },
          y: { domain: [0, top], ticks, tickSize: 0, label: null, tickFormat: (d: number) => `${d}${unit}` },
          marks: [
            Plot.ruleX([SPINE], { y1: 0, y2: top, stroke: C.rule, strokeWidth: 6, strokeLinecap: "round" }),
            Plot.ruleY(ticks, { x1: SPINE - 7, x2: SPINE + 7, stroke: C.ink2 }),
            Plot.link(pts, { x1: SPINE + 8, y1: "value", x2: LEAD, y2: "ly", stroke: C.ink2 }),
            Plot.image(pts.filter((p) => p.iso), { x: FLAG, y: "ly", src: (p: Pt) => flagSrc(p.iso!), width: 16, height: 16 }),
            ...[false, true].flatMap((focus) => {
              const set = pts.filter((p) => (p.kind === "focus") === focus);
              return [
                Plot.dot(set, {
                  x: SPINE, y: "value", r: focus ? 7.5 : 5, fill: col, stroke: C.paper, strokeWidth: 2,
                  channels: { Price: "label", Value: (p: Pt) => `${p.value.toFixed(digits + 1)}${unit}` },
                  tip: { format: { x: false, y: false, fill: false, Price: true, Value: true } },
                }),
                Plot.text(set, { x: VAL, y: "ly", text: "val", textAnchor: "start", fill: C.ink, fontWeight: focus ? 750 : 600, fontVariant: "tabular-nums" }),
                Plot.text(set, { x: LAB, y: "ly", text: "text", textAnchor: "start", fill: focus ? C.ink : C.ink2, fontWeight: focus ? 650 : 400 }),
              ];
            }),
          ],
        });
      }}
    />
  );
}

// Arrow chart: what each fleet costs in tariffs, an arrow to the oil it frees, a dot for each oil price ----
type Flow = { name: string; iso?: string; cost: number; values: { label: string; value: number }[] };
export function ArrowChart({ rows, unit = "USD bn" }: { rows: Flow[]; unit?: string }) {
  const num = (v: number) => v.toFixed(v < 1 ? 2 : 1); // a cost under one keeps two digits so it does not read as a round number
  const top = Math.max(...rows.flatMap((r) => [r.cost, ...r.values.map((v) => v.value)]));
  const p10 = 10 ** Math.floor(Math.log10(top));
  const xMax = (Math.ceil((top / p10) * 2) / 2) * p10;
  return (
    <Chart
      minHeight={rows.length * 140 + 40}
      render={(w, C) => {
        const [ml, mr, mt, mb] = [12, 12, 4, 40];
        const iw = w - ml - mr;
        const px = (v: number) => (v / xMax) * iw;
        const fromPx = (p: number) => (p / iw) * xMax;
        const flag = rows.some((r) => r.iso) ? 22 : 0;
        let y = 0;
        const lay = rows.map((r) => {
          const title = wrap(r.name, Math.floor((iw - flag) / CH));
          const vals = [...r.values].sort((p, q) => p.value - q.value).map((v, rank) => ({ ...v, rank }));
          const at = y;
          const mid = at + lines(title).length * 17 + 52; // the title, then two lines of labels above the line
          y = mid + 62; // two lines of labels below, then space before the next row
          return { ...r, title, at, mid, vals, lo: vals[0].value, hi: vals[vals.length - 1].value };
        });
        type Row = (typeof lay)[number];
        // Labels alternate sides: above, the multiple at the arrow's middle and every other price; below, the tariffs
        // and the rest. Each side is nudged apart along x so no two collide.
        const labs = lay.flatMap((r) => {
          const items = [
            { side: -1, x: (r.cost + r.lo) / 2, sub: "", fig: `${(r.lo / r.cost).toFixed(1)}×`, pin: false, mid: r.mid },
            { side: 1, x: r.cost, sub: "Tariffs paid", fig: num(r.cost), pin: true, mid: r.mid },
            ...r.vals.map((v) => ({ side: v.rank % 2 ? 1 : -1, x: v.value, sub: v.label, fig: num(v.value), pin: true, mid: r.mid })),
          ];
          return [-1, 1].flatMap((side) => {
            const set = items.filter((it) => it.side === side).sort((p, q) => p.x - q.x);
            const at = spread(set.map((it) => px(it.x)), set.map((it) => Math.max(widest(it.sub), widest(it.fig)) + 12), 0, iw);
            return set.map((it, j) => ({ ...it, lx: fromPx(at[j]) }));
          });
        });
        type Lab = (typeof labs)[number];
        const vals = lay.flatMap((r) => r.vals.map((v) => ({ ...v, mid: r.mid, row: r.name })));
        type Val = (typeof vals)[number];
        const ramp = [C.oil1, C.amber, C.oil3];
        return Plot.plot({
          width: w, height: mt + y + mb, marginLeft: ml, marginRight: mr, marginTop: mt, marginBottom: mb, style,
          x: { domain: [0, xMax], grid: true, ticks: narrow(w) ? 4 : 6, label: unit, labelAnchor: "right", labelArrow: "none" },
          y: { domain: [0, y], range: [mt, mt + y], axis: null },
          marks: [
            Plot.image(lay.filter((r) => r.iso), { frameAnchor: "left", dx: 8, y: (r: Row) => r.at + 9, src: (r: Row) => flagSrc(r.iso!), width: 16, height: 16 }),
            Plot.text(lay, { frameAnchor: "left", dx: flag, y: "at", text: "title", lineAnchor: "top", textAnchor: "start", fill: C.ink, fontWeight: 650, stroke: C.paper, strokeWidth: 3 }),
            Plot.ruleY(lay, { y: "mid", x1: "lo", x2: "hi", stroke: C.oil1, strokeOpacity: 0.28, strokeWidth: 12, strokeLinecap: "round" }),
            Plot.arrow(lay, { x1: "cost", x2: "lo", y1: "mid", y2: "mid", stroke: C.ink2, strokeWidth: 1.5, headLength: 9, insetStart: 9, insetEnd: 9 }),
            Plot.link(labs.filter((l) => l.pin), { x1: "x", y1: (l: Lab) => l.mid + l.side * 8, x2: "lx", y2: (l: Lab) => l.mid + l.side * 15, stroke: C.ink2 }),
            Plot.dot(lay, {
              x: "cost", y: "mid", r: 6, fill: C.grey, stroke: C.paper, strokeWidth: 1.5,
              channels: { Fleet: "name", "Tariffs paid": (r: Row) => num(r.cost) },
              tip: { format: { x: false, y: false, Fleet: true, "Tariffs paid": true } },
            }),
            Plot.dot(vals, {
              x: "value", y: "mid", r: 6, fill: (v: Val) => ramp[Math.min(v.rank, ramp.length - 1)], stroke: C.paper, strokeWidth: 1.5,
              channels: { Fleet: "row", Price: "label", Value: (v: Val) => num(v.value) },
              tip: { format: { x: false, y: false, fill: false, Fleet: true, Price: true, Value: true } },
            }),
            // Above the line the figure sits under its name; below, over it, so each figure is nearest its dot
            Plot.text(labs, { x: "lx", y: (l: Lab) => l.mid + l.side * 25, text: "fig", fill: C.ink, fontWeight: 650 }),
            Plot.text(labs, { x: "lx", y: (l: Lab) => l.mid + l.side * 40, text: "sub", fill: C.ink2, fontSize: 12 }),
          ],
        });
      }}
    />
  );
}

// Waffle: one square per unit, labels beside the grid level with the part they name -------------------------
type Part = { label: string; value: number; kind: "accent" | "base" | "muted" };
export function Waffle({ parts, unit, cols = 10, caption, show = "share" }: {
  parts: Part[]; unit: number; cols?: number; caption?: string; show?: "share" | "count";
}) {
  const total = parts.reduce((s, p) => s + p.value, 0);
  const rowsOf = Math.ceil(total / unit / cols - 1e-9);
  let run = 0;
  const lab = parts.map((p) => {
    const [c0, c1] = [run / unit, (run += p.value) / unit];
    const cells = c1 - c0;
    const share = p.value / total;
    const fig = show === "count" ? `${+cells.toFixed(1)} ${cells === 1 ? "square" : "squares"}` : `${(share * 100).toFixed(share < 0.1 ? 1 : 0)}%`;
    // The middle of the rows this part fills, counted up from the bottom row
    return { ...p, fig, mid: (Math.floor(c0 / cols) + Math.floor((c1 - 1e-9) / cols)) / 2 + 0.5 };
  });
  type Lab = (typeof lab)[number];
  return (
    <>
      {caption && <p className="legend">{caption}</p>}
      <Chart
        minHeight={120}
        render={(w, C) => {
          const s = narrow(w) ? Math.max(12, Math.min(22, Math.floor((w - 180) / cols))) : 26; // cell size, px
          const gw = s * cols;
          const chars = Math.max(10, Math.floor((w - gw - 40) / CH));
          const texts = lab.map((l) => wrap(l.label, chars));
          const size = texts.map((t) => 22 + lines(t).length * 16 + 10); // figure line, name lines, gap
          const ih = Math.max(rowsOf * s, size.reduce((x, y) => x + y, 0));
          const ys = spread(lab.map((l) => l.mid * s), size, 0, ih);
          const v = (unit * cols) / s; // value per px: one row of cells is cols units
          // Block tops in px up from the bottom, as values; the name starts 22px under the figure's top
          const pts = lab.map((l, i) => ({ ...l, top: (ys[i] + (size[i] - 10) / 2) * v, sub: (ys[i] + (size[i] - 10) / 2 - 22) * v, text: texts[i] }));
          const col = (d: Lab) => ({ accent: C.amber, base: C.grey, muted: C.rule })[d.kind];
          return Plot.plot({
            width: w, height: ih + 12, marginLeft: 0, marginRight: w - gw, marginTop: 6, marginBottom: 6, style,
            y: { domain: [0, ih * v], axis: null },
            marks: [
              Plot.waffleY(parts, {
                y: "value", unit, multiple: cols, gap: 3, rx: 2, fill: col,
                channels: { Part: "label" }, tip: { format: { y: false, fill: false, Part: true } },
              }),
              Plot.dot(pts, { frameAnchor: "right", dx: 20, y: "top", dy: 10, symbol: "square", r: 6, fill: col }),
              Plot.text(pts, { frameAnchor: "right", dx: 32, y: "top", text: "fig", lineAnchor: "top", textAnchor: "start", fill: C.ink, fontSize: 18, fontWeight: 700 }),
              Plot.text(pts, { frameAnchor: "right", dx: 32, y: "sub", text: "text", lineAnchor: "top", textAnchor: "start", fill: C.ink2 }),
            ],
          });
        }}
      />
    </>
  );
}

// Risk allocation: a heat grid of who carries each risk, both markets side by side, or one with a switch ----
type Risk = { risk: string; market: string; buyer: string | null; sponsor: string | null; lender: string | null; government: string | null; mechanism: string };
type Market = { id: string; label: string; iso?: string }; // iso is optional only until page.tsx passes it
const PARTIES = [["buyer", "Buyer"], ["sponsor", "Sponsor"], ["lender", "Lenders"], ["government", "Government"]] as const;
const RISK_ICON: Record<string, IconName> = {
  Volume: "sun", Price: "money", "Buyer payment": "bank", Curtailment: "grid", FX: "globe", "Change in law": "rules", Construction: "plant", Termination: "risk",
};
/** Harvey ball (full, half, empty) and the word beside it, so a cell never relies on colour or shape alone. */
function Ball({ v }: { v: string | null }) {
  return (
    <>
      <svg className="hb" width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
        <circle cx="7" cy="7" r="6" fill={v === "Carries" ? "currentColor" : "none"} stroke="currentColor" strokeWidth="1.5" />
        {v === "Shares" && <path d="M7 1A6 6 0 0 0 7 13Z" fill="currentColor" />}
      </svg>
      {" "}{v ?? "None"}
    </>
  );
}
function RiskGrid({ rows, markets }: { rows: Risk[]; markets: Market[] }) {
  const both = markets.length > 1;
  const risks = [...new Set(rows.map((r) => r.risk))];
  const get = (risk: string, m: string) => rows.find((r) => r.risk === risk && r.market === m);
  return (
    <div className="table-wrap">
      <table className="risk-grid">
        <caption className="sr">Who carries each risk under the solar PPAs of {markets.map((m) => m.label).join(" and ")}</caption>
        <colgroup><col /></colgroup>
        {markets.map((m) => <colgroup key={m.id} span={PARTIES.length} />)}
        <thead>
          {both && (
            <tr>
              <th scope="col" rowSpan={2}>Risk</th>
              {markets.map((m) => <th key={m.id} scope="colgroup" colSpan={PARTIES.length} className="mkt">{m.iso && <Flag iso={m.iso} size={18} />} {m.label}</th>)}
            </tr>
          )}
          <tr>
            {!both && <th scope="col">Risk</th>}
            {markets.flatMap((m) => PARTIES.map(([k, h]) => <th key={m.id + k} scope="col">{h}</th>))}
          </tr>
        </thead>
        <tbody>
          {risks.map((risk) => (
            <tr key={risk}>
              <th scope="row">
                <details>
                  <summary><Icon name={RISK_ICON[risk] ?? "risk"} /> {risk}</summary>
                  {markets.map((m) => <p key={m.id}>{both && <b>{m.label}: </b>}{get(risk, m.id)?.mechanism}</p>)}
                </details>
              </th>
              {markets.flatMap((m) => PARTIES.map(([k]) => {
                const v = get(risk, m.id)?.[k] ?? null;
                return <td key={m.id + k} className={`${(v ?? "None").toLowerCase()} ${m.iso ?? ""}`}><Ball v={v} /></td>;
              }))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function RiskMatrix({ rows, markets }: { rows: Risk[]; markets: Market[] }) {
  const [m, setM] = useState(markets[0].id);
  return (
    <>
      <div className="risk-switch">
        <div className="presets switch" role="group" aria-label="Show the contracts of">
          {markets.map((k) => (
            <button key={k.id} type="button" className="preset" aria-pressed={m === k.id} onClick={() => setM(k.id)}>{k.iso && <Flag iso={k.iso} size={16} />} {k.label}</button>
          ))}
        </div>
        <RiskGrid rows={rows} markets={markets.filter((k) => k.id === m)} />
      </div>
      <div className="risk-both"><RiskGrid rows={rows} markets={markets} /></div>
    </>
  );
}
