"use client";

import { Plot } from "@/lib/plot";
import { Chart, day, flagSrc, monthOf, narrow, style, track } from "./charts";

type Deal = { id: string; project: string; country: string; award: string; fc: string | null; cod: string | null };
const MILESTONES = [["award", "Award"], ["fc", "Financial close"], ["cod", "Commercial operation"]] as const;
const ISO: Record<string, string> = { KSA: "sa", Oman: "om" };

/** One row per deal: a thin line from award to the last known milestone, a thick one over the financing period. */
export function DealTimeline({ deals, today }: { deals: Deal[]; today: string }) {
  const rows = deals.map((d) => ({ ...d, name: d.project.split(" (")[0], dates: MILESTONES.filter(([k]) => d[k]).map(([k]) => day(d[k]!)) }));
  type Row = (typeof rows)[number];
  const dots = rows.flatMap((r) => MILESTONES.filter(([k]) => r[k]).map(([k, kind]) => ({ name: r.name, country: r.country, kind, t: day(r[k]!) })));
  type Dot = (typeof dots)[number];
  const t0 = day(today);
  return (
    <Chart
      minHeight={26 * rows.length + 56}
      render={(w, C) => {
        const col = (c: string) => (c === "Oman" ? C.teal : C.amber);
        const ml = narrow(w) ? 108 : 120;
        return Plot.plot({
          width: w, height: 26 * rows.length + 56, marginLeft: ml, marginRight: 16, marginTop: 28, style,
          x: { type: "utc", label: null, grid: true, ticks: narrow(w) ? 4 : 8, tickFormat: (d: Date) => d.getUTCFullYear().toString(), inset: 8 },
          y: { domain: rows.map((r) => r.name), axis: null },
          marks: [
            // Flag, then the name left-aligned beside it, in the left margin
            Plot.image(rows.filter((r) => ISO[r.country]), { y: "name", frameAnchor: "left", dx: 8 - ml, src: (r: Row) => flagSrc(ISO[r.country]), width: 14, height: 14 }),
            Plot.text(rows, { y: "name", frameAnchor: "left", dx: 20 - ml, text: "name", textAnchor: "start", fill: C.ink }),
            Plot.ruleX([t0], { stroke: C.ink, strokeWidth: 1.5 }),
            Plot.text([t0], { x: (d: Date) => d, frameAnchor: "top", dy: -18, text: () => "Today", fill: C.ink, fontWeight: 650 }),
            Plot.ruleY(rows.filter((r) => r.dates.length > 1), {
              y: "name", x1: (r: Row) => r.dates[0], x2: (r: Row) => r.dates[r.dates.length - 1], stroke: (r: Row) => col(r.country), strokeOpacity: 0.45, strokeWidth: 2,
            }),
            Plot.ruleY(rows.filter((r) => r.fc), { y: "name", x1: (r: Row) => day(r.award), x2: (r: Row) => day(r.fc!), stroke: (r: Row) => col(r.country), strokeWidth: 4 }),
            Plot.dot(dots, {
              x: "t", y: "name", r: 5, symbol: (d: Dot) => (d.kind === "Commercial operation" ? "diamond" : "circle"),
              fill: (d: Dot) => (d.kind === "Award" ? C.paper : col(d.country)), stroke: (d: Dot) => (d.kind === "Award" ? col(d.country) : C.paper), strokeWidth: 2,
              channels: { Project: "name", Milestone: "kind", When: (d: Dot) => monthOf(d.t) },
              tip: { format: { x: false, y: false, symbol: false, fill: false, stroke: false, Project: true, Milestone: true, When: true } },
            }),
          ],
        });
      }}
    />
  );
}

type Plant = { project: string; sponsor: string; track: string; country: string; mw: number; iso?: string };

/** Lead sponsors ranked by awarded capacity; each project is one segment, coloured by its buying track. */
export function SponsorLeague({ plants }: { plants: Plant[] }) {
  const total = new Map<string, number>();
  for (const p of plants) total.set(p.sponsor, (total.get(p.sponsor) ?? 0) + p.mw);
  const order = [...total].sort((a, b) => b[1] - a[1]);
  // The sponsor's home flag, from the first of its plants that names one
  const named = order.map(([s]) => ({ s, iso: plants.find((p) => p.sponsor === s && p.iso)?.iso }));
  return (
    <Chart
      minHeight={34 * order.length + 40}
      render={(w, C) => {
        const ml = narrow(w) ? 150 : 172;
        return Plot.plot({
          width: w, height: 34 * order.length + 40, marginLeft: ml, marginRight: 60, style,
          x: { label: null, grid: true, nice: true, ticks: narrow(w) ? 3 : 5, tickFormat: (d: number) => `${d / 1000} GW` },
          y: { domain: order.map(([s]) => s), axis: null },
          marks: [
            Plot.image(named.filter((n) => n.iso), { y: "s", frameAnchor: "left", dx: 8 - ml, src: (n: { iso?: string }) => flagSrc(n.iso!), width: 16, height: 16 }),
            Plot.text(named, { y: "s", frameAnchor: "left", dx: 22 - ml, text: "s", textAnchor: "start", fill: C.ink }),
            Plot.barX(plants, Plot.stackX({
              y: "sponsor", x: "mw", fill: (d: Plant) => track(C, d.track, d.country), stroke: C.paper, strokeWidth: 2, insetTop: 6, insetBottom: 6,
              channels: { Project: "project", MWac: "mw" },
              tip: { format: { x: false, y: true, fill: false, Project: true, MWac: true } },
            })),
            Plot.text(order, { y: (d: [string, number]) => d[0], x: (d: [string, number]) => d[1], text: (d: [string, number]) => `${(d[1] / 1000).toFixed(1)} GW`, dx: 6, textAnchor: "start", fill: C.ink }),
            Plot.ruleX([0], { stroke: C.ink }),
          ],
        });
      }}
    />
  );
}
