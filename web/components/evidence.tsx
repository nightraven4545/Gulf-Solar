"use client";

import { Plot } from "@/lib/plot";
import { Chart, narrow, style, wrap } from "./charts";

const c2 = (v: number) => `${v.toFixed(2)}¢`;
const clip = { stroke: "", strokeWidth: 4 }; // a paper halo keeps labels legible where they cross a line

// Oman's prices against gas: a dot for each case, a whisker for its P10 to P90, gas as a band across --------
type Case = { label: string; value: number; low?: number; high?: number; kind: "oman" | "focus" | "stress" };
type Span = { base: number; low: number; high: number };
export function CaseChart({ cases, gas, spot }: { cases: Case[]; gas: Span; spot: number }) {
  return (
    <Chart minHeight={430} render={(w, C) => {
      const n = cases.length, sm = narrow(w);
      const [ml, mr] = [44, sm ? 22 : 150];
      const sx = (w - ml - mr) / n;
      const names = cases.map((c) => wrap(c.label, Math.max(8, Math.floor(sx / 6.8))));
      const pts = cases.map((c, i) => ({ ...c, i }));
      type P = (typeof pts)[number];
      const col = (p: P) => (p.kind === "focus" ? C.teal : p.kind === "stress" ? C.paper : C.ink);
      const mb = Math.max(...names.map((s) => s.split("\n").length)) * 15 + 16;
      const vs = [...cases.flatMap((c) => [c.low ?? c.value, c.high ?? c.value]), gas.low, spot];
      return Plot.plot({
        width: w, height: 380 + mb, marginLeft: ml, marginRight: mr, marginTop: 22, marginBottom: mb, style,
        x: { domain: [-0.5, n - 0.5], axis: null },
        y: { domain: [Math.floor(Math.min(...vs) * 5) / 5 - 0.1, Math.ceil(Math.max(...vs) * 5) / 5], grid: true, ticks: 6, label: null, tickFormat: (d: number) => `${d.toFixed(1)}¢` },
        marks: [
          Plot.rect([gas], { x1: -0.5, x2: n - 0.5, y1: "low", y2: "high", fill: C.sun1, fillOpacity: 0.38 }),
          Plot.ruleY([gas.base], { stroke: C.amber, strokeWidth: 2 }),
          Plot.ruleY([spot], { stroke: C.ink2, strokeWidth: 1.5, strokeDasharray: "6,4" }),
          Plot.text(sm ? [] : [{ y: gas.base, t: `Gas, fuel only ${c2(gas.base)}` }, { y: spot, t: `Spot price 2025 ${c2(spot)}` }],
            { x: n - 0.5, y: "y", text: "t", dx: 6, textAnchor: "start", fill: C.ink }),
          Plot.text(sm ? [{ y: gas.high, t: `Gas, fuel only ${c2(gas.base)}` }] : [], { x: n - 0.5, y: "y", text: "t", dy: -8, textAnchor: "end", fill: C.ink, fontWeight: 600 }),
          Plot.text(sm ? [{ y: spot, t: `Spot price 2025 ${c2(spot)}` }] : [], { x: -0.5, y: "y", text: "t", dx: 4, dy: 11, textAnchor: "start", fill: C.ink }),
          Plot.link(pts.filter((p) => p.low !== undefined), { x1: "i", x2: "i", y1: "low", y2: "high", stroke: (p: P) => (p.kind === "focus" ? C.teal : C.ink2), strokeWidth: 3, strokeLinecap: "round" }),
          ...[true, false].map((focus) => Plot.dot(pts.filter((p) => (p.kind === "focus") === focus), {
            x: "i", y: "value", r: focus ? 9 : 7, fill: col, stroke: (p: P) => (p.kind === "stress" ? C.ink : C.paper), strokeWidth: 2,
            channels: { Case: "label", Price: (p: P) => c2(p.value), "P10 to P90": (p: P) => (p.low === undefined ? "not simulated" : `${c2(p.low)} to ${c2(p.high!)}`) },
            tip: { format: { x: false, y: false, fill: false, stroke: false, Case: true, Price: true, "P10 to P90": true } },
          })),
          Plot.text(pts, { x: "i", y: "value", text: (p: P) => c2(p.value), dx: 13, textAnchor: "start", fill: C.ink, fontWeight: 700, fontSize: sm ? 12 : 15, ...clip, stroke: C.paper }),
          Plot.axisX({ ticks: pts.map((p) => p.i), tickFormat: (i: number) => names[i], tickSize: 0, fill: C.ink, label: null, fontSize: sm ? 11 : 13 }),
        ],
      });
    }} />
  );
}

