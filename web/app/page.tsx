import Calculator, { type Preset } from "@/components/Calculator";
import ChapterNav from "@/components/ChapterNav";
import {
  ArrowChart, GulfMap, HistoryChart, LadderChart, PriceLadder, RiskMatrix, RoadmapChart, StepBridge, Waterfall, WhtbtChart,
} from "@/components/charts";
import { DealTimeline } from "@/components/Deals";
import { CaseChart, CurtailmentChart, OmanShare, PaidChart, ReturnSlope, SaudiPace, ScoreChart, TariffHeat } from "@/components/evidence";
import Exhibit, { type Source } from "@/components/Exhibit";
import { Flag, Icon, type IconName } from "@/components/Icon";
import ValueChain from "@/components/ValueChain";
import { cents, fix, pct } from "@/lib/format";
import data from "@/public/data/case.json";
import map from "@/public/data/map.json";
import type { ReactNode } from "react";

const REPO = "https://github.com/nightraven4545/Gulf-Solar";
const SITE = "https://gulf-solar-web.vercel.app";
const SOURCES = data.sources as Record<string, { publisher: string; title: string; date: string; url: string }>;
const src = (...ids: string[]): Source[] => [...new Set(ids)].map((id) => ({ id, url: SOURCES[id].url, title: `${SOURCES[id].publisher}: ${SOURCES[id].title}` }));
const cite = (id: string) => `${SOURCES[id].publisher}, ${SOURCES[id].title}`;

const CH = [
  { id: "record", label: "The record" },
  { id: "why", label: "Why bids are low" },
  { id: "thin", label: "What Oman already got" },
  { id: "oman", label: "What Oman lacks" },
  { id: "credit", label: "Credit and risk" },
  { id: "cost", label: "Forecasts" },
  { id: "next", label: "Plans and delivery" },
  { id: "frees", label: "What solar frees" },
  { id: "method", label: "Method" },
];
function Head({ id }: { id: string }) {
  const i = CH.findIndex((c) => c.id === id);
  return <h2 id={`${id}-h`}><span className="ch-n">{i + 1}</span>{CH[i].label}</h2>;
}

