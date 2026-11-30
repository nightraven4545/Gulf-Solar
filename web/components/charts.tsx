"use client";

import { Plot } from "@/lib/plot";
import dynamic from "next/dynamic";
import { useEffect, useRef } from "react";

// Colours live only in globals.css :root; each chart reads them when it draws.
const TOKENS = {
  ink: "ink", ink2: "ink-2", paper: "paper", amber: "amber", blue: "blue", teal: "teal", grey: "grey", sun1: "sun-1",
} as const;
export type Palette = Record<keyof typeof TOKENS, string>;
const palette = (): Palette => {
  const s = getComputedStyle(document.documentElement);
  return Object.fromEntries(Object.entries(TOKENS).map(([k, v]) => [k, s.getPropertyValue(`--${v}`).trim()])) as Palette;
};
export const style = { fontFamily: "var(--sans)", fontSize: "13px", color: "var(--ink-2)", background: "transparent", overflow: "visible" };
const track = (C: Palette, t: string, country = "KSA") => (country === "Oman" ? C.teal : t === "SPPC" ? C.amber : t === "PIF" ? C.blue : C.grey);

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

const narrow = (w: number) => w < 640;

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
          width: w, height: 330, marginLeft: 44, marginBottom: narrow(w) ? 48 : 36, style,
          fx: { label: null, padding: 0.18, domain: [...new Set(bars.map((b) => b.fleet))], axis: null },
          x: { axis: null, domain: series, padding: 0.12 },
          y: { label: "USD bn a year", grid: true, ticks: 5, nice: true },
          color: { domain: series, range: [C.grey, C.amber, C.sun1] },
          marks: [
            Plot.barY(bars, { fx: "fleet", x: "series", y: "value", fill: "series", rx: 2, tip: { format: { fx: true, x: false, y: (v: number) => `$${v.toFixed(1)}bn`, fill: true } } }),
            Plot.text(bars, { fx: "fleet", x: "series", y: "value", text: (d: Bar) => `$${d.value.toFixed(1)}bn`, dy: -8, fill: C.ink }),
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
            Plot.text([disclosed], { y: (d: number) => d, frameAnchor: "right", dy: -8, textAnchor: "end", fill: C.ink, text: (d: number) => `Disclosed 2025 cost: USD ${d}` }),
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

// Exhibit 7 -------------------------------------------------------------------------------------------
type Case = { name: string; value: number; kind: "case" | "gas" };
export function OmanChart({ rows }: { rows: Case[] }) {
  return (
    <Chart
      render={(w, C) =>
        Plot.plot({
          width: w, height: 48 * rows.length + 40, marginLeft: narrow(w) ? 140 : 280, marginRight: 50, style,
          x: { label: null, grid: true, nice: true, ticks: narrow(w) ? 3 : 6, tickFormat: (d: number) => `${d}¢` },
          y: { domain: rows.map((r) => r.name), label: null, axis: null },
          marks: [
            Plot.axisY({ tickSize: 0, lineWidth: narrow(w) ? 10 : 26, fill: C.ink, fontSize: 13 }),
            Plot.barX(rows, { y: "name", x: "value", fill: (d: Case) => (d.kind === "case" ? C.teal : C.grey), insetTop: 6, insetBottom: 6, rx: 2, tip: { format: { y: true, x: (v: number) => `${v.toFixed(3)}¢`, fill: false } } }),
            Plot.text(rows, { y: "name", x: "value", text: (d: Case) => `${d.value.toFixed(2)}¢`, dx: 6, textAnchor: "start", fill: C.ink }),
            Plot.ruleX([0], { stroke: C.ink }),
          ],
        })
      }
    />
  );
}