// What each plant was paid against what a commercial return needs there, as plain columns -------------------
type Pay = { plant: string; name: string; value: number; kind: "paid" | "need" | "need30"; iso: "om" | "sa" };
export function PaidChart({ rows, gaps }: { rows: Pay[]; gaps: Record<string, string> }) {
  const plants = [...new Set(rows.map((r) => r.plant))];
  return (
    <Chart minHeight={380} render={(w, C) => {
      const sm = narrow(w);
      const [ml, mr, gapCols] = [44, 8, 0.8];
      const cols = rows.map((r, i) => ({ ...r, i: i + plants.indexOf(r.plant) * gapCols }));
      type Col = (typeof cols)[number];
      const n = cols[cols.length - 1].i + 1;
      const sx = (w - ml - mr) / n;
      const names = cols.map((c) => wrap(c.name, Math.max(8, Math.floor(sx / 6.8))));
      const mb = Math.max(...names.map((s) => s.split("\n").length)) * 15 + 14;
      const head = plants.map((p) => { const g = cols.filter((c) => c.plant === p); return { p, x: g[0].i - 0.4, gap: gaps[p] }; });
      const top = Math.max(...rows.map((r) => r.value)) * 1.3;
      return Plot.plot({
        width: w, height: 330 + mb, marginLeft: ml, marginRight: mr, marginTop: 10, marginBottom: mb, style,
        x: { domain: [-0.5, n - 0.5], axis: null },
        y: { domain: [0, top], grid: true, ticks: 5, label: null, tickFormat: (d: number) => `${d.toFixed(0)}¢` },
        marks: [
          Plot.rectY(cols, {
            x1: (c: Col) => c.i - 0.32, x2: (c: Col) => c.i + 0.32, y: "value", rx1: 0, insetTop: 0,
            fill: (c: Col) => (c.kind === "paid" ? (c.iso === "om" ? C.teal : C.amber) : c.kind === "need" ? C.ink : C.grey),
            channels: { Plant: "plant", What: "name", Value: (c: Col) => c2(c.value) }, tip: { format: { x: false, y: false, fill: false, Plant: true, What: true, Value: true } },
          }),
          Plot.ruleY([0], { stroke: C.ink }),
          Plot.text(cols, { x: "i", y: "value", text: (c: Col) => c2(c.value), dy: -10, fill: C.ink, fontWeight: 700, fontSize: 15 }),
          Plot.text(head, { x: "x", y: top, text: (d: { p: string }) => (sm ? d.p.split(",")[0] : d.p), dy: 8, textAnchor: "start", fill: C.ink, fontWeight: 700, fontSize: sm ? 14 : 16 }),
          Plot.text(head, { x: "x", y: top, text: (d: { gap: string }) => wrap(d.gap, sm ? 22 : 40), dy: 20, lineAnchor: "top", textAnchor: "start", fill: C.ink2 }),
          Plot.axisX({ ticks: cols.map((c) => c.i), tickFormat: (_: number, k: number) => names[k], tickSize: 0, fill: C.ink, label: null, fontSize: sm ? 11 : 13 }),
        ],
      });
    }} />
  );
}