// Dates arrive as "2026-09" or "2026-09-16"
const when = (s: string) => new Date(`${`${s}-01`.slice(0, 10)}T00:00:00Z`);
const month = (s: string) => when(s).toLocaleDateString("en-GB", { month: "long", year: "numeric", timeZone: "UTC" });
const fullDate = (s: string) => when(s).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
const year = (s: string) => when(s).getUTCFullYear();
const num = (v: number, d = 0) => v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const signed = (v: number, d = 0) => v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d, signDisplay: "exceptZero" }).replace("-", "−");
/** A share with a true minus sign, for returns that can fall below zero. */
const ret = (v: number, d = 1) => pct(v, d).replace("-", "−");
const words = (xs: string[]) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`);
const median = (xs: number[]) => {
  const s = [...xs].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};
/** An amount with its unit as the roadmap records it. */
const qty = (v: number, unit: string) =>
  unit === "share" ? pct(v, 0) : unit === "per yr" ? pct(v, 2) : unit.startsWith("USD/") ? `USD ${v}/${unit.slice(4)}` : `${num(v, 1).replace(/\.0$/, "")} ${unit}`;
const img = (file: string) => data.images.find((i) => i.file === file)!;

function Photo({ file, caption, wide }: { file: string; caption: ReactNode; wide?: boolean }) {
  const i = img(file);
  return (
    <figure className={wide ? "photo wide" : "photo"}>
      <img src={`/img/${i.file}`} width={i.width} height={i.height} alt={i.alt} loading="lazy" decoding="async" />
      <figcaption>{caption} <span className="credit"><a href={i.source_url}>{i.credit}</a></span></figcaption>
    </figure>
  );
}

/** Three headline numbers under a chapter's finding: icon, number, one short line. */
function Takeaways({ items }: { items: [IconName, ReactNode, string][] }) {
  return (
    <ul className="takeaways">
      {items.map(([icon, v, line]) => <li key={line}><Icon name={icon} size={22} /><b>{v}</b><span>{line}</span></li>)}
    </ul>
  );
}

/** Method notes, caveats and second-order detail, closed so the chapter reads from its numbers. */
function Working({ children, title }: { children: ReactNode; title?: string }) {
  return (
    <details className="working">
      <summary>{title ?? "How this is worked out"}</summary>
      {title ? children : <div className="prose">{children}</div>}
    </details>
  );
}

/** Values on one shared scale: a dot for the base case, a line for the middle 80% of simulated draws. */
type Band = { label: string; base: number; low: number; high: number; tone?: string };
function Ranges({ rows, min, max, show, zero, label }: { rows: Band[]; min: number; max: number; show: (v: number) => string; zero?: boolean; label: string }) {
  const x = (v: number) => `${((v - min) / (max - min)) * 100}%`;
  return (
    <ul className="ranges" aria-label={label}>
      {rows.map((r) => (
        <li key={r.label} className={r.tone}>
          <span className="r-name">{r.label}</span>
          <b>{show(r.base)}</b>
          <span className="r-track" aria-hidden="true">
            {zero && <i className="r-zero" style={{ left: x(0) }} />}
            <i className="r-span" style={{ left: x(r.low), right: `calc(100% - ${x(r.high)})` }} />
            <i className="r-dot" style={{ left: x(r.base) }} />
          </span>
          <span className="r-pp"><span className="sr">P10 to P90: </span>{show(r.low)} to {show(r.high)}</span>
        </li>
      ))}
    </ul>
  );
}

const STREAM_ICON: Record<string, IconName> = { Tender: "deal", Regulation: "rules", Credit: "bank", Grid: "grid", Storage: "battery", Trade: "ship" };
const flagOf = (c: string) => ({ KSA: "sa", Oman: "om", UAE: "ae", Qatar: "qa" } as Record<string, string | undefined>)[c];

/** Column names short enough for a vertical waterfall; tables keep the full names. */
const SHORT: Record<string, string> = {
  "Single-axis trackers": "Trackers", "Balance of system, civils, freight": "BoS, civils, freight",
  "EPC margin, development, financing fees": "EPC and fees", "Cost before any return": "Cost before return",
  "Return on capital at the hurdle": "Return at hurdle", "Tax and Zakat": "Tax and Zakat",
  "Required at the hurdle WACC": "Required at hurdle", "Najran awarded tariff": "Najran bid",
};
/** Targets shown on the page; the table view and the CSV carry all of them. */
const TARGETS = ["KSA_GW273", "KSA_GW100", "KSA_GASCONV", "KSA_BESS48", "OMN_RE30", "OMN_CAP30", "OMN_BESS30", "OMN_SUBSIDY25"];
const STATUS: Record<string, string> = { "on pace": "On pace", behind: "Behind", missed: "Missed", met: "Met", replaced: "Replaced", unscored: "Not scored" };
const ROUND: Record<string, string> = { R7: "Round 7", R8: "Round 8", Oman: "Oman" };

export default function Page() {
  const h = data.headline;
  const u = data.uncertainty;
  const st = data.stress;
  const bt = data.backtest;
  const sys = data.system;
  const pl = data.plans;
  const meta = data.meta;
  const ms = data.mapStats;
  const tb = data.tariffBand;
  const om = data.omanRecord;
  const wf = Object.fromEntries(data.bridge.map((b) => [b.name, b.value]));
  const start = wf["IRENA global average 2025"];
  const real = wf["Najran, real equivalent"];
  const end = wf["Najran awarded tariff"];
  const gap = start - real;
  const shareSun = -(wf["Energy yield"] + wf["Capex"]) / gap;
  const shareRet = -wf["Return accepted (and life)"] / gap;
  const shareOm = 1 - shareSun - shareRet;
  const op = data.impact.operating;
  const ct = data.impact.contracted;
  const o = data.oman;
  const r7 = data.round7;
  const cr = data.credit;
  const dr = data.drivers;
  const rd = data.roadmap;
  const g = rd.grid;
  const tr = data.trade;
  const preset = Object.fromEntries(data.presets.map((p) => [p.key, p]));
  const ppaYears = preset.najran_bid.years;
  const ev = Object.fromEntries(rd.events.map((e) => [e.id, e]));
  const nowYear = year(meta.asOf);
  const planYear = year(ev.OMN_2031.date);
  const usd = (v: number) => `USD ${Math.round(v)}`;
  const disclosed = Math.round(h.capexDisclosed);

  // Facts read off the award list and the project map
  const najran = data.history.find((p) => p.id === "NAJRAN")!;
  const awardRound = h.najran.round.slice(1);
  const ksa = data.history.filter((p) => p.country === "KSA").sort((a, b) => a.t - b.t);
  const firstYear = Math.floor(ksa[0].t);
  const lower = ksa.filter((p) => p.tariff < h.tariff).at(-1)!; // the latest Saudi award below Najran
  const bidRound = r7.round.slice(1);
  const country = (c: string) => (c === "KSA" ? "Saudi Arabia" : c === "Region" ? "Region" : c);
  const exact = map.projects.filter((p) => p.exact).length;

  // Saudi Arabia against Oman, straight from the comparison table
  const cmp = Object.fromEntries(data.compare.map((c) => [c.label, c]));
  const rung = (r: string) => cr.ladder.findIndex((l) => l.rating === r);
  const showCmp = (v: string | number, unit: string) =>
    typeof v === "string" ? v
      : unit === "share" ? pct(v, Number.isInteger(Math.round(v * 1e4) / 100) ? 0 : 2)
      : unit === "USc/kWh" ? cents(v)
      : unit === "USD/kWac" ? `USD ${num(v)}/kWac`
      : `${num(v)} ${unit}`;

  // Chapter 3: what Ibri II was paid and what it earns
  const [ib, ib30, , , nj, nj30] = bt.returns;
  const ibriDeal = tr.deals.find((d) => d.id === "IBRI2")!;
  const najranGap = h.tariff / h.required - 1;
  const paid = [
    { plant: "Ibri II, Oman", name: "Implied by filed accounts", value: bt.implied, kind: "paid" as const, iso: "om" as const },
    { plant: "Ibri II, Oman", name: `Needed over ${ib30.years} years`, value: bt.needLife, kind: "need30" as const, iso: "om" as const },
    { plant: "Ibri II, Oman", name: `Needed over its ${bt.ppa}-year contract`, value: bt.needPpa, kind: "need" as const, iso: "om" as const },
    { plant: "Najran, Saudi Arabia", name: "Awarded", value: h.tariff, kind: "paid" as const, iso: "sa" as const },
    { plant: "Najran, Saudi Arabia", name: `Needed over its ${nj.years}-year contract`, value: h.required, kind: "need" as const, iso: "sa" as const },
  ];
  const deals = tr.deals;
  // Tenders only: the PIF track closes as portfolios, and some of its rows carry only a close date
  const closed = (c: string) => deals.filter((d) => d.country === c && d.months !== null && d.track !== "PIF").map((d) => d.months!);
  const [mKsa, mOman] = [median(closed("KSA")), median(closed("Oman"))];
  const dealSources = deals.flatMap((d) => d.sources.split(";"));

  // Chapter 4: today's terms, the design and the stress on each
  const odds = (v: number | null) => pct(v!, v! > 0.99 && v! < 1 ? 1 : 0);
  const cases = [
    { label: "Today: 500 MW, 20 years", value: h.omanCommercial, low: u.today.low, high: u.today.high, kind: "oman" as const },
    { label: "1 GW lots", value: h.omanScale, kind: "oman" as const },
    { label: `1 GW lots, ${ppaYears}-year contracts`, value: h.omanDesign, low: u.design.low, high: u.design.high, kind: "focus" as const },
    { label: "The same, if large plants save no O&M", value: st.designNoOmGain, low: u.noOmGain.low, high: u.noOmGain.high, kind: "stress" as const },
    { label: "And at today's module price and freight", value: st.designNowNoOm, kind: "stress" as const },
  ];
  const gapOf = Object.fromEntries(o.gap.map((x) => [x.name, x.value]));
  const designed = gapOf["Capex and scale"] + gapOf["Contract tenor"];
  const gapAll = h.omanCommercial - gapOf["KSA at hurdle returns"];
  let at = gapOf["KSA at hurdle returns"];
  const gapSteps = [
    { name: "Saudi plant", from: 0, to: at, kind: "total" as const },
    ...([["Weaker sun", "Resource", "step"], ["Financing and tax", "Financing and tax", "step"], ["Smaller plants", "Capex and scale", "design"], ["Shorter contracts", "Contract tenor", "design"]] as const)
      .map(([name, key, kind]) => ({ name, from: at, to: (at += gapOf[key]), kind })),
    { name: "Omani plant", from: 0, to: h.omanCommercial, kind: "total" as const },
  ];

  // Najran's required tariff, built up from what it costs
  let run = 0;
  const vc = data.valueChain;
  const parts = vc.parts.map((p) => ({ name: p.name, x1: run, x2: (run += p.value), kind: "part" as const }));
  const vcSteps = [
    ...parts,
    { name: "Cost before any return", x1: 0, x2: h.preFin, kind: "total" as const },
    { name: "Return on capital at the hurdle", x1: h.preFin, x2: h.preFin + vc.ret, kind: "hurdle" as const },
    { name: "Tax and Zakat", x1: h.preFin + vc.ret, x2: h.required, kind: "hurdle" as const },
    { name: "Required at the hurdle WACC", x1: 0, x2: h.required, kind: "total" as const },
    { name: "Najran awarded tariff", x1: 0, x2: h.tariff, kind: "bid" as const },
  ];
  const gulf = data.supply.byStage;

  // What has to be true
  const lives = data.whtbt.lives;
  const wt = lives.flatMap(([life, ...v]) => data.whtbt.waccs.map((w, j) => ({ life: `${life} years`, wacc: w, capex: v[j] })));
  const best = lives[lives.length - 1][1];
  const hIdx = data.whtbt.waccs.findIndex((w) => Math.abs(w - h.wacc) < 1e-9);
  const hole = h.capexDisclosed - lives[0][hIdx + 1];

  // Shapley bridge
  const steps = ["Energy yield", "Return accepted (and life)", "Capex", "O&M"].map((k) => ({ k, v: wf[k] })).sort((a, b) => a.v - b.v);
  const orders = steps.reduce((n, _, i) => n * (i + 1), 1);
  let lvl = start;
  const bridge = [
    { name: "IRENA global average", y1: 0, y2: start, kind: "end" as const },
    ...steps.map(({ k, v }) => ({ name: k.replace(" (and life)", ""), y1: lvl + v, y2: (lvl += v) - v, kind: "step" as const })),
    { name: "Najran, real", y1: 0, y2: real, kind: "end" as const },
    { name: "Flat nominal basis", y1: real, y2: end, kind: "basis" as const },
    { name: "Najran tariff", y1: 0, y2: end, kind: "end" as const },
  ];

  // Credit
  const moodys = (r: string) => cr.ratings.filter((x) => x.agency === "Moody's" && x.rating === r).map((x) => x.entity);
  const ksaRating = String(cmp["Sovereign rating (Moody's)"].ksa);
  const omanRating = String(cmp["Sovereign rating (Moody's)"].oman);
  const down = cr.ladder[rung(omanRating) + 1];
  const rungs = cr.ladder.map((l) => ({
    rating: l.rating, tariff: l.tariff, who: words(moodys(l.rating)),
    side: l.rating === ksaRating ? ("ksa" as const) : l.rating === omanRating ? ("oman" as const) : ("" as const),
  }));
  const parties = ["buyer", "sponsor", "lender", "government"] as const;
  const ksaRisks = cr.matrix.filter((m) => m.market === "KSA");
  const alike = ksaRisks.filter((k) => {
    const x = cr.matrix.find((m) => m.market === "Oman" && m.risk === k.risk);
    return x && parties.every((p) => x[p] === k[p]);
  }).length;
  const curtailment = cr.matrix.find((m) => m.market === "Oman" && m.risk === "Curtailment");
  const saudiNames = [country("KSA"), String(cmp.Buyer.ksa)];

  // Forecasts: what changed since Najran, and every dated forecast
  const rates = dr.rates;
  const scen = dr.scenarios;
  const [calm, shut] = [scen[0], scen[scen.length - 1]];
  const inBridge = scen.find((s) => Math.abs(s.tariff - dr.r8Now) < 1e-9);
  const ksaSteps = dr.bridge.slice(1).sort((a, b) => b.delta! - a.delta!);
  const omanStart = dr.omanBridge[0].value;
  const span = Math.max(dr.r8Now - dr.bridge[0].value, dr.omanNow - omanStart);
  const bridgeRows = (b: typeof dr.bridge) => b.map((s) => [s.step, fix(s.value, 4), s.delta === null ? "" : fix(s.delta, 4)]);
  const err = r7.r6Error;
  const calls = [
    ...bt.round6.filter((r) => r.mw).map((r) => ({ group: `Round ${awardRound}, back-test`, site: r.site, low: null, mid: r.predicted, high: null, actual: r.actual })),
    ...data.scorecard.map((s) => ({ group: s.round === "Oman" ? "Oman" : ROUND[s.round], site: s.project, low: s.low, mid: s.mid, high: s.high, actual: s.actual })),
  ];
  const kamil = data.scorecard.find((s) => s.id === "ALKAMIL2")!;
  const pending = data.scorecard.filter((s) => s.mid === null).map((s) => s.project);
  const r7Low = Math.min(...r7.sites.map((s) => s.low)), r7High = Math.max(...r7.sites.map((s) => s.high));

  // Plans and delivery
  const T = Object.fromEntries(pl.targets.map((t) => [t.id, t]));
  const [t100, t130, t273, re30] = [T.KSA_GW100, T.KSA_GW130, T.KSA_GW273, T.OMN_RE30];
  const built = [
    { year: t273.baseYear!, gw: t273.base! }, { year: t273.actualYear!, gw: t273.actual! },
    { year: t100.baseYear!, gw: t100.base! }, { year: t100.actualYear!, gw: t100.actual! },
  ];
  const pace = { year: t100.year, gw: t100.actual! + t100.achieved! * (t100.year - t100.actualYear!) };
  const mix30 = pl.mix.find((m) => m.year === t100.year)!;
  const flat = pl.mix.filter((m) => m.printed <= 0.1).at(-1)!;
  const sub25 = T.OMN_SUBSIDY25;
  const paceOf = (t: (typeof pl.targets)[number]) =>
    t.needed !== null && t.achieved !== null ? `${num(t.achieved, 1).replace(/\.0$/, "")} against ${num(t.needed, 1).replace(/\.0$/, "")}` : "";
  const amount = (v: number | null, t: (typeof pl.targets)[number]) => (v === null ? "" : t.unit === "OMR m" ? `OMR ${num(v)}m` : `${num(v, v % 1 && v < 100 ? 1 : 0)}${t.unit.startsWith("%") ? "%" : ` ${t.unit}`}`);

  // Oman's bulk tariff as month by hour blocks, weekday bands
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const hour = (s: string) => Number(s.slice(0, 2));
  const bands = pl.bst.bands.map((b, k) => ({ ...b, k })).filter((b) => !b.name.startsWith("Weekend"));
  const blocks = pl.bst.months.flatMap((m, i) => bands.flatMap((b) => b.hours.split(";").flatMap((r) => {
    const [a, z] = r.split("-");
    const [from, to] = [hour(a), hour(z) + 1];
    const cut = from < to ? [[from, to]] : [[from, 24], [0, to]]; // a band past midnight wraps to the start of the day
    return cut.map(([f, t]) => ({ month: MONTHS[i], from: f, to: t, value: m[b.k], band: b.name }));
  })));
  const peakRow = pl.bst.months[5], [offK, nightK] = [bands[0].k, bands[1].k];
  const flatMonths = pl.bst.months.filter((m) => new Set(m).size === 1).length;

  // The roadmap, windowed around today so the dense months stay legible
  const reach = 2 * 365.25 * 864e5; // two years either side of today, in ms
  const inWindow = (d: string) => Math.abs(when(d).getTime() - when(meta.asOf).getTime()) <= reach;
  const shown = rd.events.filter((e) => inWindow(e.date));
  const outside = rd.events.filter((e) => !inWindow(e.date));
  const streams = [...rd.events.reduce((m, e) => m.set(e.stream, (m.get(e.stream) ?? 0) + 1), new Map<string, number>())].sort((a, b) => b[1] - a[1]).map(([s]) => s);
  const label = (e: (typeof rd.events)[number]) => (e.value !== null && e.unit ? qty(e.value, e.unit) : "");
  const ahead = rd.events.filter((e) => e.status === "planned" && when(e.date) >= when(meta.asOf.slice(0, 7))).sort((a, b) => a.t - b.t);

  // What solar frees
  const brent = tr.oil.brent;
  const peakMonth = month(ev.BRENT_PEAK.date);
  const impactSeries = ["Tariffs paid", `Oil value at Brent USD ${brent.base} (base case)`, `at USD ${brent.nov26} (${month(brent.nov26Date)})`, `at USD ${brent.peak} (${peakMonth} peak)`];
  const fleets = tr.oil.rows.map((r, i) => ({ ...r, f: [op, ct][i], name: `${r.fleet}, ${[op, ct][i].gw.toFixed(1)} GW` }));
  const nama = tr.nama;
  const gas = tr.gas;
  const link = tr.link;
  const hydrom = tr.hydrom;
  const linkCents = link.valueUsdm / link.twh / 10;

  // Image credits, one line per licence, for the pictures this page shows
  const shownImages = data.images.filter((i) => i.subject !== "lng-carrier");
  const credits = [...shownImages.filter((i, k, a) => a.findIndex((j) => j.source_url === i.source_url) === k)
    .reduce((m, i) => m.set(`${i.credit}|${i.license}`, [...(m.get(`${i.credit}|${i.license}`) ?? []), i]), new Map<string, typeof data.images>())];
  // The hero comes in several widths of one scene; the widest is the fallback src
  const heroes = data.images.filter((i) => i.subject === "shuaibah-hero").sort((a, b) => b.width - a.width);
  const hero = heroes[0];
  const sat = data.images.flatMap((i) => {
    const p = map.projects.find((q) => q.id === i.subject);
    // The Manah picture shows both plants, and no source says which block is which
    return p ? [{ i, p: p.id === "MANAH1" ? { ...p, project: "Manah I and II", mw: 2 * p.mw } : p }] : [];
  });

  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <header className="bar">
        <div className="wrap">
          <strong><a href={SITE}>Gulf solar tariffs</a></strong>
          <nav aria-label="Downloads">
            <a href="/downloads/NREP_Tariff_Replicability.pdf">Deck (PDF)</a>
            <a href="/downloads/NREP_Tariff_LCOE_Model.xlsx">Model (Excel)</a>
            <a href="/downloads/NREP_onepager.pdf">One-pager</a>
            <a href={REPO}>Code and data</a>
          </nav>
          <a className="dl-jump" href="#downloads">Downloads</a>
        </div>
      </header>
      <ChapterNav chapters={CH} />

      <main id="main">
        <section className="hero" aria-labelledby="answer">
          <img className="hero-img" src={`/img/${hero.file}`} srcSet={heroes.map((i) => `/img/${i.file} ${i.width}w`).join(", ")} sizes="100vw"
            width={hero.width} height={hero.height} alt={hero.alt} fetchPriority="high" decoding="async" />
          <div className="hero-body wrap">
            <div className="hero-lede">
              <p className="award">
                {h.tariff.toFixed(5)}
                <span className="unit">US cents per kWh for {najran.project}, awarded {month(h.najran.date)}: the lowest Saudi solar award since {lower.project} at {cents(lower.tariff)} in {Math.floor(lower.t)}</span>
              </p>
              <h1 id="answer">At its first large solar plant, Oman already got a Saudi-style thin return. What it lacks is Saudi contract design.</h1>
              <p className="dek">
                Can Oman buy solar as cheaply as Saudi Arabia? At commercial returns its solar costs slightly more than gas today, and 1 GW lots
                with {ppaYears}-year contracts would make it clearly cheaper.
              </p>
              <p className="byline">By <a href="https://github.com/nightraven4545">Shreshtha</a> and <a href="https://github.com/DogInfantry">Anklesh</a>, {fullDate(meta.asOf)}</p>
              <p className="cta">
                <a className="primary" href="#thin">See the case for Oman</a>
                <a href="#calculator">Try the calculator</a>
                <a href="/downloads/NREP_Tariff_Replicability.pdf">Read the deck</a>
              </p>
            </div>
            <ul className="findings">
              <li>
                <Flag iso="om" size={22} />
                <span>
                  <b>The thin return is already there</b>
                  Ibri II&apos;s price, implied by filed accounts, is {cents(bt.implied)}: {pct(-bt.gapPpa, 0)} below what a commercial return needs. It earns{" "}
                  {ret(ib.irr)} a year over its {ib.years}-year contract. Najran earns {ret(nj.irr)} over {nj.years}.
                </span>
              </li>
              <li>
                <Icon name="rules" size={22} />
                <span>
                  <b>The contract design is not</b>
                  Design here means lot size and contract length. On today&apos;s terms Oman&apos;s solar needs {cents(h.omanCommercial)} against{" "}
                  {cents(h.gas)} of gas fuel. 1 GW lots, already begun, and {ppaYears}-year contracts take it to {cents(h.omanDesign)}.
                </span>
              </li>
              <li>
                <Icon name="risk" size={22} />
                <span>
                  <b>The weakest point</b>
                  The thin return rests on one plant awarded in {year(ibriDeal.award)}. If it runs {ib30.years} years, it earns {ret(ib30.irr)}.{" "}
                  <a href="#limits">What else could be wrong</a>
                </span>
              </li>
            </ul>
          </div>
          <p className="hero-credit">{hero.credit}</p>
        </section>

        <section className="wrap kpis bento" aria-label="Headline figures with their ranges">
          <div className="kpi dark wide">
            <Flag iso="om" label="Oman" />
            <h2>What Oman&apos;s solar needs against what gas costs</h2>
            <Ranges label="US cents per kWh, base case and P10 to P90" min={1.9} max={3.4} show={cents} rows={[
              { label: "Solar today", ...u.today }, { label: "Gas fuel", ...u.gas, tone: "gas" }, { label: `1 GW, ${ppaYears} years`, ...u.design, tone: "focus" }]} />
            <p>Dot: base case at commercial returns. Line: the middle 80% of simulated draws. The base sits near the low end because costs have more room to rise than to fall.</p>
          </div>
          <div className="kpi">
            <Flag iso="om" />
            <p className="kpi-v">USD {Math.round(u.saveDesign.base)}<small>m a year</small></p>
            <p>by {planYear}, from scale and contract length on solar not yet contracted. P10 to P90: {Math.round(u.saveDesign.low)} to {Math.round(u.saveDesign.high)}.</p>
          </div>
          <div className="kpi">
            <Flag iso="om" />
            <p className="kpi-v">{odds(u.todayBeatsGas.above0)}<Icon name="arrow" size={26} label="rises to" />{odds(u.designBeatsGas.above0)}</p>
            <p>of simulated draws in which solar beats gas: on today&apos;s terms, then with 1 GW lots and {ppaYears}-year contracts. It is {odds(u.noOmGainBeatsGas.above0)} if large plants save nothing on O&amp;M.</p>
          </div>
          <div className="kpi">
            <Flag iso="om" />
            <p className="kpi-v">{cents(st.designNoOmGain)}</p>
            <p>the same design if large plants save nothing on O&amp;M, against {cents(h.gas)} of gas fuel. Add today&apos;s module price and freight and it is {cents(st.designNowNoOm)}.</p>
          </div>
          <div className="kpi">
            <Flag iso="om" />
            <p className="kpi-v">USD {Math.round(o.moves[1].usdm)}<small>m a year</small></p>
            <p>is the part still open: contract length. Nama PWP has already begun 1 GW lots, which carry the other {Math.round(o.moves[0].usdm)}.</p>
          </div>
          <div className="kpi wide">
            <h2>What each plant earns at its own price</h2>
            <Ranges label="Return a year before debt and after tax, base case and P10 to P90" min={-0.02} max={0.045} zero show={(v) => ret(v)} rows={[
              { label: `Najran, ${nj.years} years`, ...u.najranIrr, tone: "ksa" }, { label: `Ibri II, ${ib.years} years`, ...u.ibriIrr }, { label: `Ibri II, ${ib30.years} years`, ...u.ibriIrr30 }]} />
            <p>Before debt and after tax. Ibri II is priced from its owner&apos;s filed accounts, not from its contract.</p>
          </div>
        </section>

        <section className="chapter" id="record" aria-labelledby="record-h">
          <div className="wrap">
            <Head id="record" />
            <div className="split">
              <div>
                <p className="finding">
                  Saudi Arabia&apos;s {tb.year} solar awards cleared at {pct(tb.low / h.irena, 0)} to {pct(tb.high / h.irena, 0)} of IRENA&apos;s global
                  average cost of solar power.
                </p>
                <Takeaways items={[
                  ["solar", <>{h.contractedGw.toFixed(0)}<small>GW</small></>, `of utility solar contracted by Saudi Arabia since ${firstYear}`],
                  ["trend", tb.count, `Saudi awards in ${tb.year}, none above ${pct(tb.high / h.irena, 0)} of IRENA's average`],
                  ["globe", <>{om.gw}<small>GW</small></>, `bought by Oman since ${om.since}, in ${om.mw} MW plants`],
                ]} />
                <p className="lead prose">
                  Every Saudi plant sells to one state buyer at a flat price for {ppaYears} years or more. Oman&apos;s buyer does not publish its
                  prices; the one shown here is implied by filed accounts.
                </p>
              </div>
              <div className="fig">
                <Exhibit id="history" file="saudi-solar-tariffs.csv"
                  title={`All ${tb.count} Saudi solar awards of ${tb.year} cleared between ${tb.low.toFixed(2)} and ${tb.high.toFixed(2)}¢, against IRENA's ${h.irena.toFixed(1)}¢ global average`}
                  sub="Each dot is an award, in US cents per kWh, flat for the contract term; the ring is implied, not published"
                  note={`model Tracker, Engine and Backtest tabs; ${cite("S21")} (real LCOE for plants commissioned that year)`}
                  sources={src("S14", "S21", "S43")}
                  table={{ columns: ["Project", "Country", "Track", "Awarded", "MWac", "US¢/kWh"], rows: [
                    ...data.history.map((p) => [p.project, country(p.country), p.track, p.date, p.mw, fix(p.tariff, 5)]),
                    ["Ibri II (implied by filed accounts)", "Oman", "IPP tender", ibriDeal.award, ibriDeal.mw, fix(bt.implied, 2)]] }}>
                  <p className="legend">
                    <span><i style={{ background: "var(--amber)" }} />SPPC tender</span>
                    <span><i style={{ background: "var(--blue)" }} />PIF bilateral</span>
                    <span><i style={{ background: "var(--grey)" }} />UAE and Qatar tenders</span>
                    <span><i className="ring" />Oman, implied</span>
                  </p>
                  <HistoryChart points={data.history} irena={h.irena} irenaKsa={h.irenaKsa}
                    implied={{ project: "Ibri II", t: year(ibriDeal.award) + 0.2, tariff: bt.implied }} />
                </Exhibit>
              </div>
            </div>

            <div id="map">
              <Exhibit id="yield-map" file="yield-and-projects.csv"
                title={`Sun is not Oman's problem: its plants give only ${pct(1 - Number(cmp.Energy.oman) / Number(cmp.Energy.ksa), 0)} less output than Najran, one of Saudi Arabia's best sites`}
                sub={`Every tendered solar plant in both countries, over single-axis tracker yield. Najran's site beats ${pct(ms.najranBeats, 0)} of Saudi Arabia for sun; Oman's Ibri would beat ${pct(ms.ibriBeatsSau, 0)} of it. In all, ${exact} of the ${map.projects.length} positions were checked on satellite images, and white-edged circles sit near the closest town. Squares are factories. Select a mark, or pick a plant from the list, for its tariff, sponsor and site yield. Plants that share a town are drawn side by side. Yields are modelled at the tracker's coordinates.`}
                note={`${cite("S35")} at ${ms.cells} grid points; projects, tariffs and factories from the model's Tracker, Engine and Supply_chain tabs; borders from Natural Earth; base map from OpenFreeMap`}
                sources={src("S35", "S14", "S66", "S207", "S210", "S211", "S212")}
                table={{ columns: ["Project", "Country", "MWac", "Status", "Position", "Yield kWh/kWp", "US¢/kWh"],
                  rows: map.projects.map((p) => [p.project, country(p.country), p.mw, p.status, p.exact ? "on satellite image" : "approximate", p.yield ? fix(p.yield, 0) : "", p.tariff ? fix(p.tariff, 3) : p.implied ? `${fix(p.implied, 2)} implied` : ""]) }}>
                <GulfMap />
              </Exhibit>
            </div>

            <Working title={`From space: ${sat.length} of the sites on the map`}>
              <div className="space">
              <div className="space-scroll" role="region" aria-label="Satellite views of the plants" tabIndex={0}>
                <ul>
                  {sat.map(({ i, p }) => (
                    <li key={i.file}>
                      <figure>
                        <img src={`/img/${i.file}`} width={i.width} height={i.height} alt={i.alt} loading="lazy" decoding="async" />
                        <figcaption>
                          <Flag iso={flagOf(p.country)} label={country(p.country)} /><b>{p.project}</b>
                          <span>{num(p.mw)} MW</span>
                        </figcaption>
                      </figure>
                    </li>
                  ))}
                </ul>
              </div>
              <p className="credit">{sat[0].i.credit}</p>
              </div>
            </Working>
          </div>
        </section>

        <section className="chapter" id="why" aria-labelledby="why-h">
          <div className="wrap">
            <Head id="why" />
            <div className="split">
              <div>
                <p className="finding">
                  Sunshine and capex explain {pct(shareSun, 0)} of Najran&apos;s discount to the global average and O&amp;M {pct(shareOm, 0)}; {pct(shareRet, 0)} is the low return its sponsor accepts.
                </p>
                <Takeaways items={[
                  ["plant", cents(h.preFin), "to build and run Najran per kWh, before any return"],
                  ["money", cents(h.left), `left for lenders, equity and tax from the ${cents(h.tariff)} bid`],
                  ["bank", ret(h.irr), `return before debt at the average disclosed cost, against an assumed ${pct(h.kd, 2)} cost of debt at award`],
                ]} />
                <Photo file="cm-kapsarc-pv.jpg"
                  caption={`Fixed-tilt panels at the KAPSARC solar park in Riyadh. Modules make up ${pct(vc.parts[0].value / h.preFin, 0)} of what Najran costs to build and run.`} />
              </div>
              <div className="fig">
                <Exhibit id="cost-stack" file="najran-cost-stack.csv"
                  title={`Najran costs ${cents(h.preFin)} to build and run; its ${cents(h.tariff)} bid leaves almost nothing for lenders, equity and tax`}
                  sub="US cents per kWh. Cost before return is lifetime capex and O&M over lifetime energy, undiscounted"
                  note="model Value_chain tab; Najran at base capex, split by the bottom-up shares on the Capex tab"
                  sources={src("S43", "S18", "S20", "S51", "S52", "S53", "S54")}
                  table={{ columns: ["Slice", "US¢/kWh"], rows: [
                    ...vc.parts.map((p) => [p.name, fix(p.value, 3)]),
                    ["Return on capital at the hurdle", fix(vc.ret, 3)], ["Tax and Zakat", fix(vc.tax, 3)],
                    ["Required at the hurdle", fix(h.required, 3)], ["Najran awarded tariff", fix(h.tariff, 5)]] }}>
                  <Waterfall steps={vcSteps.map((v) => ({ name: SHORT[v.name] ?? v.name, from: v.x1, to: v.x2, kind: v.kind === "part" ? ("step" as const) : v.kind }))}
                    bracket={{ from: SHORT["Return on capital at the hurdle"], to: SHORT["Tax and Zakat"], label: `${cents(vc.ret + vc.tax)} at a hurdle` }} />
                </Exhibit>
              </div>
            </div>

            <div className="pair">
              <Exhibit fold id="what-has-to-be-true" file="what-has-to-be-true.csv"
                title={`No plant life or return in reach gets Najran to its disclosed cost: ${lives[lives.length - 1][0]} years at a ${pct(data.whtbt.waccs[0], 0)} WACC supports ${usd(best)}/kWac, against USD ${disclosed}`}
                sub={`Capex at which Najran's tariff earns each WACC, after tax. At the ${pct(h.wacc)} hurdle over ${lives[0][0]} years the hole is ${usd(hole)}/kWac, about ${usd((hole * data.whtbt.mw) / 1000)}m on Najran's ${(data.whtbt.mw / 1000).toFixed(1)} GW`}
                note={`model Value_chain tab; lives beyond ${ppaYears} years assume the contract is extended at the same tariff`}
                sources={src("S43")}
                table={{ columns: ["Life (years)", ...data.whtbt.waccs.map((w) => `WACC ${pct(w)}`)], rows: lives.map(([l, ...v]) => [l, ...v.map((x) => fix(x, 0))]) }}>
                <p className="legend">
                  {lives.map(([l], i) => <span key={l}><i style={{ background: ["var(--grey)", "var(--blue)", "var(--amber)"][i] }} />{l}-year life</span>)}
                  <span>Dashed line: disclosed cost</span>
                </p>
                <WhtbtChart points={wt} disclosed={disclosed} hurdle={h.wacc} />
              </Exhibit>

              <Exhibit fold id="irena-bridge" file="irena-to-najran-bridge.csv"
                title={`Of the USD ${gap.toFixed(0)}/MWh gap from IRENA's global average to Najran, accepted return explains ${(-wf["Return accepted (and life)"]).toFixed(0)}, energy yield ${(-wf["Energy yield"]).toFixed(0)}, capex ${(-wf["Capex"]).toFixed(0)} and O&M ${(-wf["O&M"]).toFixed(0)}`}
                sub={`USD/MWh on IRENA's basis (real, per kWdc, before tax). Each bar is the driver's average effect over all ${orders} orders of change (Shapley)`}
                note={`model Bridge tab; ${cite("S21")}`}
                sources={src("S21", "S14")}
                table={{ columns: ["Step", "USD/MWh"], rows: data.bridge.map((b) => [b.name, fix(b.value, 2)]) }}>
                <Waterfall unit="USD/MWh" digits={1} steps={bridge.map((b) => ({
                  name: b.name, from: b.kind === "end" ? 0 : b.kind === "basis" ? b.y1 : b.y2, to: b.kind === "step" ? b.y1 : b.y2,
                  kind: b.name === "Najran tariff" ? ("bid" as const) : b.kind === "end" ? ("total" as const) : ("step" as const) }))} />
              </Exhibit>
            </div>

            <Exhibit fold id="value-chain" file="value-chain.csv"
              title={"The Gulf makes polysilicon and trackers today; wafers, cells and modules are only announced, and most of the tariff is earned after the hardware lands"}
              sub={`Share of the tariff Najran needs at commercial returns, by who earns it, with the plants and owners behind each step. Polysilicon and wafers are paid for inside the module price. ${data.supply.rows.filter((r) => r.note && r.gw).map((r) => `${r.plant}: ${r.note}`).join(". ")}.`}
              note="model Supply_chain and Value_chain tabs"
              sources={src(...data.supply.rows.flatMap((r) => r.sources?.split(";") ?? []))}
              table={{ columns: ["Step", "Plant or party", "Place", "Country", "Owner", "GW a year", "Status", "Share of tariff"],
                rows: data.supply.rows.map((r) => [r.stage, r.plant, r.place ?? "", country(r.country), r.owner ?? "", r.gw ?? "", r.status, r.share === null ? "" : pct(r.share)]) }}>
              <ValueChain rows={data.supply.rows} />
            </Exhibit>
            <Working title="From space: Oman's polysilicon plant, before and after">
              <div className="before-after">
              <Photo file="s2-SOHAR-2023.jpg" caption="Sohar free zone, March 2023: open ground beside a small solar field." />
              <Photo file="s2-SOHAR.jpg"
                caption={`The same ground in December 2026, with the polysilicon plant that could feed ${gulf[0].operating} GW of modules a year at full output. Google Maps lists United Solar at the block's northern edge, and the build dates fit.`} />
              </div>
            </Working>
          </div>
        </section>

        <section className="chapter" id="thin" aria-labelledby="thin-h">
          <div className="wrap">
            <Head id="thin" />
            <div className="split">
              <div>
                <p className="finding">
                  At its first large solar plant, Oman already got a Saudi-style thin return: the price implied by filed accounts
                  is {pct(-bt.gapPpa, 0)} below what a commercial return needs.
                </p>
                <Takeaways items={[
                  ["money", cents(bt.implied), `Ibri II's price, implied by filed accounts: revenue over the ${num(bt.gwh)} GWh Nama PWP bought in 2025`],
                  ["trend", ret(ib.irr), `a year over its ${ib.years}-year contract; Najran earns ${ret(nj.irr)} over ${nj.years}`],
                  ["clock", ret(ib30.irr), `a year if Ibri II runs ${ib30.years} years, as its owner's depreciation implies`],
                ]} />
                <Photo file="s2-IBRI2-wide.jpg"
                  caption={`Ibri II, ${num(ibriDeal.mw)} MW, awarded in ${month(ibriDeal.award)}. It is the only Omani solar plant with filed accounts.`} />
              </div>
              <div className="fig">
                <Exhibit id="back-test" file="ibri-ii-back-test.csv"
                  title={`Ibri II was paid ${pct(-bt.gapPpa, 0)} less than a commercial return needs, much as Najran was awarded ${pct(-najranGap, 0)} below it`}
                  sub={`US cents per kWh; Ibri II's price is implied by its owner's audited revenue, not read from its contract. The plant is an operating lease, so revenue may be straight-lined and may hold small non-energy items. Needed prices use each plant's own cost, output, O&M and cost of debt.`}
                  note="model Backtest and Value_chain tabs, from ACWA Power's audited accounts and Nama PWP's annual report"
                  sources={src("S115", "S114", "S84", "S14", "S43")}
                  table={{ columns: ["Plant", "Measure", "US¢/kWh"], rows: paid.map((p) => [p.plant, p.name, fix(p.value, 3)]) }}>
                  <PaidChart rows={paid} gaps={{ "Ibri II, Oman": `${pct(-bt.gapPpa, 0)} below need`, "Najran, Saudi Arabia": `${pct(-najranGap, 0)} below need` }} />
                </Exhibit>
              </div>
            </div>

            <div className="split">
              <div>
                <aside className="weak" aria-labelledby="weak-h">
                  <h3 id="weak-h"><Icon name="risk" size={24} />The weakest point</h3>
                  <p>
                    This is one plant, awarded in {year(ibriDeal.award)}, and priced from its accounts. Over {ib30.years} years it earns {ret(ib30.irr)}, which
                    is {(ib30.spread * 100).toFixed(1)} points above the US Treasury of its award date. Najran over the same life
                    sits {(-nj30.spread * 100).toFixed(1)} points below its own. On that view Saudi returns are still thinner.
                  </p>
                  <p>
                    If Oman&apos;s next bidders accepted Ibri II&apos;s {ib30.years}-year return, a 500 MW plant on today&apos;s terms would
                    price at {bt.thinToday[0].toFixed(2)} to {cents(bt.thinToday[1])} and already beat gas. Design would still take off about
                    half a cent, to {bt.thinGw[0].toFixed(2)} to {cents(bt.thinGw[1])}.
                  </p>
                </aside>
                <Working>
                  <p>
                    The needed price uses Ibri II&apos;s own cost of USD {ib.capex}/kWac, its output of {num(bt.energy)} kWh/kWac, O&amp;M of
                    USD {ib.opex}/kWac from its {year(meta.asOf) - 2} and {year(meta.asOf) - 1} accounts, and its filed cost of debt. The owner depreciates it over
                    about {Math.round(bt.depLife)} years. Longer lives assume the same price after the contract, which nobody has promised.
                  </p>
                  <p>Returns leave out what sponsors earn on fees, O&amp;M contracts and refinancing.</p>
                </Working>
              </div>
              <div className="fig">
                <Exhibit id="returns" file="returns-against-treasury.csv"
                  title={`Over their contracts both plants earn about ${Math.abs(ib.spread * 100).toFixed(0)} points less than the US Treasury; over ${ib30.years} years only Ibri II clears it`}
                  sub="Return before debt and after tax, measured from the US 10-year yield in each plant's award period"
                  note="model Backtest tab"
                  sources={src("S115", "S114", "S84", "S14", "S50", "S129")}
                  table={{ columns: ["Case", "US¢/kWh", "Years", "Return", "US 10-year at award", "Points above it"],
                    rows: bt.returns.map((r) => [r.case, fix(r.price, 3), r.years, ret(r.irr, 2), pct(r.ust, 2), signed(r.spread * 100, 1)]) }}>
                  <ReturnSlope left="Over the contract" right={`If it runs ${ib30.years} years`} rows={[
                    { plant: "Ibri II", iso: "om", short: ib.spread, long: ib30.spread, irrShort: ib.irr, irrLong: ib30.irr },
                    { plant: "Najran", iso: "sa", short: nj.spread, long: nj30.spread, irrShort: nj.irr, irrLong: nj30.irr }]} />
                </Exhibit>
              </div>
            </div>

            <Exhibit fold id="deal-timeline" file="solar-deals.csv"
              title={`Closing speed is not the gap: from award to financial close, tenders take a median ${mKsa} months in Saudi Arabia and ${mOman} in Oman`}
              sub={`Award, financial close and commercial operation for each deal with a published date; the medians rest on ${closed("KSA").length} Saudi and ${closed("Oman").length} Omani tenders. The thick segment is the time to financial close.`}
              note="model Deals data, from the lender and sponsor announcements cited"
              sources={src(...dealSources)}
              table={{
                columns: ["Project", "Country", "MWac", "Awarded", "Financial close", "Commercial operation", "Months to close", "Debt USD m", "Debt USD/kW", "EPC contractor", "Lenders"],
                rows: deals.map((d) => [d.project, country(d.country), d.mw, d.award, d.fc ?? "", d.cod ?? "", d.months ?? "", d.debtUsdm ?? "", d.debtPerKw ?? "", d.epc ?? "", d.lenders ?? ""]),
              }}>
              <p className="legend">
                <span><i style={{ background: "var(--amber)" }} />Saudi Arabia</span>
                <span><i style={{ background: "var(--teal)" }} />Oman</span>
                <span><b className="sym" aria-hidden="true">○</b>Award</span>
                <span><b className="sym" aria-hidden="true">●</b>Financial close</span>
                <span><b className="sym" aria-hidden="true">◆</b>Commercial operation</span>
              </p>
              <DealTimeline deals={deals} today={meta.asOf} />
            </Exhibit>
          </div>
        </section>

        <section className="chapter" id="oman" aria-labelledby="oman-h">
          <div className="wrap">
            <Head id="oman" />
            <div className="split">
              <div>
                <p className="finding">
                  1 GW lots with {ppaYears}-year contracts would take Oman&apos;s solar from {cents(h.omanCommercial)} to {cents(h.omanDesign)}, clearly below
                  the {cents(h.gas)} of gas it replaces.
                </p>
                <Takeaways items={[
                  ["solar", `−${cents(h.omanCommercial - h.omanDesign)}`, `from scale and contract length; ${cents(o.moves[0].cents)} of it is scale, which Nama PWP has begun`],
                  ["money", <>USD {Math.round(u.saveDesign.base)}<small>m</small></>, `a year by ${planYear}, P10 to P90 ${Math.round(u.saveDesign.low)} to ${Math.round(u.saveDesign.high)}, on solar not yet contracted`],
                  ["gas", odds(u.designBeatsGas.above0), `of simulated draws beat gas fuel, up from ${odds(u.todayBeatsGas.above0)} on today's terms`],
                ]} />
                <p className="lead prose">
                  Nama PWP has already begun 1 GW lots, so most of this gain is under way. The part still open to it is contract length, worth
                  about USD {Math.round(o.moves[1].usdm)}m a year.
                </p>
                <p className="prose">
                  Today&apos;s loss to gas rests on Ibri II&apos;s O&amp;M of USD {st.omSmall}/kWac. At the USD {st.omLarge} assumed for large plants, today&apos;s
                  terms would already cost {cents(st.todayLowOm)}. At today&apos;s module price and freight they would cost {cents(st.todayNow)}.
                </p>
                <Photo file="s2-MANAH-wide.jpg"
                  caption={`Manah I and II: two 500 MW plants, awarded to two groups in ${month(tr.deals.find((d) => d.id === "MANAH1")!.award)}, side by side. Together they are the size of one lot in the new plan.`} />
              </div>
              <div className="fig">
                <Exhibit id="oman-cases" file="oman-cases.csv"
                  title={`1 GW lots and ${ppaYears}-year contracts beat gas at ${cents(st.designNoOmGain)} even if large plants save nothing on O&M, but only just once today's module price and freight are added`}
                  sub={`US cents per kWh at commercial returns: dots are base cases, lines the P10 to P90 of simulated draws, the band gas fuel. On Ibri II's yield alone, today's terms tie with gas at ${cents(st.todayIbriYield)}. Gas is fuel only, before any capacity value. Only the last case carries today's module price and freight; with them the 1 GW, ${ppaYears}-year case is ${cents(dr.omanNow)}. The draws behind the ${cents(h.omanDesign)} case take large-plant O&M at USD ${st.omRange[0]} to ${st.omRange[1]}/kWac.`}
                  note="model Oman, Drivers and Uncertainty tabs; the no-O&M-saving case can be loaded in the calculator"
                  sources={src("S125", "S126", "S127", "S22", "S115")}
                  table={{ columns: ["Case", "US¢/kWh", "P10", "P90"], rows: [
                    ...cases.map((c) => [c.label, fix(c.value, 3), c.low === undefined ? "" : fix(c.low, 2), c.high === undefined ? "" : fix(c.high, 2)]),
                    ["Plus multilateral credit cover, net of an illustrative fee", fix(h.omanCredit, 3), fix(u.credit.low, 2), fix(u.credit.high, 2)],
                    ["Plus a Najran-style sponsor return", fix(o.cases[4].value, 3), "", ""],
                    ["Gas fuel cost, regulated price", fix(h.gas, 3), fix(u.gas.low, 2), fix(u.gas.high, 2)],
                    ["Spot price 2025", fix(h.spot, 3), "", ""], ["Gas fuel cost at LNG export value", fix(h.lng, 3), "", ""]] }}>
                  <CaseChart cases={cases} gas={u.gas} spot={h.spot} />
                </Exhibit>
              </div>
            </div>

            <div className="pair">
              <Exhibit id="oman-gap" file="saudi-to-oman-gap.csv"
                title={`At the same commercial returns an Omani plant needs ${cents(gapAll)} more than a Saudi one, and ${pct(designed / gapAll, 0)} of that is plant size and contract length`}
                sub={`US cents per kWh, with each step averaged over every order of change (Shapley), so scale is ${cents(gapOf["Capex and scale"])} here and ${cents(o.moves[0].cents)} when it is taken first. Grey steps come with the country; teal steps are set by the tender.`}
                note="model Oman tab"
                sources={src("S22", "S140", "S115")}
                table={{ columns: ["Step", "US¢/kWh", "Who can change it"], rows: o.gap.map((x) => [x.name.replace("KSA", "Saudi Arabia"), fix(x.value, 3), x.who ?? ""]) }}>
                <p className="legend">
                  <span><i style={{ background: "var(--grey)" }} />Comes with the country</span>
                  <span><i style={{ background: "var(--teal)" }} />Set by the tender</span>
                </p>
                <Waterfall steps={gapSteps} bracket={{ from: "Smaller plants", to: "Shorter contracts", label: `${cents(designed)} is design` }} />
              </Exhibit>
              <Exhibit id="curtailment" file="cost-against-curtailment.csv"
                title={`With both changes, Oman's solar stays cheaper than gas until ${pct(sys.gasLimit, 0)} of its output is thrown away, and cheaper than the spot price until ${pct(sys.spotLimit, 0)}`}
                sub={`Cost per delivered kWh in US cents, as more output is curtailed. Nama PWP publishes no curtailment forecast, so this shows the room and not a prediction. The spot price is a round-the-clock average, not a midday price. Power after dark costs more: round-the-clock solar with storage ran at ${sys.firm[0].toFixed(1)} to ${cents(sys.firm[1], 1)} in 2025, at least ${sys.firmX.toFixed(1)} times gas fuel.`}
                note="model System tab"
                sources={src("S127", "S57", "S125")}
                table={{ columns: ["Curtailed", "Oman today", `1 GW, ${ppaYears} years`, "Plus credit cover", "Gas fuel", "Spot price 2025"],
                  rows: sys.curve.map((c) => [pct(c.cut, 0), fix(c.today, 2), fix(c.design, 2), fix(c.credit, 2), fix(c.gas, 2), fix(c.spot, 2)]) }}>
                <CurtailmentChart curve={sys.curve} gasLimit={sys.gasLimit} spotLimit={sys.spotLimit} />
              </Exhibit>
            </div>

            <Exhibit id="four-moves" file="four-moves.csv" toggle={false}
              title={`Nama PWP sets lot size and contract length itself; with 1 GW lots under way, the open decision is contract length, about USD ${Math.round(o.moves[1].usdm)}m a year`}
              sub={`Savings count only the ${o.openTwh2031.toFixed(0)} TWh of ${planYear} solar not yet contracted, out of ${o.twh2031.toFixed(0)} TWh planned; the credit fee is an average across MIGA's portfolio, and Oman's eligibility was not checked. Every tenth of a cent on that solar is worth USD ${o.per01.toFixed(0)}m a year. The fee is an illustration, not a quote for Oman.`}
              note={`model Oman tab; ${cite("S140")}; Oman's record from the Tracker tab`}
              sources={src("S140", "S60", "S62", "S64", "S22", "S200")}
              table={{ columns: ["Move", "What it changes", "Effect on tariff (¢)", "USD m a year", "Who decides", "Saudi precedent", "Oman so far"],
                rows: o.moves.map((m, i) => [`${i + 1}. ${m.move}`, m.what, fix(-m.cents, 2), fix(m.usdm, 0), m.who, m.saudi, m.oman]) }}>
              <div className="table-wrap">
                <table className="wide stack moves">
                  <thead>
                    <tr><th scope="col">Move</th><th scope="col" className="n">Tariff</th><th scope="col" className="n">USD m a year</th><th scope="col">Who decides</th><th scope="col">Saudi precedent</th><th scope="col">Oman so far</th></tr>
                  </thead>
                  <tbody>
                    {o.moves.map((m, i) => (
                      <tr key={m.move} className={i < 2 ? "own" : undefined}>
                        <th scope="row">{m.move}<small>{m.what}</small></th>
                        <td className="n" data-l="Tariff"><b>{i === 3 ? "up to " : ""}−{m.cents.toFixed(2)}¢</b></td>
                        <td className="n" data-l="USD m a year"><b>{i === 3 ? "up to " : ""}{Math.round(m.usdm)}</b>{i === 2 && <small>illustrative fee</small>}</td>
                        <td data-l="Who decides">{m.who}</td><td data-l="Saudi precedent">{m.saudi}</td><td data-l="Oman so far">{m.oman}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Exhibit>
            <details className="as-table">
              <summary>Compare the two markets line by line</summary>
              <div className="table-wrap">
                <table>
                  <thead><tr><th scope="col">Measure</th><th scope="col">Saudi Arabia</th><th scope="col">Oman</th></tr></thead>
                  <tbody>
                    {data.compare.map((c) => <tr key={c.label}><th scope="row">{c.label}</th><td><b>{showCmp(c.ksa, c.unit)}</b></td><td><b>{showCmp(c.oman, c.unit)}</b></td></tr>)}
                  </tbody>
                </table>
              </div>
            </details>
          </div>
        </section>

        <section className="chapter" id="credit" aria-labelledby="credit-h">
          <div className="wrap">
            <Head id="credit" />
            <div className="split">
              <div>
                <p className="finding">
                  Oman&apos;s credit costs its solar about {cents(cr.support)}, but buying that back is worth little once the cover is paid for.
                </p>
                <Takeaways items={[
                  ["shield", <>{cr.notches}<small>notches</small></>, `between Saudi Arabia's ${ksaRating} and Oman's ${omanRating} at Moody's, about ${cr.perNotch.toFixed(3)}¢ each`],
                  ["bank", cents(cr.supportNet), `left after an illustrative ${pct(cr.fee, 2)} fee, or USD ${Math.round(cr.supportNetUsdm)}m a year`],
                  ["risk", `${alike} of ${ksaRisks.length}`, "main contract risks sit with the same party in both markets"],
                ]} />
                <Working title="The ratings behind each buyer">
                <div className="table-wrap">
                  <table>
                    <thead><tr><th scope="col">Rated</th><th scope="col">Agency</th><th scope="col">Rating</th><th scope="col">Outlook</th><th scope="col">As of</th></tr></thead>
                    <tbody>
                      {cr.ratings.map((r) => {
                        const home = country(saudiNames.includes(r.entity) ? "KSA" : "Oman");
                        return (
                          <tr key={`${r.entity}-${r.agency}`}>
                            <th scope="row">
                              <span className="entity">
                                <Flag iso={home === "Oman" ? "om" : "sa"} label={r.entity === home ? undefined : home} />
                                <span>{r.entity}<span className="role">{r.role}</span></span>
                              </span>
                            </th>
                            <td>{r.agency}</td><td><b>{r.rating}</b></td><td>{r.outlook}</td>
                            <td><a href={SOURCES[r.sources].url} title={cite(r.sources)}>{month(r.date)}</a></td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
                </Working>
              </div>
              <div className="fig">
                <Exhibit fold id="ladder" file="credit-ladder.csv"
                  title={`From ${ksaRating} to ${omanRating}, each notch adds about ${cr.perNotch.toFixed(3)}¢; closing all ${cr.notches} saves ${cents(cr.support)} before the guarantor's fee and ${cents(cr.supportNet)} after it`}
                  sub={`US cents per kWh for Oman's tender with 1 GW lots and ${ppaYears}-year contracts, re-priced at each Moody's rating. Only the buyer's credit changes. The fee is the average on MIGA's portfolio, not a quote for Oman; cover stops paying for itself at a fee of ${pct(cr.feeMax, 2)}. Nama PWP is rated level with its sovereign, so a state guarantee adds nothing. One notch down, to ${down.rating}, is below investment grade and would add ${cents(cr.downgrade, 3)}.`}
                  note="model Credit tab; default spreads from Damodaran"
                  sources={src("S22", "S85", "S89", "S200")}
                  table={{ columns: ["Rating", "Default spread", "Cost of debt", "Cost of equity", "WACC", "US¢/kWh"],
                    rows: cr.ladder.map((l) => [l.rating, pct(l.spread, 2), pct(l.kd, 2), pct(l.ke, 2), pct(l.wacc, 2), fix(l.tariff, 4)]) }}>
                  <p className="legend">
                    <span><i style={{ background: "var(--amber)" }} />Saudi Arabia</span>
                    <span><i style={{ background: "var(--teal)" }} />Oman and Nama PWP</span>
                  </p>
                  <LadderChart rungs={rungs} />
                </Exhibit>
              </div>
            </div>

            <Exhibit fold id="risk-matrix" file="risk-allocation.csv" toggle={false}
              title={alike === ksaRisks.length
                ? `Risk allocation already matches: each of the ${ksaRisks.length} main risks sits with the same party in both markets. Lot size, contract length and credit are what differ`
                : `Oman's contracts put ${alike} of ${ksaRisks.length} main risks with the same party as Saudi Arabia's`}
              sub="Who carries each risk under the solar contracts; where clause text is not public, the entry follows typical Gulf practice and says so. Open a risk to read how each contract handles it."
              note="model Credit tab, from PPA, lender and rating agency disclosures"
              sources={src("S09", "S14", "S51", "S84", "S85")}
              table={{ columns: ["Market", "Risk", "Buyer", "Sponsor", "Lenders", "Government", "How the contract handles it"],
                rows: cr.matrix.map((m) => [m.market, m.risk, m.buyer ?? "", m.sponsor ?? "", m.lender ?? "", m.government ?? "", m.mechanism]) }}>
              <RiskMatrix rows={cr.matrix} markets={[{ id: "KSA", label: "Saudi Arabia", iso: "sa" }, { id: "Oman", label: "Oman", iso: "om" }]} />
            </Exhibit>
          </div>
        </section>

        <section className="chapter" id="cost" aria-labelledby="cost-h">
          <div className="wrap">
            <Head id="cost" />
            <div className="split">
              <div>
                <p className="finding">
                  Round {bidRound} should clear near {cents(r7.midAvg)}; the same method overshot Round {awardRound} by {pct(err.average, 0)} on average.
                </p>
                <Takeaways items={[
                  ["deal", cents(r7.midAvg), `central case for Round ${bidRound}, made on ${fullDate(r7.made)} and frozen since`],
                  ["risk", pct(err.site, 0), `average miss per site in the Round ${awardRound} back-test; the worst was ${pct(err.worst, 0)}`],
                  ["trend", cents(dr.r8Now), `what Najran's bid would need at ${month(meta.asOf)} prices, ${pct(dr.r8Now / h.tariff - 1, 0)} above the record`],
                ]} />
                <p className="lead prose">
                  The forecast sits below {cents(dr.r8Now)} because it was frozen on the costs of 2025. Rates, modules and freight have risen since, so
                  a miss is more likely to be on the low side. From Round {bidRound} on, each forecast is dated before the award it predicts. {words(pending)} wait for yield data, due on 4 January 2027.
                </p>
                <Working>
                  <p>
                    Rounds {bidRound} and {Number(bidRound) + 1} assume bidders accept Round {awardRound} returns:
                    the range runs from Najran&apos;s ({pct(r7.rates.low)} as the model stood then) to the highest ({pct(r7.rates.high)}), with the MW-weighted average
                    ({pct(r7.rates.mid)}) as the central case. The Round {bidRound} figures are the ones published on {fullDate(r7.made)}; new inputs do not change them.
                  </p>
                  <p>Al Kamil II: {kamil.basis}</p>
                  <p>How an unpublished Omani price would be scored: {kamil.scoreBy}</p>
                </Working>
              </div>
              <div className="fig">
                <Exhibit id="scorecard" file="forecast-scorecard.csv" badge={`Round ${bidRound} frozen on ${fullDate(r7.made)}, before any award`}
                  title={`Forecasts on record: Round ${bidRound} at ${r7Low.toFixed(2)} to ${cents(r7High)}, Oman's Al Kamil II at ${kamil.low!.toFixed(2)} to ${cents(kamil.high!)}`}
                  sub={`US cents per kWh: bars are the forecast range, dots the central case, diamonds the award. Round ${awardRound} is a back-test: what Round 5 returns and the costs known then would have predicted. Bids for Round ${bidRound} closed on ${fullDate(r7.bidsClosed)}. Nama PWP has never published a solar tariff, so Omani forecasts can only be scored from filed accounts.`}
                  note="model Forecast and Backtest tabs"
                  sources={src("S66", "S67", "S35", "S119", "S146")}
                  table={{ columns: ["Round", "Site", "MWac", "Made", "Low ¢", "Central ¢", "High ¢", "Award ¢", "Status"], rows: [
                    ...bt.round6.filter((r) => r.mw).map((r) => [`Round ${awardRound} (back-test)`, r.site, r.mw!, "after the award", "", fix(r.predicted, 3), "", fix(r.actual, 3), `${signed(r.error * 100, 0)}% error`]),
                    ...data.scorecard.map((s) => [ROUND[s.round], s.project, s.mw, s.made, s.low === null ? "" : fix(s.low, 3), s.mid === null ? "" : fix(s.mid, 3), s.high === null ? "" : fix(s.high, 3),
                      s.actual === null ? "" : fix(s.actual, 3), s.mid === null ? "waits for yield data, 4 January 2027" : s.status])] }}>
                  <p className="legend">
                    <span><i style={{ background: "var(--sun-1)" }} />Forecast range</span>
                    <span><b className="sym" aria-hidden="true">●</b>Central case</span>
                    <span><b className="sym" aria-hidden="true" style={{ color: "var(--amber)" }}>◆</b>Award</span>
                  </p>
                  <ScoreChart calls={calls} />
                </Exhibit>
              </div>
            </div>

            <Working title={`What the Strait of Hormuz adds to a bid at ${month(meta.asOf)} prices`}>
            <div className="scen-row">
              <div>
                <p className="prose">
                  A strait closed for the whole build moves the price from {cents(calm.tariff, 3)} to {cents(shut.tariff, 3)}. Higher US long rates cost
                  more: the ten-year Treasury rose from {pct(rates.ustAward, 2)} in October 2025 to {pct(rates.ustNow, 2)} in December {nowYear}.
                </p>
                <ul className="scenarios" aria-label={`Hormuz shipping cases for a bid at ${month(meta.asOf)} prices`}>
                  {scen.map((s) => (
                    <li key={s.name} className={s === inBridge ? "used" : undefined}>
                      <Icon name="ship" size={22} />
                      <b>{s.name}</b>
                      <span className="scen-v">{cents(s.tariff, 3)}</span>
                      <span className="scen-p">USD {s.warRisk}/kWac of extra freight{s === inBridge ? ", from September's rate" : ", assumed"}</span>
                      {s === inBridge && <em>used below</em>}
                    </li>
                  ))}
                </ul>
              </div>
              <Photo file="s2-HORMUZ.jpg" caption={`The Strait of Hormuz, with Oman's Musandam peninsula at the bottom. ${tr.oil.hormuzMbd} mb/d of oil still moves through it.`} />
            </div>
            </Working>

            <div className="pair">
              <Exhibit fold id="bridge-ksa" file="najran-to-today.csv"
                title={`At ${month(meta.asOf)} prices, Najran's bid would need ${cents(dr.r8Now)}; ${ksaSteps[0].step.toLowerCase()} and ${ksaSteps[1].step.toLowerCase()} add the most`}
                sub={`US cents per kWh, one input at a time from the award to today. Modules go from USD ${dr.inputs.moduleBuild.toFixed(3)} to ${dr.inputs.modNov26.toFixed(3)}/Wdc on one price index, war-risk freight adds USD ${dr.inputs.warRisk}/kWac, long rates move ${signed(rates.move * 1e4)} bp, and the average Round ${bidRound} site replaces Najran's.`}
                note="model Drivers tab"
                sources={src("S133", "S134", "S138", "S129")}
                table={{ columns: ["Step", "US¢/kWh after the step", "Change"], rows: bridgeRows(dr.bridge) }}>
                <StepBridge steps={dr.bridge} start="Najran bid" end="Dec 2026 prices" span={span} kind="ksa" />
              </Exhibit>
              <Exhibit fold id="bridge-oman" file="oman-to-today.csv"
                title={`The same changes take Oman's 1 GW, ${ppaYears}-year case to ${cents(dr.omanNow)}, still below the ${cents(h.gas)} of gas fuel`}
                sub={`US cents per kWh, from the same case at the rates and prices of Najran's award month. It ends above the ${cents(h.omanDesign)} quoted elsewhere because it adds war-risk freight and the module price rise. Both bridges share one scale, and Oman's site stays the same.`}
                note="model Drivers tab"
                sources={src("S133", "S134", "S138", "S128")}
                table={{ columns: ["Step", "US¢/kWh after the step", "Change"], rows: bridgeRows(dr.omanBridge) }}>
                <StepBridge steps={dr.omanBridge} start="At Najran's award" end="Dec 2026 prices" span={span} kind="oman" />
              </Exhibit>
            </div>

            <div className="tool" id="calculator">
              <h3>Try it: what tariff does a plant need?</h3>
              <p className="prose">
                Load a case, then move the inputs. The last button keeps O&amp;M at Ibri II&apos;s level, the assumption a sceptic should test first.
                Every button matches the workbook&apos;s engine, and a test in the repository checks it.
              </p>
              <Calculator
                presets={data.presets as Preset[]}
                start="oman_design"
                sites={data.sites}
                heatRate={o.heatRate}
                marks={[
                  { label: "Najran", value: h.tariff, color: "amber" },
                  { label: "Gas fuel", value: h.gas, color: "muted" },
                  { label: "IRENA", value: h.irena, color: "grey" },
                  { label: "LNG", value: h.lng, color: "grey" },
                ]}
              />
            </div>
          </div>
        </section>

        <section className="chapter" id="next" aria-labelledby="next-h">
          <div className="wrap">
            <Head id="next" />
            <p className="finding">
              Saudi Arabia signs cheaply, but in {t100.actualYear} it built at a quarter to a third of the pace its {t100.year} goal needs. Oman&apos;s share stays
              near {pct(flat.printed, 0)} until {flat.year}, then has to triple in three years.
            </p>
            <Takeaways items={[
              ["plant", <>{t100.achieved!.toFixed(1)}<small>GW</small></>, `of Saudi renewables added in ${t100.actualYear}; the goal needs ${t100.needed!.toFixed(1)} to ${t130.needed!.toFixed(1)} a year`],
              ["solar", pct(mix30.printed, 0), `of Oman's power from renewables in ${mix30.year}, as Nama PWP prints it; its own energy figures give ${pct(mix30.counted, 0)}`],
              ["money", <>OMR {num(sub25.actual!)}<small>m</small></>, `spent on Oman's electricity subsidy in ${sub25.year}, against OMR ${num(sub25.value)}m budgeted`],
            ]} />
            <div className="pair">
              <Exhibit fold id="saudi-target" file="saudi-renewables-pace.csv"
                title={`At ${t100.actualYear}'s pace Saudi Arabia would reach ${Math.round(pace.gw)} GW by ${t100.year}, against a goal of ${t100.value} to ${t130.value} GW`}
                sub={`GW of renewables built, with the path the ${t100.year} goal needs. The goal's wording has loosened: it is now about half of capacity including storage, "subject to electricity demand growth". The range is press-reported. KAPSARC lists ${pl.ksaDue} GW for commissioning in 2026, and its August count of ${pl.ksaBuilt} GW installed already equals ${t100.actualYear}'s total plus all of that. Another ${pl.ksaBuilding} GW is under development.`}
                note="model Plans tab; built capacity from GASTAT"
                sources={src(...(t100.sources ?? "").split(";"), ...(t273.sources ?? "").split(";"), "S150")}
                table={{ columns: ["Year", "GW", "Basis"], rows: [...built.map((b) => [String(b.year), fix(b.gw, 1), "built"]), [String(pace.year), fix(pace.gw, 0), `at ${t100.actualYear}'s pace, calculated`],
                  [String(t100.year), String(t100.value), "goal, low end"], [String(t130.year), String(t130.value), "goal, high end"], [String(t273.year), String(t273.value), "2019 target, missed"]] }}>
                <SaudiPace built={built} low={{ year: t100.year, gw: t100.value }} high={{ year: t130.year, gw: t130.value }} pace={pace}
                  missed={{ year: t273.year, gw: t273.value, name: `${t273.value} GW targeted for ${t273.year}` }} />
              </Exhibit>
              <Exhibit fold id="oman-target" file="oman-renewables-share.csv"
                title={`Oman plans ${pct(mix30.printed, 0)} renewables by ${mix30.year}, but its plan's own energy figures give ${pct(mix30.counted, 0)}`}
                sub={`Share of electricity from renewables; the dashed line counts round-the-clock hybrids, which the printed ${mix30.year} and ${mix30.year + 1} shares leave out. The counted share is calculated here from the solar, wind, hybrid and gas energy printed in the same figure. The printed shares include hybrids in 2028 and 2029, and 2032 fits neither reading.`}
                note={`model Plans tab; ${cite("S140")}`}
                sources={src("S140", "S55", "S178")}
                table={{ columns: ["Year", "Solar TWh", "Wind TWh", "Round-the-clock TWh", "Gas TWh", "Share as printed", "Share with all renewables"],
                  rows: pl.mix.map((m) => [String(m.year), fix(m.solar, 2), fix(m.wind, 2), fix(m.rtc, 2), fix(m.gas, 2), pct(m.printed, 0), pct(m.counted, 0)]) }}>
                <OmanShare mark={mix30.year} plan={pl.mix}
                  built={[{ year: re30.baseYear!, share: re30.base! / 100 }, { year: re30.actualYear!, share: re30.actual! / 100 }]} />
              </Exhibit>
            </div>

            <Exhibit fold id="targets" file="government-targets.csv" toggle={false}
              title={`Of ${pl.targets.filter((t) => t.status !== "unscored" && t.status !== "replaced").length} targets that can be scored, ${pl.targets.filter((t) => t.status === "behind" || t.status === "missed").length} are behind or missed`}
              sub={`Pace is the yearly change achieved against the yearly change still needed, in each row's own unit; all ${pl.targets.length} targets are in the download. Oman's ${re30.year} goal scores as on pace only because two plants opened within months of each other in ${re30.actualYear}.`}
              note="model Plans tab; each row's document and page are in the download"
              sources={src(...TARGETS.flatMap((k) => (T[k].sources ?? "").split(";")))}
              table={{ columns: ["Country", "Theme", "Target", "Document", "Page", "Year", "Value", "Unit", "Latest", "Latest year", "Pace needed", "Pace achieved", "Status", "Note"],
                rows: pl.targets.map((t) => [country(t.country), t.theme, t.target, t.document, t.page ?? "", String(t.year), t.value, t.unit, t.actual ?? "", t.actualYear ? String(t.actualYear) : "", t.needed ?? "", t.achieved ?? "", t.status, t.note ?? ""]) }}>
              <div className="table-wrap">
                <table className="wide stack targets">
                  <thead><tr><th scope="col">Target</th><th scope="col" className="n">Goal</th><th scope="col" className="n">Latest</th><th scope="col" className="n">Yearly pace, achieved against needed</th><th scope="col">Status</th></tr></thead>
                  <tbody>
                    {TARGETS.map((k) => T[k]).map((t) => (
                      <tr key={t.id}>
                        <th scope="row"><span className="entity"><Flag iso={flagOf(t.country)} label={country(t.country)} /><span>{t.target.replace(/^'|'$/g, "")}</span></span></th>
                        <td className="n" data-l="Goal"><b>{amount(t.value, t)}</b><small>by {t.year}</small></td>
                        <td className="n" data-l="Latest"><b>{amount(t.actual, t)}</b><small>in {t.actualYear}</small></td>
                        <td className="n" data-l="Pace">{paceOf(t)}</td>
                        <td data-l="Status"><span className={`tag ${t.status.replace(" ", "-")}`}>{STATUS[t.status]}</span>{t.id === "OMN_RE30" && <small>on two plants in {re30.actualYear}</small>}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Exhibit>

            <div className="split">
              <div>
                <h3 className="block">Oman&apos;s own tariff shows what solar misses</h3>
                <p className="prose">
                  From May to July, power costs OMR {peakRow[nightK]}/MWh after 10 pm and OMR {peakRow[offK]} for most of daylight. Solar alone earns the
                  cheap hours; batteries and round-the-clock projects reach the dear ones.
                </p>
                <Working title="Oman's grid in four numbers">
                <div className="kpis duo">
                  <div className="kpi">
                    <Flag iso="om" />
                    <p className="kpi-v">{pct(g.cagr, 1)}<small>a year</small></p>
                    <p>growth in peak demand on Oman&apos;s main grid to {planYear}</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">{pct(g.solarShare2031, 0)}</p>
                    <p>of national demand met by solar in {planYear}, under the plan</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">{g.solarGw2031.toFixed(0)}<small>GW</small></p>
                    <p>of solar nationwide, against a main-grid peak of {num(g.peak2031 / 1000, 1)} GW</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">{num(g.linkMw / 1000, 1)}<small>GW</small></p>
                    <p>direct link to the GCC grid, due {month(ev.GCCIA_SVC.date)}</p>
                  </div>
                </div>
                </Working>
                <Working>
                  <p>
                    The tariff&apos;s shape follows marginal cost, but its level is scaled to recover costs, so it should not be compared directly with a
                    solar tariff. For {flatMonths} months of the year it is flat all day.
                  </p>
                  <p>
                    Nama PWP runs a spot market alongside its contracts, open since {month(ev.OMN_SPOT.date)}. With this much solar, midday prices there
                    should fall toward the cost of the cheapest plant still running, and on mild days solar output will exceed what the grid can use.
                    {curtailment?.buyer === "Carries" && " The buyer pays for output it cannot take, so that surplus becomes Nama PWP's cost."}
                  </p>
                  <p>
                    Saudi Arabia already pairs solar with batteries: its two SPPC battery groups store {g.bessHours} hours per MW, {g.bessGwhPerSolarGw.toFixed(2)} GWh
                    for each GW of solar running. Oman&apos;s first solar plant with batteries, Ibri III, reached financial close in {month(ev.IBRI3_FC.date)}.
                  </p>
                </Working>
              </div>
              <div className="fig">
                <Exhibit fold id="bulk-tariff" file="oman-bulk-supply-tariff-2026.csv"
                  title={`From May to July, Oman's bulk tariff more than doubles after 10 pm, long after solar stops`}
                  sub={`OMR per MWh on the main grid in 2026, by month and hour, on weekdays. On summer weekends the 13:00 to 16:00 band is slightly cheaper, at OMR ${peakRow[3]} in June. A separate balancing charge is not printed.`}
                  note="model Plans tab, from Nama PWP's 2026 bulk supply tariff"
                  sources={src("S170", "S171")}
                  table={{ columns: ["Month", ...pl.bst.bands.map((b) => b.name)], rows: pl.bst.months.map((m, i) => [MONTHS[i], ...m]) }}>
                  <TariffHeat blocks={blocks} />
                </Exhibit>
              </div>
            </div>

            <Working title="Next on the calendar">
            <div className="intro after">
              <div>
                <ol className="agenda">
                  {ahead.map((e) => (
                    <li key={e.id}>
                      <time dateTime={e.date}>{month(e.date)}</time>
                      <span>{e.event}{label(e) && <b>, {label(e)}</b>}<small>{country(e.country)}, {e.stream.toLowerCase()}</small></span>
                    </li>
                  ))}
                </ol>
              </div>
              <Photo file="cm-desert-power-lines.jpg"
                caption={`A transmission line in the desert near Riyadh. Oman's ${num(g.linkMw)} MW link to the GCC grid passed a third of construction in ${month(ev.GCCIA_BUILD.date)}.`} />
            </div>
            </Working>
            <Exhibit fold id="roadmap" file="roadmap.csv"
              title={`${ahead.length} milestones are scheduled from here, led by ${qty(ev.OMN_RFP26.value!, ev.OMN_RFP26.unit!)} of solar tenders and a ${qty(ev.OMN_RTC.value!, ev.OMN_RTC.unit!)} round-the-clock project in Oman`}
              sub={`Events by stream, ${month(shown[0].date)} to ${month(shown[shown.length - 1].date)}; filled dots have happened, hollow dots are planned or not yet confirmed. ${ahead.filter((e) => inWindow(e.date)).length} of the ${ahead.length} are drawn. Outside this window: ${outside.map((e) => `${month(e.date)}, ${e.event}${label(e) ? ` (${label(e)}${e.id === "OMN_2031" ? " as printed by Nama PWP" : ""})` : ""}`).join("; ")}.`}
              note="model Roadmap tab"
              sources={src(...rd.events.flatMap((e) => e.sources.split(";")))}
              table={{ columns: ["Date", "Country", "Stream", "Event", "Amount", "Status"], rows: rd.events.map((e) => [e.date, country(e.country), e.stream, e.event, label(e), e.status]) }}>
              <p className="legend">
                <span><i style={{ background: "var(--amber)" }} />Saudi Arabia</span>
                <span><i style={{ background: "var(--teal)" }} />Oman</span>
                <span><i style={{ background: "var(--ink-2)" }} />Region and world</span>
                <span><b className="sym" aria-hidden="true">●</b>Done</span>
                <span><b className="sym" aria-hidden="true">○</b>Planned</span>
              </p>
              <ul className="streams" aria-label="Streams">
                {streams.map((s) => <li key={s}><Icon name={STREAM_ICON[s] ?? "calendar"} />{s}</li>)}
              </ul>
              <RoadmapChart today={meta.asOf} streams={streams}
                events={shown.map((e) => ({ id: e.id, date: e.date, country: e.country, stream: e.stream, text: e.event, label: label(e), planned: e.status === "planned" }))} />
            </Exhibit>
          </div>
        </section>

        <section className="chapter" id="frees" aria-labelledby="frees-h">
          <div className="wrap">
            <Head id="frees" />
            <div className="split">
              <div>
                <p className="finding">
                  Saudi Arabia&apos;s installed solar would free about {op.kbd.toFixed(0)} kb/d of crude and fuel oil in a full year (P10 to P90: {Math.round(u.oilKbd.low)} to {Math.round(u.oilKbd.high)}), worth USD {fleets[0].base.toFixed(1)}bn at Brent USD {brent.base}.
                </p>
                <Takeaways items={[
                  ["oil", <>{ct.kbd.toFixed(0)}<small>kb/d</small></>, `once all ${ct.gw.toFixed(1)} GW under contract is running, ${pct(ct.share, 0)} of the oil burned for power`],
                  ["money", `${op.ratio.toFixed(1)}×`, "oil value freed for each dollar of tariff, at the base Brent price"],
                  ["gas", <>USD {(gas.base / 1000).toFixed(2)}<small>bn</small></>, `a year for the gas Oman's ${planYear} solar saves, at the base netback`],
                ]} />
                <p className="lead prose">
                  A freed barrel earns its price only if it can leave. With Hormuz largely shut since {month(ev.HORMUZ.date)}, the oil that solar frees equals
                  about {pct(tr.oil.bypassShare, 0)} of the {tr.oil.bypassMbd} mb/d that bypass routes have made up.
                </p>
                <div className="photo-pair">
                  <Photo file="s2-RAS_TANURA.jpg" caption="Ras Tanura on the Gulf coast. Tankers loading there must pass Hormuz." />
                  <Photo file="s2-YANBU.jpg" caption={`Yanbu on the Red Sea, end of the East-West pipeline, which carries up to ${tr.oil.pipelineMbd} mb/d.`} />
                </div>
              </div>
              <div className="fig">
                <Exhibit fold id="oil-freed" file="oil-freed-by-solar.csv"
                  title={`The ${op.gw.toFixed(1)} GW counted as installed would free oil worth USD ${fleets[0].base.toFixed(1)} to ${fleets[0].peak.toFixed(1)}bn a year across this year's Brent prices, against USD ${op.cost.toFixed(1)}bn of tariffs`}
                  sub={`USD bn a year, crude and fuel oil together, assuming each barrel can be exported. KAPSARC's ${op.gw.toFixed(1)} GW appears to include plants due in 2026, so some may not run yet. Values are Brent less a USD ${tr.oil.discount}/bbl discount. The share of solar output that displaces oil falls as the fleet grows: ${pct(data.impact.avgShare[0], 0)} on average for the installed fleet, ${pct(data.impact.avgShare[1], 0)} for all under contract. That 45% of oil is burned in daylight is an assumption.`}
                  note="model Impact and Trade tabs; oil burn from MEES; installed capacity from KAPSARC; heat rate from EIA; CO2 factor from EPA; Brent from the World Bank, EIA and Euronews"
                  sources={src("S201", "S45", "S113", "S56", "S49", "S32", "S73", "S74")}
                  table={{ columns: ["Fleet", "GW", "TWh a year", "kb/d of oil", "Share of oil burned for power", "Million bbl a year", "Tariffs USD bn", ...impactSeries.slice(1).map((s) => `${s}, USD bn`), "CO2 Mt"],
                    rows: fleets.map((r) => [r.name, fix(r.f.gw, 1), fix(r.f.twh, 1), fix(r.f.kbd, 0), pct(r.f.share, 0), fix(r.mbbl, 1), fix(r.f.cost, 2), fix(r.base, 2), fix(r.nov26, 2), fix(r.peak, 2), fix(r.f.co2, 1)]) }}>
                  <ArrowChart rows={fleets.map((r) => ({ name: r.name, iso: "sa", cost: r.f.cost, values: [
                    { label: `Brent USD ${brent.base}`, value: r.base }, { label: `USD ${brent.nov26}`, value: r.nov26 }, { label: `USD ${brent.peak}`, value: r.peak }] }))} />
                </Exhibit>
              </div>
            </div>

            <div className="split">
              <div>
                <Working title="Oman's solar saves gas it could sell as LNG">
                <div className="kpis duo">
                  <div className="kpi">
                    <Flag iso="om" />
                    <p className="kpi-v">{pct(gas.share, 0)}</p>
                    <p>of Oman&apos;s LNG exports, matched by the gas its {planYear} solar saves</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">USD {(gas.jkm / 1000).toFixed(1)}<small>bn</small></p>
                    <p>a year for that gas at the December {nowYear} JKM price of USD {gas.jkmNow}/MMBtu</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">USD {Math.round(link.valueUsdm)}<small>m at most</small></p>
                    <p>a year from the {num(link.mw)} MW GCC link; no export market exists yet</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">{hydrom.gw}<small>GW</small></p>
                    <p>of renewables behind Hydrom&apos;s hydrogen awards, {hydrom.x.toFixed(1)} times the {planYear} main-grid peak</p>
                  </div>
                </div>
                <Photo wide file="s2-QALHAT.jpg"
                  caption={`Oman's LNG terminal at Qalhat, on the Arabian Sea. It shipped ${gas.lngMt2025} Mt in a year without passing Hormuz.`} />
                </Working>
                <Working>
                  <p>
                    The gas is worth USD {(gas.base / 1000).toFixed(2)}bn a year at the base netback and USD {(gas.nov26 / 1000).toFixed(2)}bn
                    at {month(brent.nov26Date)} prices. JKM&apos;s {month(ev.JKM_HIGH.date)} high was USD {gas.jkmPrice}/MMBtu.
                  </p>
                  <p>
                    The link figure assumes exports at full capacity {pct(link.loadFactor, 0)} of hours at {cents(linkCents)}, the LNG value
                    of gas power. Hydrom&apos;s awards would make {hydrom.mtpa} Mt of hydrogen a year.
                  </p>
                </Working>
              </div>
              <div className="fig">
                <Exhibit fold id="nama-cost" file="nama-cost.csv"
                  title={`Nama PWP paid an average ${cents(nama.avgC)} a kWh for power in 2025, twice what solar needs with 1 GW lots and ${ppaYears}-year contracts`}
                  sub={`US cents per kWh; the average includes capacity and night-time power, which solar alone does not replace. It is Nama PWP's main-grid purchase cost over the energy it bought: OMR ${nama.costOmrM}m for ${num(nama.gwh)} GWh.`}
                  note="Nama PWP Annual Report; model Trade and Oman tabs"
                  sources={src("S84", "S140")}
                  table={{ columns: ["Measure", "US¢/kWh"], rows: [
                    ["Nama PWP average purchase cost", fix(nama.avgC, 3)], ["Oman solar today", fix(h.omanCommercial, 3)], ["Gas fuel cost, regulated price", fix(h.gas, 3)],
                    ["Ibri II, implied by filed accounts", fix(bt.implied, 3)], [`Oman solar, 1 GW and ${ppaYears} years`, fix(h.omanDesign, 3)], ["Najran tariff", fix(h.tariff, 5)]] }}>
                  <PriceLadder marks={[
                    { label: "Nama PWP average purchase cost", value: nama.avgC, iso: "om", kind: "focus" },
                    { label: "Oman solar today", value: h.omanCommercial, iso: "om", kind: "oman" },
                    { label: "Gas fuel cost, regulated price", value: h.gas, kind: "ref" },
                    { label: "Ibri II, implied by filed accounts", value: bt.implied, iso: "om", kind: "oman" },
                    { label: `Oman solar, 1 GW and ${ppaYears} years`, value: h.omanDesign, iso: "om", kind: "oman" },
                    { label: "Najran tariff", value: h.tariff, iso: "sa", kind: "ksa" },
                  ]} />
                </Exhibit>
              </div>
            </div>
          </div>
        </section>

        <section className="chapter band" id="method" aria-labelledby="method-h">
          <div className="wrap">
            <Head id="method" />
            <div className="method-grid">
              <div className="prose">
                <p>
                  Saudi tariffs come from buyer announcements, the winning developer or official statistics. Yields come from PVGIS for a single-axis
                  tracker, calibrated to seven Saudi plants and, for Oman, to what Nama PWP bought from Ibri II and Manah II. Capex is triangulated from
                  company disclosures, a bottom-up build and IRENA. The engine is a closed-form after-tax levelised cost; attribution uses Shapley values;
                  Oman&apos;s financing adds Damodaran&apos;s sovereign spreads. The workbook has {meta.tabs} tabs and {meta.checks} integrity checks, and
                  the repository tests its main outputs against an independent Python calculation.
                </p>
                <h3 className="block" id="limits">What could be wrong</h3>
                <ul>
                  <li>Nama PWP does not publish tariffs. Ibri II&apos;s price is implied by its owner&apos;s accounts, and it is the only Omani plant with accounts to read.</li>
                  <li>Omani yield is the midpoint of Ibri II and Manah II. On Ibri II alone, today&apos;s solar costs {cents(st.todayIbriYield)}, level with gas.</li>
                  <li>Most of the gain from scale is O&amp;M falling from USD {st.omSmall} to {st.omLarge} per kWac, which rests on two plants in two countries.</li>
                  <li>Credit cover follows MIGA&apos;s average fee. It is an illustration, and Oman&apos;s eligibility was not checked.</li>
                  <li>Disclosed &ldquo;total investment&rdquo; may include fees paid to sponsor affiliates, so the true build cost may be lower.</li>
                  <li>Contract output is all that counts, except where a longer plant life is shown.</li>
                  <li>Oil displacement assumes {pct(data.impact.liquidsShare, 0)} of the first plant&apos;s output displaces oil, falling as the fleet grows.</li>
                  <li>Al Sadawi&apos;s yield is modelled about 440 km from the plant. Nearby grid points differ by under 1%, and the fix waits for the yield service.</li>
                  <li>The war-risk freight, the link&apos;s load factor and the LNG netback are assumptions; the exhibits that use them say so.</li>
                </ul>
                <details className="credits-box">
                  <summary>Image credits</summary>
                  <ul className="credits">
                    {credits.map(([k, list]) => (
                      <li key={k}>
                        {list.length > 1 && "Satellite views of "}
                        {list.map((i, n) => (
                          <span key={i.file}>{n > 0 && ", "}<a href={i.source_url}>{map.projects.find((p) => p.id === i.subject)?.project ?? i.title.split(", Sentinel-2")[0]}</a></span>
                        ))}
                        : {list[0].credit}. <a href={list[0].license_url}>{list[0].credit.includes(list[0].license) ? "Licence terms" : list[0].license}</a>
                      </li>
                    ))}
                  </ul>
                </details>
              </div>
              <div>
                <h3 className="block" id="downloads">Downloads</h3>
                <ul className="downloads">
                  <li><a href="/downloads/NREP_Tariff_LCOE_Model.xlsx">Model (Excel)</a></li>
                  <li><a href="/downloads/NREP_Tariff_Replicability.pdf">Deck (PDF)</a></li>
                  <li><a href="/downloads/NREP_onepager.pdf">One-pager (PDF)</a></li>
                  <li><a href={`${REPO}/blob/main/docs/model-guide.md`}>Model guide</a></li>
                  <li><a href={REPO}>Code and data on GitHub</a></li>
                </ul>
                <details className="sources">
                  <summary>All {Object.keys(SOURCES).length} sources</summary>
                  <ul>
                    {Object.entries(SOURCES).map(([id, s]) => (
                      <li key={id}>
                        {id}. {s.publisher}, <a href={s.url} target="_blank" rel="noopener noreferrer">{s.title}</a> ({s.date})
                      </li>
                    ))}
                  </ul>
                </details>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="foot">
        <div className="wrap">
          Outside-in analysis on public data, as of {fullDate(meta.asOf)}. Not affiliated with or endorsed by any buyer,
          sponsor or firm named. Code Apache-2.0 licensed; figures belong to the sources cited. Live at <a href={SITE}>gulf-solar-web.vercel.app</a>. Built by Shreshtha and Anklesh.
        </div>
      </footer>
    </>
  );
}