// Return over the contract against return over a 30-year life, both measured from the US 10-year ------------
type Ret = { plant: string; short: number; long: number; irrShort: number; irrLong: number; iso: "om" | "sa" };
export function ReturnSlope({ rows, left, right }: { rows: Ret[]; left: string; right: string }) {
  const pc = (v: number) => `${(v * 100).toFixed(1).replace("-", "−")}%`;
  const tag = (p: { plant: string; y: number; irr: number }, sm: boolean) => `${p.plant}${sm ? "\n" : " "}${gap(p.y)}\n${sm ? "earns " + pc(p.irr) : `(earns ${pc(p.irr)})`}`;
  const gap = (v: number) => `${v > 0 ? "+" : "−"}${Math.abs(v).toFixed(1)} points`; // height is the gap to the Treasury, so that is what the label says first
  return (
    <Chart minHeight={360} render={(w, C) => {
      const sm = narrow(w), m = sm ? 96 : 150;
      const pts = rows.flatMap((r) => [{ ...r, x: 0, y: r.short * 100, irr: r.irrShort }, { ...r, x: 1, y: r.long * 100, irr: r.irrLong }]);
      type P = (typeof pts)[number];
      const col = (p: { iso: string }) => (p.iso === "om" ? C.teal : C.amber);
      // The two left-hand values nearly coincide, so their labels split above and below
      const left0 = pts.filter((p) => p.x === 0).sort((a, b) => b.y - a.y);
      return Plot.plot({
        width: w, height: 360, marginLeft: m, marginRight: m, marginTop: 30, marginBottom: 20, style,
        x: { domain: [0, 1], axis: null },
        y: { domain: [-4, 2], axis: null },
        marks: [
          Plot.ruleX([0, 1], { stroke: C.rule }),
          Plot.ruleY([0], { stroke: C.ink2, strokeWidth: 1.5, strokeDasharray: "6,4" }),
          Plot.text([0], { x: 0, y: 0, text: () => wrap("US 10-year Treasury when each was awarded", sm ? 14 : 60), dx: 8, dy: -6, lineAnchor: "bottom", textAnchor: "start", fill: C.ink2 }),
          Plot.line(pts, { x: "x", y: "y", z: "plant", stroke: col, strokeWidth: 2.5 }),
          Plot.dot(pts, { x: "x", y: "y", r: 6.5, fill: col, stroke: C.paper, strokeWidth: 2,
            channels: { Plant: "plant", Return: (p: P) => pc(p.irr), "Against the Treasury": (p: P) => gap(p.y) },
            tip: { format: { x: false, y: false, z: false, fill: false, stroke: false, Plant: true, Return: true, "Against the Treasury": true } } }),
          ...left0.map((p, i) => Plot.text([p], { x: "x", y: "y", text: () => tag(p, sm), dx: -12, dy: i ? (sm ? 26 : 18) : sm ? -26 : -18, textAnchor: "end", fill: C.ink, fontWeight: 600 })),
          Plot.text(pts.filter((p) => p.x === 1), { x: "x", y: "y", text: (p: P) => tag(p, sm), dx: 12, textAnchor: "start", fill: C.ink, fontWeight: 600 }),
          Plot.text([[0, left], [1, right]], { x: "0", y: 2, text: "1", dy: -16, fill: C.ink, fontWeight: 650 }),
        ],
      });
    }} />
  );
}

// Delivered cost as more output is thrown away, against what it replaces ------------------------------------
type Cut = { cut: number; today: number; design: number; gas: number; spot: number };
export function CurtailmentChart({ curve, gasLimit, spotLimit }: { curve: Cut[]; gasLimit: number; spotLimit: number }) {
  const { gas, spot } = curve[0];
  const pct = (v: number) => `${Math.round(v * 100)}%`;
  return (
    <Chart minHeight={400} render={(w, C) => {
      const sm = narrow(w), end = curve[curve.length - 1];
      const hits = [{ x: spotLimit, y: spot, t: `${pct(spotLimit)} against spot` }, { x: gasLimit, y: gas, t: `${pct(gasLimit)} against gas` }];
      return Plot.plot({
        width: w, height: 400, marginLeft: 44, marginRight: sm ? 14 : 150, marginBottom: 46, marginTop: 16, style,
        x: { domain: [0, end.cut], label: "Share of solar output curtailed", labelAnchor: "center", labelArrow: "none", labelOffset: 38, tickFormat: pct, ticks: sm ? 4 : 8 },
        y: { domain: [1.8, 4.8], grid: true, ticks: 6, label: null, tickFormat: (d: number) => `${d.toFixed(1)}¢` },
        marks: [
          Plot.areaY(curve.filter((c) => c.cut <= 0.2001), { x: "cut", y1: "design", y2: () => gas, fill: C.teal, fillOpacity: 0.12 }),
          Plot.ruleY([gas], { stroke: C.amber, strokeWidth: 2 }),
          Plot.ruleY([spot], { stroke: C.ink2, strokeWidth: 1.5, strokeDasharray: "6,4" }),
          Plot.line(curve, { x: "cut", y: "today", stroke: C.ink, strokeWidth: 2 }),
          Plot.line(curve, { x: "cut", y: "design", stroke: C.teal, strokeWidth: 3 }),
          ...[["today", "Oman today", C.ink], ["design", "1 GW lots, 25 years", C.teal]].map(([k, t, col]) => [
            Plot.dot([end], { x: "cut", y: k, r: 4.5, fill: col, stroke: C.paper, strokeWidth: 2 }),
            Plot.text(sm ? [] : [end], { x: "cut", y: k, text: () => t, dx: 10, textAnchor: "start", fill: C.ink, fontWeight: 600 }),
            Plot.text(sm ? [{ x: k === "today" ? 0.25 : end.cut, y: k === "today" ? 3.8 : 2.8 }] : [], { x: "x", y: "y", text: () => (k === "today" ? t : "1 GW, 25 years"), textAnchor: "end", fill: C.ink, fontWeight: 600, stroke: C.paper, strokeWidth: 4 }),
          ]),
          Plot.text([{ y: gas, t: `Gas fuel ${c2(gas)}` }, { y: spot, t: `Spot price ${c2(spot)}` }], sm
            ? { x: end.cut, y: "y", text: "t", dy: 11, textAnchor: "end", fill: C.ink2 }
            : { x: end.cut, y: "y", text: "t", dx: 10, textAnchor: "start", fill: C.ink2 }),
          Plot.dot(hits, { x: "x", y: "y", r: 6.5, fill: C.paper, stroke: C.teal, strokeWidth: 2.5 }),
          Plot.text(hits, { x: "x", y: "y", text: (d: { x: number; t: string }) => (sm ? pct(d.x) : d.t), dx: sm ? -6 : -10, dy: -12, textAnchor: "end", fill: C.ink, fontWeight: 650, stroke: C.paper, strokeWidth: 4 }),
          Plot.ruleX(curve, Plot.pointerX({ x: "cut", py: "design", stroke: C.ink2 })),
          Plot.tip(curve, Plot.pointerX({ x: "cut", y: "design", title: (d: Cut) => `${pct(d.cut)} curtailed\nOman today ${c2(d.today)}\n1 GW lots, 25 years ${c2(d.design)}` })),
        ],
      });
    }} />
  );
}

// Saudi renewables built, against what the 2030 goal needs from here --------------------------------------
type Yr = { year: number; gw: number };
export function SaudiPace({ built, low, high, pace, missed }: { built: Yr[]; low: Yr; high: Yr; pace: Yr; missed: Yr & { name: string } }) {
  const now = built[built.length - 1];
  return (
    <Chart minHeight={380} render={(w, C) => {
      const sm = narrow(w);
      return Plot.plot({
        width: w, height: 380, marginLeft: 44, marginRight: sm ? 94 : 128, marginTop: 14, marginBottom: 30, style,
        x: { domain: [built[0].year, low.year], ticks: sm ? 4 : 11, tickFormat: "d", label: null },
        y: { domain: [0, 140], grid: true, ticks: 7, label: null },
        marks: [
          Plot.areaY([{ year: now.year, a: now.gw, b: now.gw }, { year: low.year, a: low.gw, b: high.gw }], { x: "year", y1: "a", y2: "b", fill: C.amber, fillOpacity: 0.16 }),
          Plot.link([low, high], { x1: now.year, y1: now.gw, x2: "year", y2: "gw", stroke: C.amber, strokeWidth: 1.5, strokeDasharray: "6,4" }),
          Plot.link([pace], { x1: now.year, y1: now.gw, x2: "year", y2: "gw", stroke: C.ink2, strokeWidth: 1.5, strokeDasharray: "2,4" }),
          Plot.line(built, { x: "year", y: "gw", stroke: C.ink, strokeWidth: 3 }),
          Plot.dot(built, { x: "year", y: "gw", r: 4.5, fill: C.ink, stroke: C.paper, strokeWidth: 2, tip: { format: { x: "d", y: (v: number) => `${v.toFixed(1)} GW` } } }),
          Plot.dot([missed], { x: "year", y: "gw", r: 6, fill: C.paper, stroke: C.alert, strokeWidth: 2.5 }),
          Plot.text([missed], { x: "year", y: "gw", text: () => wrap(missed.name, sm ? 14 : 40), dy: sm ? -28 : -14, textAnchor: "middle", fill: C.ink }),
          Plot.dot([low, high], { x: "year", y: "gw", r: 5.5, fill: C.amber, stroke: C.paper, strokeWidth: 2 }),
          Plot.dot([pace], { x: "year", y: "gw", r: 5, fill: C.ink2, stroke: C.paper, strokeWidth: 2 }),
          Plot.text([[high, `Goal, high\n${high.gw} GW`], [low, `Goal, low\n${low.gw} GW`], [pace, `At 2025's pace\n${pace.gw.toFixed(0)} GW`]], {
            x: (d: [Yr, string]) => d[0].year, y: (d: [Yr, string]) => d[0].gw, text: (d: [Yr, string]) => d[1], dx: 11, textAnchor: "start", fill: C.ink, fontWeight: 600, fontSize: sm ? 11 : 13 } as object),
          Plot.text([now], { x: "year", y: "gw", text: (d: Yr) => `${d.gw.toFixed(1)} GW in ${d.year}`, dx: 8, dy: 10, textAnchor: "start", fill: C.ink, fontWeight: 650, stroke: C.paper, strokeWidth: 4 }),
        ],
      });
    }} />
  );
}

// Oman's renewables share: built, planned as printed, and the same plan with every project counted ----------
type Mix = { year: number; printed: number; counted: number };
export function OmanShare({ built, plan, mark }: { built: { year: number; share: number }[]; plan: Mix[]; mark: number }) {
  const pc = (v: number) => `${Math.round(v * 100)}%`;
  const at = plan.find((p) => p.year === mark)!;
  const last = built[built.length - 1], end = plan[plan.length - 1];
  return (
    <Chart minHeight={380} render={(w, C) => {
      const sm = narrow(w);
      const from = [{ year: last.year, printed: last.share, counted: last.share }, ...plan];
      return Plot.plot({
        width: w, height: 380, marginLeft: 44, marginRight: sm ? 84 : 128, marginTop: 14, marginBottom: 30, style,
        x: { domain: [built[0].year, end.year], ticks: sm ? 4 : 9, tickFormat: "d", label: null },
        y: { domain: [0, 0.7], grid: true, ticks: 7, label: null, tickFormat: pc },
        marks: [
          Plot.areaY(from, { x: "year", y1: "printed", y2: "counted", fill: C.teal, fillOpacity: 0.12 }),
          Plot.line(from, { x: "year", y: "counted", stroke: C.teal, strokeWidth: 2, strokeDasharray: "6,4" }),
          Plot.line(from, { x: "year", y: "printed", stroke: C.teal, strokeWidth: 3 }),
          Plot.line(built, { x: "year", y: "share", stroke: C.ink, strokeWidth: 3 }),
          Plot.dot(built, { x: "year", y: "share", r: 4.5, fill: C.ink, stroke: C.paper, strokeWidth: 2 }),
          Plot.dot([{ y: at.printed }, { y: at.counted }], { x: mark, y: "y", r: 6, fill: C.teal, stroke: C.paper, strokeWidth: 2 }),
          Plot.text([{ y: at.printed, t: `${pc(at.printed)} in ${mark}, as printed` }], { x: mark, y: "y", text: "t", dy: 18, dx: sm ? 60 : 2, textAnchor: sm ? "end" : "start", fill: C.ink, fontWeight: 650, stroke: C.paper, strokeWidth: 4 }),
          Plot.text([at], { x: mark, y: "counted", text: () => wrap(`${pc(at.counted)} with every project counted`, sm ? 16 : 22), dx: -10, dy: -14, textAnchor: "end", fill: C.ink, fontWeight: 650, stroke: C.paper, strokeWidth: 4 }),
          Plot.text([last], { x: "year", y: "share", text: () => `${pc(last.share)} in ${last.year}`, dy: -14, fill: C.ink, fontWeight: 650, stroke: C.paper, strokeWidth: 4 }),
          Plot.text([[end.counted, "Counted"], [end.printed, "Printed"]], { x: end.year, y: (d: [number, string]) => d[0], text: (d: [number, string]) => `${d[1]}\n${pc(d[0])} in ${end.year}`, dx: 10, textAnchor: "start", fill: C.ink2, fontSize: sm ? 11 : 13 } as object),
          Plot.tip(plan, Plot.pointerX({ x: "year", y: "printed", title: (d: Mix) => `${d.year}\n${pc(d.printed)} as printed\n${pc(d.counted)} with every project counted` })),
        ],
      });
    }} />
  );
}

// Oman's bulk tariff: months down, hours across, one block per time band ------------------------------------
type Block = { month: string; from: number; to: number; value: number; band: string };
export function TariffHeat({ blocks }: { blocks: Block[] }) {
  const months = [...new Set(blocks.map((b) => b.month))];
  return (
    <Chart minHeight={420} render={(w, C) => {
      const sm = narrow(w);
      const px = (w - 62) / 24;
      const vs = blocks.map((b) => b.value), [lo, hi] = [Math.min(...vs), Math.max(...vs)];
      const dark = (v: number) => (v - lo) / (hi - lo) > 0.6;
      return Plot.plot({
        width: w, height: 32 * months.length + 44, marginLeft: 40, marginRight: 22, marginTop: 26, marginBottom: 18, style,
        x: { domain: [0, 24], ticks: sm ? [0, 6, 12, 18, 24] : [0, 3, 6, 9, 13, 16, 19, 22, 24], tickFormat: (h: number) => `${String(h % 24).padStart(2, "0")}:00`, axis: "top", tickSize: 0, label: null },
        y: { domain: months, label: null, tickSize: 0 },
        color: { type: "linear", domain: [lo, hi], range: [C.teal0, C.teal2], interpolate: "hcl" },
        marks: [
          Plot.rectX(blocks, { y: "month", x1: "from", x2: "to", fill: "value", inset: 1, rx: 2,
            channels: { Month: "month", Band: "band", "OMR/MWh": "value" }, tip: { format: { x1: false, x2: false, y: false, fill: false, Month: true, Band: true, "OMR/MWh": true } } } as object),
          Plot.text(blocks.filter((b) => (b.to - b.from) * px > 20), { y: "month", x: (b: Block) => (b.from + b.to) / 2, text: (b: Block) => String(b.value), fill: (b: Block) => (dark(b.value) ? C.paper : C.ink), fontWeight: 600 }),
        ],
      });
    }} />
  );
}

// The forecast record: Round 6 as the method would have called it, then every dated forecast -----------------
type Call = { group: string; site: string; low: number | null; mid: number | null; high: number | null; actual: number | null };
export function ScoreChart({ calls }: { calls: Call[] }) {
  const groups = [...new Set(calls.map((c) => c.group))];
  return (
    <Chart minHeight={440} render={(w, C) => {
      const sm = narrow(w);
      const cols = calls.map((c, i) => ({ ...c, i: i + groups.indexOf(c.group) * 0.7 }));
      type Col = (typeof cols)[number];
      const n = cols[cols.length - 1].i + 1;
      const [ml, mr] = [40, 8], sx = (w - ml - mr) / n;
      const turn = sx < 54;
      const names = cols.map((c) => (turn ? c.site : wrap(c.site, Math.floor(sx / 6.2))));
      const mb = turn ? Math.max(...names.map((s) => s.length)) * 6.4 + 12 : 44;
      const heads = groups.map((g) => { const m = cols.filter((c) => c.group === g); return { g: wrap(g, Math.max(9, Math.floor((m.length * sx) / 7))), x: m[0].i - 0.45, x2: m[m.length - 1].i + 0.45 }; });
      const known = cols.filter((c) => c.mid !== null), empty = cols.filter((c) => c.mid === null);
      const vs = known.flatMap((c) => [c.low, c.mid, c.high, c.actual].filter((v): v is number => v !== null));
      const [lo, hi] = [Math.floor(Math.min(...vs) * 5) / 5, Math.ceil(Math.max(...vs) * 5) / 5];
      const top = hi + (hi - lo) * 0.06;
      return Plot.plot({
        width: w, height: 340 + mb, marginLeft: ml, marginRight: mr, marginTop: sm ? 78 : 50, marginBottom: mb, style,
        x: { domain: [-0.5, n - 0.5], axis: null },
        y: { domain: [lo, top], grid: true, ticks: 6, label: null, tickFormat: (d: number) => `${d.toFixed(1)}¢` },
        marks: [
          Plot.link(heads, { x1: "x", x2: "x2", y1: top, y2: top, stroke: C.ink, strokeWidth: 1.5 }),
          Plot.text(heads, { x: "x", y: top, text: "g", dy: -7, lineAnchor: "bottom", textAnchor: "start", fill: C.ink, fontWeight: 650, fontSize: sm ? 11 : 13 }),
          Plot.link(known.filter((c) => c.low !== null), { x1: "i", x2: "i", y1: "low", y2: "high", stroke: C.sun1, strokeWidth: Math.min(18, sx * 0.4) }),
          Plot.link(known.filter((c) => c.actual !== null), { x1: "i", x2: "i", y1: "mid", y2: "actual", stroke: C.ink2, strokeWidth: 1.5 }),
          Plot.dot(known, { x: "i", y: "mid", r: 5, fill: C.ink, stroke: C.paper, strokeWidth: 2,
            channels: { Site: "site", Forecast: (c: Col) => c2(c.mid!), Range: (c: Col) => (c.low === null ? "central case only" : `${c2(c.low)} to ${c2(c.high!)}`), Award: (c: Col) => (c.actual === null ? "none yet" : c2(c.actual)) },
            tip: { format: { x: false, y: false, Site: true, Forecast: true, Range: true, Award: true } } }),
          Plot.dot(known.filter((c) => c.actual !== null), { x: "i", y: "actual", r: 6, symbol: "diamond", fill: C.amber, stroke: C.paper, strokeWidth: 1.5 }),
          Plot.link(empty, { x1: "i", x2: "i", y1: lo, y2: hi, stroke: C.grey, strokeWidth: 1.5, strokeDasharray: "2,5" }),
          Plot.text(empty, { x: "i", y: (lo + hi) / 2, text: () => "awaiting yield data", rotate: -90, fill: C.ink2, stroke: C.paper, strokeWidth: 6 }),
          Plot.text(turn ? [] : known, { x: "i", y: "mid", text: (c: Col) => c.mid!.toFixed(2), dx: 12, textAnchor: "start", fill: C.ink, fontWeight: 600, stroke: C.paper, strokeWidth: 3 }),
          Plot.axisX({ ticks: cols.map((c) => c.i), tickFormat: (_: number, k: number) => names[k], tickSize: 0, fill: C.ink, label: null,
            fontSize: 12, ...(turn ? { tickRotate: -90, textAnchor: "end", lineAnchor: "middle" } : {}) }),
        ],
      });
    }} />
  );
}
