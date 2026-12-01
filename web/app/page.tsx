import Calculator, { type Preset } from "@/components/Calculator";
import ChapterNav from "@/components/ChapterNav";
import {
  ArrowChart, GulfMap, HistoryChart, LadderChart, PriceLadder, RangeChart, RiskMatrix, RoadmapChart, StepBridge, Waffle, Waterfall, WhtbtChart,
} from "@/components/charts";
import { DealTimeline, SponsorLeague } from "@/components/Deals";
import Exhibit, { type Source } from "@/components/Exhibit";
import { Flag, Icon, type IconName } from "@/components/Icon";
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
  { id: "map", label: "Map and deals" },
  { id: "why", label: "Why bids are low" },
  { id: "cost", label: "What a bid costs now" },
  { id: "credit", label: "Credit and risk" },
  { id: "oman", label: "What Oman can copy" },
  { id: "next", label: "What comes next" },
  { id: "frees", label: "What solar frees" },
  { id: "method", label: "Method and sources" },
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
const signed = (v: number, d = 0) => v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d, signDisplay: "exceptZero" });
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

function Photo({ file, caption }: { file: string; caption: string }) {
  const i = img(file);
  return (
    <figure className="photo">
      <img src={`/img/${i.file}`} width={i.width} height={i.height} alt={i.alt} loading="lazy" decoding="async" />
      <figcaption>{caption} <span className="credit">Photo: <a href={i.source_url}>{i.credit}</a></span></figcaption>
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
function Working({ children }: { children: ReactNode }) {
  return (
    <details className="working">
      <summary>How this is worked out</summary>
      <div className="prose">{children}</div>
    </details>
  );
}

const STREAM_ICON: Record<string, IconName> = { Tender: "deal", Regulation: "rules", Credit: "bank", Grid: "grid", Storage: "battery", Trade: "ship" };
const flagOf = (c: string) => ({ KSA: "sa", Oman: "om", UAE: "ae", Qatar: "qa" } as Record<string, string | undefined>)[c];

/** Column names short enough for a vertical waterfall; tables keep the full names. */
const SHORT: Record<string, string> = {
  "Single-axis trackers": "Trackers", "Balance of system, civils, freight": "BoS, civils, freight",
  "EPC margin, development, financing fees": "EPC, development, fees", "Cost before any return": "Cost before return",
  "Return on capital at the hurdle": "Return at hurdle", "Tax and Zakat": "Tax and Zakat",
  "Required at the hurdle WACC": "Required at hurdle", "Najran awarded tariff": "Najran bid",
};

export default function Page() {
  const h = data.headline;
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
  const op = data.impact.operating;
  const ct = data.impact.contracted;
  const o = data.oman;
  const r7 = data.round7;
  const cr = data.credit;
  const dr = data.drivers;
  const rd = data.roadmap;
  const g = rd.grid;
  const tr = data.trade;
  const ppaYears = data.presets[1].years;
  const ev = Object.fromEntries(rd.events.map((e) => [e.id, e]));
  const nowYear = year(meta.asOf);
  const planYear = year(ev.OMN_2031.date);

  // Facts read off the award list and the project map
  const najran = data.history.find((p) => p.id === "NAJRAN")!;
  const awardRound = h.najran.round.slice(1);
  const ksa = data.history.filter((p) => p.country === "KSA").sort((a, b) => a.t - b.t);
  const firstYear = Math.floor(ksa[0].t);
  const bidRound = r7.round.slice(1);
  const nextRound = Number(bidRound) + 1;
  const [omanToday, omanMoves] = [data.presets[2], data.presets[3]];

  // Chapter 1: Saudi Arabia against Oman, straight from the comparison table
  const cmp = Object.fromEntries(data.compare.map((c) => [c.label, c]));
  const rung = (r: string) => cr.ladder.findIndex((l) => l.rating === r);
  const showCmp = (v: string | number, unit: string) =>
    typeof v === "string" ? v
      : unit === "share" ? pct(v, Number.isInteger(Math.round(v * 1e4) / 100) ? 0 : 2)
      : unit === "USc/kWh" ? cents(v)
      : unit === "USD/kWac" ? `USD ${num(v)}/kWac`
      : `${num(v)} ${unit}`;
  const gapCmp = (c: (typeof data.compare)[number]) => {
    if (typeof c.ksa === "string" || typeof c.oman === "string") {
      const n = rung(String(c.oman)) - rung(String(c.ksa));
      return rung(String(c.ksa)) >= 0 && rung(String(c.oman)) >= 0 ? `${n} notches lower` : "";
    }
    const d = c.oman - c.ksa;
    return c.unit === "share" ? `${signed(d * 1e4)} bp` : c.unit === "USc/kWh" ? `${signed(d, 2)}¢` : c.unit === "USD/kWac" ? `${signed(d)} USD/kWac` : `${signed(d)} ${c.unit}`;
  };
  const yieldShare = Number(cmp.Energy.oman) / Number(cmp.Energy.ksa);
  const notches = rung(String(cmp["Sovereign rating (Moody's)"].oman)) - rung(String(cmp["Sovereign rating (Moody's)"].ksa));
  const ppaGap = Number(cmp["PPA term"].ksa) - Number(cmp["PPA term"].oman);

  // Chapter 2: the deal record and the sponsors on the map
  const deals = tr.deals;
  const closed = (c: string) => deals.filter((d) => d.country === c && d.months !== null).map((d) => d.months!);
  const [mKsa, mOman] = [median(closed("KSA")), median(closed("Oman"))];
  const lent = deals.filter((d) => d.lenders);
  const tally = new Map<string, number>();
  for (const d of lent) for (const b of d.lenders!.split("; ")) tally.set(b, (tally.get(b) ?? 0) + 1);
  const [[topBank, topBankN], [, nextBankN]] = [...tally].sort((a, b) => b[1] - a[1]);
  const epcs = [...new Set(deals.filter((d) => d.epc).map((d) => d.epc!))];
  const byClose = new Map<string, typeof deals>();
  for (const d of deals.filter((d) => d.fc)) byClose.set(d.fc!, [...(byClose.get(d.fc!) ?? []), d]);
  const batch = [...byClose.values()].sort((a, b) => b.length - a.length)[0];
  const batchTracks = [...new Set(batch.map((d) => map.projects.find((p) => p.id === d.id)?.track))];
  const sameMonth = deals.filter((d) => d.months === 0).length;
  const debt = deals.filter((d) => d.debtPerKw);
  const plants = map.projects.filter((p) => p.sponsor).map((p) => ({ project: p.project, sponsor: p.sponsor, track: p.track, country: p.country, mw: p.mw, iso: (data.sponsors as Record<string, string>)[p.sponsor] }));
  const plantMw = plants.reduce((s, p) => s + p.mw, 0);
  const bySponsor = [...plants.reduce((m, p) => m.set(p.sponsor, (m.get(p.sponsor) ?? 0) + p.mw), new Map<string, number>())].sort((a, b) => b[1] - a[1]);
  const dealSources = deals.flatMap((d) => d.sources.split(";"));

  // Exhibit: Najran's required tariff, built up from what it costs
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

  // Exhibit: what has to be true
  const lives = data.whtbt.lives;
  const wt = lives.flatMap(([life, ...v]) => data.whtbt.waccs.map((w, j) => ({ life: `${life} years`, wacc: w, capex: v[j] })));
  const best = lives[lives.length - 1][1];
  const hIdx = data.whtbt.waccs.findIndex((w) => Math.abs(w - h.wacc) < 1e-9);
  const hole = h.capexDisclosed - lives[0][hIdx + 1];

  // Exhibit: Shapley bridge
  const steps = ["Energy yield", "Return accepted (and life)", "Capex", "O&M"].map((k) => ({ k, v: wf[k] })).sort((a, b) => a.v - b.v);
  const orders = steps.reduce((n, _, i) => n * (i + 1), 1);
  let lvl = start;
  const bridge = [
    { name: "IRENA global average", y1: 0, y2: start, kind: "end" as const, label: start.toFixed(1) },
    ...steps.map(({ k, v }) => ({ name: k.replace(" (and life)", ""), y1: lvl + v, y2: (lvl += v) - v, kind: "step" as const, label: v.toFixed(1) })),
    { name: "Najran, real", y1: 0, y2: real, kind: "end" as const, label: real.toFixed(1) },
    { name: "Flat nominal basis", y1: real, y2: end, kind: "basis" as const, label: `+${(end - real).toFixed(1)}` },
    { name: "Najran tariff", y1: 0, y2: end, kind: "end" as const, label: end.toFixed(1) },
  ];

  // Chapter 4: what changed since Najran
  const rates = dr.rates;
  const scen = dr.scenarios;
  const [calm, shut] = [scen[0], scen[scen.length - 1]];
  const inBridge = scen.find((s) => Math.abs(s.tariff - dr.r8Now) < 1e-9);
  const ksaSteps = dr.bridge.slice(1).sort((a, b) => b.delta! - a.delta!);
  const omanSteps = dr.omanBridge.slice(1).sort((a, b) => b.delta! - a.delta!);
  const omanStart = dr.omanBridge[0].value;
  const span = Math.max(dr.r8Now - dr.bridge[0].value, dr.omanNow - omanStart);
  const bridgeRows = (b: typeof dr.bridge) => b.map((s) => [s.step, fix(s.value, 4), s.delta === null ? "" : fix(s.delta, 4)]);
  const sunNil = dr.omanBridge.find((s) => s.step === "Site sun")?.delta === 0;

  // Chapter 5: credit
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

  // Chapter 7: the roadmap, windowed around today so the dense months stay legible
  const reach = 2 * 365.25 * 864e5; // two years either side of today, in ms
  const inWindow = (d: string) => Math.abs(when(d).getTime() - when(meta.asOf).getTime()) <= reach;
  const shown = rd.events.filter((e) => inWindow(e.date));
  const outside = rd.events.filter((e) => !inWindow(e.date));
  const streams = [...rd.events.reduce((m, e) => m.set(e.stream, (m.get(e.stream) ?? 0) + 1), new Map<string, number>())].sort((a, b) => b[1] - a[1]).map(([s]) => s);
  const label = (e: (typeof rd.events)[number]) => (e.value !== null && e.unit ? qty(e.value, e.unit) : "");
  const ahead = rd.events.filter((e) => e.status === "planned" && when(e.date) >= when(meta.asOf.slice(0, 7))).sort((a, b) => a.t - b.t);
  const country = (c: string) => (c === "KSA" ? "Saudi Arabia" : c === "Region" ? "Region" : c);

  // Chapter 8: what solar frees
  const brent = tr.oil.brent;
  const peakMonth = month(ev.BRENT_PEAK.date);
  const impactSeries = ["Tariffs paid", `Oil value at Brent USD ${brent.base} (base case)`, `at USD ${brent.nov26} (${month(brent.nov26Date)})`, `at USD ${brent.peak} (${peakMonth} peak)`];
  const fleets = tr.oil.rows.map((r, i) => ({ ...r, f: [op, ct][i], name: `${r.fleet}, ${[op, ct][i].gw.toFixed(1)} GW` }));
  const nama = tr.nama;
  const gas = tr.gas;
  const link = tr.link;
  const hydrom = tr.hydrom;
  const linkCents = link.valueUsdm / link.twh / 10;

  const miniMax = Math.max(h.gas, h.omanCommercial, h.omanMoves);
  const mini: [string, number, boolean][] = [["As today", h.omanCommercial, false], ["Saudi-style design", h.omanMoves, false], ["Gas fuel cost", h.gas, true]];
  const namaMini: [string, number, string][] = [["Nama PWP average", nama.avgC, "cost"], ["Oman solar, Saudi-style", h.omanMoves, ""], ["Najran tariff", h.tariff, "ksa"]];

  // Image credits, one line per licence
  const credits = [...data.images.filter((i, k, a) => a.findIndex((j) => j.source_url === i.source_url) === k)
    .reduce((m, i) => m.set(`${i.credit}|${i.license}`, [...(m.get(`${i.credit}|${i.license}`) ?? []), i]), new Map<string, typeof data.images>())];
  // The hero comes in several widths of one scene; the widest is the fallback src
  const heroes = data.images.filter((i) => i.subject === "shuaibah-hero").sort((a, b) => b.width - a.width);
  const hero = heroes[0];
  // Satellite views of plants on the map, and context scenes that render only once their rows reach case.json
  const sat = data.images.flatMap((i) => {
    const p = map.projects.find((q) => q.id === i.subject);
    return p ? [{ i, p }] : [];
  });
  const scene = (subject: string) => data.images.find((i) => i.subject === subject);
  const [hormuz, qalhat, yanbu, rasTanura] = ["HORMUZ", "QALHAT", "YANBU", "RAS_TANURA"].map(scene);
  // The same Oman plant's WACC at Oman's rating against Saudi Arabia's, from the credit ladder
  const waccGap = cr.ladder[rung(omanRating)].wacc - cr.ladder[rung(ksaRating)].wacc;
  const saudiNames = [country("KSA"), String(cmp.Buyer.ksa)];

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
        <section className="hero" aria-labelledby="question">
          <img className="hero-img" src={`/img/${hero.file}`} srcSet={heroes.map((i) => `/img/${i.file} ${i.width}w`).join(", ")} sizes="100vw"
            width={hero.width} height={hero.height} alt={hero.alt} fetchPriority="high" decoding="async" />
          <div className="hero-body wrap">
            <div className="hero-lede">
              <p className="award-kicker">
                {najran.project} solar PV, {(h.najran.mw / 1000).toFixed(1)} GW, {najran.track} Round {awardRound}, awarded {month(h.najran.date)}
              </p>
              <p className="award">
                {h.tariff.toFixed(5)}
                <span className="unit">US cents per kWh, flat for {ppaYears} years: the lowest solar tariff Saudi Arabia has signed</span>
              </p>
              <h1 id="question">Can Oman buy solar power as cheaply as Saudi Arabia?</h1>
              <p className="dek">
                Oman&apos;s single buyer, Nama PWP, wants to know whether Saudi Arabia&apos;s record tariffs can be repeated in its market. This
                case rebuilds every Saudi award from public data to find what drives a {h.tariff.toFixed(1)}-cent bid, and which parts of it travel.
              </p>
              <p className="cta">
                <a className="primary" href="#calculator">Try the calculator</a>
                <a href="/downloads/NREP_Tariff_Replicability.pdf">Read the deck</a>
              </p>
            </div>
            <ol className="findings">
              <li>
                <span>
                  <b><Flag iso="sa" label="Saudi Arabia" />The record is real, but it is not a cost.</b> At its disclosed cost of USD {h.capexDisclosed}/kWac, Najran&apos;s bid
                  returns {pct(h.irr)} a year before leverage, below the {pct(h.kd, 2)} its lenders charge. In real terms it is {cents(h.real)}.
                </span>
              </li>
              <li>
                <span>
                  <b><Flag iso="sa" label="Saudi Arabia" />About {pct(shareSun, 0)} of the gap to the global average is sunshine and cost; {pct(shareRet, 0)} is the return sponsors accept.</b>
                  Building and running Najran costs {cents(h.preFin)} before any return, so the bid leaves {cents(h.left)} for capital.
                </span>
              </li>
              <li>
                <span>
                  <b><Flag iso="om" />Oman can copy the design, not the returns, and still beat gas.</b> Credit support, GW-scale sites and {ppaYears}-year PPAs take it
                  from {cents(h.omanCommercial)} to {cents(h.omanMoves)}, below the {cents(h.gas)} fuel cost of its gas power and worth about
                  USD {Math.round(o.movesValue)}m a year by {planYear}.
                </span>
              </li>
            </ol>
          </div>
          <p className="hero-credit">{hero.credit}</p>
        </section>

        <section className="wrap kpis bento" aria-label="Headline figures">
          <div className="kpi">
            <Flag iso="sa" />
            <p className="kpi-v">{h.contractedGw.toFixed(0)}<small>GW</small></p>
            <p>of utility solar contracted by Saudi Arabia since {firstYear}</p>
          </div>
          <div className="kpi wide">
            <Flag iso="om" label="Oman" />
            <p className="kpi-v">{nama.xNajran.toFixed(1)}×<small>Najran</small></p>
            <ul className="mini" aria-label="Nama PWP's average cost against solar, US cents per kWh">
              {namaMini.map(([l, v, c]) => (
                <li key={l} className={c || undefined}>{l}<span><i style={{ width: `${(v / nama.avgC) * 100}%` }} /><b>{v.toFixed(2)}</b></span></li>
              ))}
            </ul>
            <p>What Nama PWP paid on average for power in its latest annual report</p>
          </div>
          <div className="kpi">
            <Flag iso="sa" label="Saudi Arabia" />
            <p className="kpi-v">{dr.r8Now.toFixed(2)}<small>¢/kWh</small></p>
            <p>what Najran&apos;s bid would need if priced today</p>
          </div>
          <div className="kpi dark wide">
            <Flag iso="om" />
            <p className="kpi-v">{cents(h.omanMoves)}<small>a kWh</small></p>
            <ul className="mini" aria-label="Oman solar tariff against gas, US cents per kWh">
              {mini.map(([l, v, ref]) => (
                <li key={l} className={ref ? "ref" : undefined}>{l}<span><i style={{ width: `${(v / miniMax) * 100}%` }} /><b>{v.toFixed(2)}</b></span></li>
              ))}
            </ul>
            <p>What Oman could pay for solar with Saudi-style tender design</p>
          </div>
          <div className="kpi">
            <Flag iso="om" />
            <p className="kpi-v">{cr.perNotch.toFixed(3)}<small>¢</small></p>
            <p>added to Oman&apos;s solar tariff by each notch of credit rating</p>
          </div>
          <div className="kpi">
            <Flag iso="sa" />
            <p className="kpi-v">{op.kbd.toFixed(0)}<small>kb/d</small></p>
            <p>of crude freed for export by Saudi solar running now</p>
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
                  Saudi Arabia has contracted {h.contractedGw.toFixed(0)} GW of utility solar since {firstYear}, through open SPPC rounds and deals
                  negotiated with PIF-backed sponsors. Every plant sells to one buyer at a flat price for {ppaYears} years.
                </p>
                <div className="versus">
                  <h3 className="block">
                    Oman&apos;s sites yield {pct(yieldShare, 0)} of Najran&apos;s, but its buyer is rated {notches} notches lower and its PPAs run {ppaGap} years shorter
                  </h3>
                  <table className="vs">
                    <thead>
                      <tr>
                        <th scope="col" className="vs-a"><span className="vs-who"><Flag iso="sa" size={28} />Saudi Arabia</span></th>
                        <td />
                        <th scope="col" className="vs-b"><span className="vs-who"><Flag iso="om" size={28} />Oman</span></th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.compare.map((c) => {
                        const pair = typeof c.ksa === "number" && typeof c.oman === "number" ? [c.ksa, c.oman] : null;
                        const top = pair ? Math.max(...pair) : 0;
                        return (
                          <tr key={c.label}>
                            <td className="vs-a">{showCmp(c.ksa, c.unit)}</td>
                            <th scope="row">
                              {c.label}
                              {pair && top > 0 && (
                                <span className="vs-bar" aria-hidden="true">
                                  {pair.map((v, k) => <i key={k} style={{ width: `${(v / top) * 100}%` }} />)}
                                </span>
                              )}
                              {gapCmp(c) && <small>{gapCmp(c)}</small>}
                            </th>
                            <td className="vs-b">{showCmp(c.oman, c.unit)}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                  <details className="as-table">
                    <summary>See as a table</summary>
                    <div className="table-wrap">
                      <table>
                        <thead>
                          <tr><th scope="col"><span className="sr">Measure</span></th><th scope="col">Saudi Arabia</th><th scope="col">Oman</th><th scope="col" className="n">Oman against Saudi</th></tr>
                        </thead>
                        <tbody>
                          {data.compare.map((c) => (
                            <tr key={c.label}>
                              <th scope="row">{c.label}</th>
                              <td><b>{showCmp(c.ksa, c.unit)}</b></td>
                              <td><b>{showCmp(c.oman, c.unit)}</b></td>
                              <td className="n">{gapCmp(c)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </details>
                </div>
                <Working>
                  <p>
                    Oman has bought {om.gw} GW since {om.since}, in {om.projects} plants of {om.mw} MW, on PPAs of {om.ppaMin} to {om.ppaMax} years.
                    All {h.contractedGw.toFixed(0)} GW of the Saudi solar is sold to one state buyer.
                  </p>
                  <p>
                    In the comparison, each bar is drawn against the larger of the two values in its row: Saudi Arabia&apos;s grows left, Oman&apos;s
                    grows right. The right-hand note is Oman against Saudi Arabia.
                  </p>
                </Working>
              </div>
              <div className="fig">
                <Exhibit id="history" file="saudi-solar-tariffs.csv"
                  title={`All ${tb.count} Saudi solar awards of ${tb.year} cleared between ${tb.low.toFixed(2)} and ${tb.high.toFixed(2)}¢, ${pct(tb.low / h.irena, 0)} to ${pct(tb.high / h.irena, 0)} of IRENA's ${h.irena.toFixed(1)}¢ global average`}
                  sub="Each dot is an award, in US cents per kWh, flat for the PPA term"
                  note={`model Tracker and Engine tabs; ${cite("S21")} (real LCOE for plants commissioned that year)`}
                  sources={src("S14", "S21", "S43")}
                  table={{ columns: ["Project", "Country", "Track", "Awarded", "MWac", "US¢/kWh"], rows: data.history.map((p) => [p.project, p.country, p.track, p.date, p.mw, fix(p.tariff, 5)]) }}>
                  <p className="legend">
                    <span><i style={{ background: "var(--amber)" }} />SPPC tender</span>
                    <span><i style={{ background: "var(--blue)" }} />PIF bilateral</span>
                    <span><i style={{ background: "var(--grey)" }} />UAE and Qatar tenders</span>
                  </p>
                  <HistoryChart points={data.history} irena={h.irena} irenaKsa={h.irenaKsa} />
                </Exhibit>
              </div>
            </div>
          </div>
        </section>

        <section className="chapter" id="map" aria-labelledby="map-h">
          <div className="wrap">
            <Head id="map" />
            <p className="finding">
              Saudi Arabia has the stronger sun and the faster deals: a median {mKsa} months from award to financial close, against {mOman} in Oman.
            </p>
            <Takeaways items={[
              ["sun", pct(ms.najranBeats, 0), "of Saudi grid cells yield less than Najran's site"],
              ["clock", <>{mKsa}<small>months</small></>, `median from award to financial close in Saudi Arabia; Oman takes ${mOman}`],
              ["deal", pct(bySponsor[0][1] / plantMw, 0), `of the awarded solar on the map is led by ${bySponsor[0][0]}`],
            ]} />
            <Exhibit id="yield-map" file="yield-and-projects.csv"
              title={`Sunshine is strongest inland and in the north-west; Najran's site beats ${pct(ms.najranBeats, 0)} of Saudi Arabia, while Oman's Ibri would beat only ${pct(ms.ibriBeatsSau, 0)}`}
              sub="Single-axis tracker yield from PVGIS, drawn as grid cells, with every utility solar project in both countries. Select a circle, or pick a plant from the list, for its tariff, sponsor and site yield."
              note={`${cite("S35")} at ${ms.cells} grid points; projects and tariffs from the model's Tracker and Engine tabs; borders from Natural Earth; base map from OpenFreeMap`}
              sources={src("S35", "S14", "S66")}
              table={{ columns: ["Measure", "kWh/kWp a year"], rows: [
                ["Saudi grid, lowest cell", fix(ms.sauMin, 0)], ["Saudi grid, highest cell", fix(ms.sauMax, 0)], ["Najran site", fix(ms.najran, 0)],
                ["Samtah site", fix(ms.samtah, 0)], ["Ibri site (Oman)", fix(ms.ibri, 0)], ["Oman grid, highest cell (Dhofar)", fix(ms.omnMax, 0)]] }}>
              <GulfMap />
            </Exhibit>

            <div className="space">
              <h3 className="block" id="space-h">From space: {sat.length} of the {map.projects.length} plants on the map</h3>
              <div className="space-scroll" role="region" aria-labelledby="space-h" tabIndex={0}>
                <ul>
                  {sat.map(({ i, p }) => (
                    <li key={i.file}>
                      <figure>
                        <img src={`/img/${i.file}`} width={i.width} height={i.height} alt={i.alt} loading="lazy" decoding="async" />
                        <figcaption>
                          <Flag iso={flagOf(p.country)} label={country(p.country)} /><b>{p.project}</b>
                          <span className="credit">{i.credit}</span>
                        </figcaption>
                      </figure>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            <section className="shell" id="deals" aria-labelledby="deals-h">
              <div className="split">
                <div>
                  <h3 className="block" id="deals-h">What the deal record shows</h3>
                  <p className="countries">
                    {["KSA", "Oman"].map((c) => (
                      <span key={c}><Flag iso={flagOf(c)} />{country(c)}: {deals.filter((d) => d.country === c).length} deals</span>
                    ))}
                  </p>
                  <Exhibit id="sponsors" file="lead-sponsors.csv"
                    title={`${bySponsor[0][0]} is lead sponsor on ${pct(bySponsor[0][1] / plantMw, 0)} of the awarded solar on the map; ${bySponsor[1][0]} is next with ${pct(bySponsor[1][1] / plantMw, 0)}`}
                    sub={`Awarded utility solar by lead sponsor, ${num(plantMw / 1000, 1)} GW in all. Each segment is one project.`}
                    note="model Tracker tab"
                    sources={src("S14", "S15", "S43", "S64")}
                    table={{ columns: ["Lead sponsor", "Project", "Country", "Track", "MWac"], rows: plants.map((p) => [p.sponsor, p.project, p.country, p.track, p.mw]) }}>
                    <p className="legend">
                      <span><i style={{ background: "var(--amber)" }} />SPPC tender</span>
                      <span><i style={{ background: "var(--blue)" }} />PIF bilateral</span>
                      <span><i style={{ background: "var(--teal)" }} />Oman tender</span>
                    </p>
                    <SponsorLeague plants={plants} />
                  </Exhibit>
                  <Working>
                    <p>
                      The record covers {deals.length} deals with a published award or financial close. {batch.length} projects, {num(batch.reduce((s, d) => s + d.mw, 0) / 1000, 1)} GW,
                      closed together in {month(batch[0].fc!)}{batchTracks.length === 1 && batchTracks[0] ? `, all on the ${batchTracks[0]} track, which signs and finances as a portfolio` : ""}.
                      {sameMonth > 0 && ` ${sameMonth} deals report only their close date, so award and close fall in the same month.`}
                    </p>
                    <p>
                      {topBank} lends to {topBankN} of the {lent.length} deals with named lenders{topBankN > nextBankN ? ", more than any other bank" : ""}. The
                      contractors named are {words(epcs)}. Debt per kW is public only
                      for {words(debt.map((d) => `${d.project} (USD ${num(d.debtPerKw!)})`))}.
                    </p>
                  </Working>
                </div>
                <div className="fig">
                  <Exhibit id="deal-timeline" file="solar-deals.csv"
                    title={`Saudi deals reach financial close a median ${mKsa} months after award; Oman's take ${mOman}`}
                    sub="Award, financial close and commercial operation for each deal with a published date. The thick segment is the time to financial close."
                    note="model Deals data, from the lender and sponsor announcements cited"
                    sources={src(...dealSources)}
                    table={{
                      columns: ["Project", "Country", "MWac", "Awarded", "Financial close", "Commercial operation", "Months to close", "Debt USD m", "Debt USD/kW", "EPC contractor", "Lenders"],
                      rows: deals.map((d) => [d.project, d.country, d.mw, d.award, d.fc ?? "", d.cod ?? "", d.months ?? "", d.debtUsdm ?? "", d.debtPerKw ?? "", d.epc ?? "", d.lenders ?? ""]),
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
              </div>
            </section>
          </div>
        </section>

        <section className="chapter" id="why" aria-labelledby="why-h">
          <div className="wrap">
            <Head id="why" />
            <div className="split">
              <div>
                <p className="finding">
                  Sunshine and cost explain {pct(shareSun, 0)} of Najran&apos;s discount to the global average; {pct(shareRet, 0)} is the low return its sponsor accepts.
                </p>
                <Takeaways items={[
                  ["plant", cents(h.preFin), "to build and run Najran per kWh, before any return"],
                  ["money", cents(h.left), `left for lenders, equity and tax from the ${cents(h.tariff)} bid`],
                  ["bank", pct(h.irr), `return before leverage at disclosed cost, below the ${pct(h.kd, 2)} lenders charge`],
                ]} />
                <p className="lead prose">At disclosed costs the bids barely pay back.</p>
                <Photo file="cm-kapsarc-pv.jpg"
                  caption={`Fixed-tilt panels at the KAPSARC solar park in Riyadh. Modules make up ${pct(vc.parts[0].value / h.preFin, 0)} of what Najran costs to build and run.`} />
                <Working>
                  <p>
                    The exhibits in this chapter split the tariff by who earns it, test what would have to be true for it to work, and attribute the
                    gap to the global average.
                  </p>
                  <h3>Who captures each slice</h3>
                  <div className="table-wrap">
                    <table>
                      <thead><tr><th scope="col">Slice</th><th scope="col">Who captures it</th></tr></thead>
                      <tbody>{vc.who.map(([k, v]) => <tr key={k}><th scope="row">{k}</th><td>{v}</td></tr>)}</tbody>
                    </table>
                  </div>
                </Working>
              </div>
              <div className="fig">
                <Exhibit id="cost-stack" file="najran-cost-stack.csv"
                  title={`Najran costs about ${cents(h.preFin)} to build and run before any return; its ${cents(h.tariff)} bid leaves ${cents(h.left)} for lenders, equity and tax, against ${cents(vc.ret + vc.tax)} at a commercial hurdle`}
                  sub="US cents per kWh. Cost before return is lifetime capex and O&M over lifetime energy, undiscounted"
                  note="model Value_chain tab; Najran at base capex, split by the bottom-up shares on the Capex tab"
                  sources={src("S43", "S18", "S20", "S51", "S52", "S53", "S54")}
                  table={{ columns: ["Slice", "US¢/kWh", "Who captures it"], rows: [
                    ...vc.parts.map((p) => [p.name, fix(p.value, 3), ""]),
                    ["Return on capital at the hurdle", fix(vc.ret, 3), vc.who[3][1]], ["Tax and Zakat", fix(vc.tax, 3), vc.who[4][1]],
                    ["Required at the hurdle", fix(h.required, 3), ""], ["Najran awarded tariff", fix(h.tariff, 5), ""]] }}>
                  <Waterfall steps={vcSteps.map((v) => ({ name: SHORT[v.name] ?? v.name, from: v.x1, to: v.x2, kind: v.kind === "part" ? ("step" as const) : v.kind }))}
                    bracket={{ from: SHORT["Return on capital at the hurdle"], to: SHORT["Tax and Zakat"], label: `${cents(vc.ret + vc.tax)} at a hurdle` }} />
                </Exhibit>
              </div>
            </div>

            <div className="pair">
              <Exhibit id="what-has-to-be-true" file="what-has-to-be-true.csv"
                title={`No mix of plant life and return in reach gets Najran to its disclosed cost: even ${lives[lives.length - 1][0]} years at a ${pct(data.whtbt.waccs[0], 0)} WACC supports only USD ${best.toFixed(0)}/kWac, against USD ${h.capexDisclosed}`}
                sub={`Capex at which Najran's tariff earns each WACC, after tax. At the ${pct(h.wacc)} hurdle over ${lives[0][0]} years the hole is USD ${hole.toFixed(0)}/kWac, about USD ${((hole * data.whtbt.mw) / 1000).toFixed(0)}m on Najran's ${(data.whtbt.mw / 1000).toFixed(1)} GW`}
                note={`model Value_chain tab; lives beyond ${ppaYears} years assume the PPA is extended at the same tariff`}
                sources={src("S43")}
                table={{ columns: ["Life (years)", ...data.whtbt.waccs.map((w) => `WACC ${pct(w)}`)], rows: lives.map(([l, ...v]) => [l, ...v.map((x) => fix(x, 0))]) }}>
                <p className="legend">
                  {lives.map(([l], i) => <span key={l}><i style={{ background: ["var(--grey)", "var(--blue)", "var(--amber)"][i] }} />{l}-year life</span>)}
                  <span>Dashed line: disclosed cost</span>
                </p>
                <WhtbtChart points={wt} disclosed={h.capexDisclosed} hurdle={h.wacc} />
              </Exhibit>

              <Exhibit id="irena-bridge" file="irena-to-najran-bridge.csv"
                title={`Of the USD ${gap.toFixed(0)}/MWh gap from IRENA's global average to Najran, energy yield explains ${(-wf["Energy yield"]).toFixed(0)}, accepted return ${(-wf["Return accepted (and life)"]).toFixed(0)}, capex ${(-wf["Capex"]).toFixed(0)} and O&M ${(-wf["O&M"]).toFixed(0)}`}
                sub={`USD/MWh on IRENA's basis (real, per kWdc, before tax). Each bar is the driver's average effect over all ${orders} orders of change (Shapley)`}
                note={`model Bridge tab; ${cite("S21")}`}
                sources={src("S21", "S14")}
                table={{ columns: ["Step", "USD/MWh"], rows: data.bridge.map((b) => [b.name, fix(b.value, 2)]) }}>
                <Waterfall unit="USD/MWh" digits={1} steps={bridge.map((b) => ({
                  name: b.name, from: b.kind === "end" ? 0 : b.kind === "basis" ? b.y1 : b.y2, to: b.kind === "step" ? b.y1 : b.y2,
                  kind: b.name === "Najran tariff" ? ("bid" as const) : b.kind === "end" ? ("total" as const) : ("step" as const) }))} />
              </Exhibit>
            </div>
          </div>
        </section>

        <section className="chapter" id="cost" aria-labelledby="cost-h">
          <div className="wrap">
            <Head id="cost" />
            <div className="split">
              <div>
                <p className="finding">
                  Priced today on a Round {bidRound} site, Najran&apos;s record bid would need about {cents(dr.r8Now)} a kWh, {pct(dr.r8Now / h.tariff - 1, 0)} more.
                </p>
                <Takeaways items={[
                  ["trend", `+${cents(ksaSteps[0].delta!, 3)}`, `from ${ksaSteps[0].step.toLowerCase()}, the largest step since Najran`],
                  ["ship", `+${cents(shut.tariff - calm.tariff, 3)}`, "from open shipping to a strait closed for the whole build"],
                  ["deal", cents(r7.midAvg), `most likely Round ${bidRound} price if bidders accept Round ${awardRound} returns`],
                ]} />
                <p className="lead prose">
                  Since Round {awardRound} was awarded, module prices have risen, Gulf shipping carries a war-risk premium and US long rates are higher.
                </p>
                <h3 className="block">Rates since the {month(ev.FED_HIKE.date)} rise</h3>
                <div className="kpis duo">
                  <div className="kpi">
                    <p className="kpi-v">{pct(rates.fedUpper, 2)}</p>
                    <p>top of the Fed&apos;s target range</p>
                  </div>
                  <div className="kpi">
                    <Flag iso="sa" label="Saudi Arabia" />
                    <p className="kpi-v">{pct(rates.sama, 2)}</p>
                    <p>SAMA&apos;s policy rate</p>
                  </div>
                  <div className="kpi">
                    <Flag iso="om" />
                    <p className="kpi-v">{pct(rates.cbo, 2)}</p>
                    <p>the Central Bank of Oman&apos;s policy rate</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">{signed(rates.move * 1e4)}<small>bp</small></p>
                    <p>on the US ten-year Treasury</p>
                  </div>
                </div>
                <div className={hormuz ? "scen with-photo" : "scen"}>
                  <ul className="scenarios" aria-label="Hormuz shipping cases for a bid priced today">
                    {scen.map((s) => (
                      <li key={s.name} className={s === inBridge ? "used" : undefined}>
                        <Icon name="ship" size={22} />
                        <b>{s.name}</b>
                        <span className="scen-v">{cents(s.tariff, 3)}</span>
                        <span className="scen-p">USD {s.warRisk}/kWac war-risk premium</span>
                        {s === inBridge && <em>used below</em>}
                      </li>
                    ))}
                  </ul>
                  {hormuz && (
                    <Photo file={hormuz.file}
                      caption={`The Strait of Hormuz from space. In the ${shut.name.toLowerCase()} case a bid carries a USD ${shut.warRisk}/kWac war-risk premium.`} />
                  )}
                </div>
                <Exhibit id="hormuz-cases" file="hormuz-scenarios.csv"
                  title={`From open shipping to a strait closed for the whole build, a bid priced today moves only from ${cents(calm.tariff, 3)} to ${cents(shut.tariff, 3)}`}
                  sub={`US cents per kWh. Each case adds a war-risk premium to delivered capex: ${scen.map((s) => `USD ${s.warRisk}/kWac for ${s.name.toLowerCase()}`).join(", ")}.${inBridge ? ` The bridges below use ${inBridge.name.toLowerCase()}.` : ""}`}
                  note="model Drivers tab; the war-risk premium is an assumption with a range"
                  sources={src("S77", "S32")}
                  table={{ columns: ["Case", "War-risk premium (USD/kWac)", "US¢/kWh"], rows: [["Najran bid", "", fix(h.tariff, 5)], ...scen.map((s) => [s.name, s.warRisk, fix(s.tariff, 4)])] }}>
                  <PriceLadder zoom digits={3} marks={[{ label: "Najran bid", value: h.tariff, iso: "sa", kind: "ref" as const },
                    ...scen.map((s) => ({ label: s.name, value: s.tariff, kind: s === inBridge ? ("focus" as const) : ("ksa" as const) }))]} />
                </Exhibit>
                <Working>
                  <p>
                    The Round {bidRound} forecast holds Round {awardRound} returns; the bridges below add each change since, in the same engine. The
                    headline figure prices Najran&apos;s bid on a Round {bidRound} site, {pct(dr.r8Now / h.tariff - 1, 0)} above the record.
                  </p>
                  <p>
                    The floor of the Fed&apos;s target range is {pct(rates.fedLower, 2)}. SAMA&apos;s rate was raised with the Fed under the riyal&apos;s
                    dollar peg, and the Central Bank of Oman&apos;s with the Fed under the rial&apos;s peg.
                  </p>
                  <p>
                    The US ten-year Treasury averaged {pct(rates.ust2026, 2)} in {nowYear} against {pct(rates.ust2025, 2)} the year before. That move
                    adds {(rates.toReturn * 100).toFixed(2)} points to the return a bidder needs.
                  </p>
                </Working>
              </div>
              <div className="fig">
                <Exhibit id="round-forecast" file={`round-${bidRound}-forecast.csv`} badge={`Forecast made ${fullDate(meta.asOf)}, before any Round ${bidRound} award`}
                  title={`If Round ${bidRound} bidders accept Round ${awardRound} returns, the ${r7.sites.length} sites should clear at ${cents(Math.min(...r7.sites.map((s) => s.low)))} to ${cents(Math.max(...r7.sites.map((s) => s.high)))}, most likely near ${cents(r7.midAvg)}`}
                  sub={`Bars run from Najran's return (${pct(r7.rates.low)}) to the highest Round ${awardRound} return (${pct(r7.rates.high)}); the tick is the MW-weighted Round ${awardRound} return (${pct(r7.rates.mid)}). Same engine and disclosed cost, each site's PVGIS yield`}
                  note={`model Forecast tab; bids closed on ${fullDate(r7.bidsClosed)}`}
                  sources={src("S66", "S67", "S35")}
                  table={{ columns: ["Site", "Region", "MWac", "kWh/kWac", "Low ¢", "Mid ¢", "High ¢"],
                    rows: r7.sites.map((s) => [s.project, s.region, s.mw, fix(s.energy, 0), fix(s.low, 3), fix(s.mid, 3), fix(s.high, 3)]) }}>
                  <RangeChart rows={[
                    ...r7.sites.map((s) => ({ name: `${s.project} (${(s.mw / 1000).toFixed(1)} GW)`, low: s.low, mid: s.mid, high: s.high, kind: "site" as const })),
                    { name: `Round ${awardRound} awards, actual`, low: r7.r6[0], high: r7.r6[1], kind: "actual" as const },
                  ]} />
                </Exhibit>
              </div>
            </div>

            <div className="pair">
              <Exhibit id="bridge-ksa" file="najran-to-today.csv"
                title={`Priced today, Najran's bid would need ${cents(dr.r8Now, 3)}; the largest steps are ${ksaSteps[0].step.toLowerCase()} and ${ksaSteps[1].step.toLowerCase()}`}
                sub={`US cents per kWh, one input at a time: modules from USD ${dr.inputs.moduleBuild.toFixed(3)} to ${dr.inputs.modNov26.toFixed(3)}/Wdc, a USD ${dr.inputs.warRisk}/kWac war-risk premium, the ${signed(rates.move * 1e4)} bp move in US long rates, then the average Round ${bidRound} site's yield instead of Najran's`}
                note="model Drivers tab"
                sources={src("S69", "S23", "S50", "S77")}
                table={{ columns: ["Step", "US¢/kWh after the step", "Change"], rows: bridgeRows(dr.bridge) }}>
                <StepBridge steps={dr.bridge} start="Najran bid" end="Priced today" span={span} kind="ksa" />
              </Exhibit>
              <Exhibit id="bridge-oman" file="oman-to-today.csv"
                title={`The same changes lift Oman's Saudi-style case from ${cents(omanStart, 3)} to ${cents(dr.omanNow, 3)}; the largest step is ${omanSteps[0].step.toLowerCase()}`}
                sub={`US cents per kWh, from Oman with credit support, GW-scale sites and ${omanMoves.years}-year PPAs.${sunNil ? " The site stays the same, so site sun adds nothing." : ""} Both bridges share one scale.`}
                note="model Drivers tab"
                sources={src("S69", "S50", "S72")}
                table={{ columns: ["Step", "US¢/kWh after the step", "Change"], rows: bridgeRows(dr.omanBridge) }}>
                <StepBridge steps={dr.omanBridge} start="Oman, Saudi-style" end="Priced today" span={span} kind="oman" />
              </Exhibit>
            </div>

            <div className="tool" id="calculator">
              <h3>Try it: what tariff does a plant need?</h3>
              <p className="prose">
                Move the inputs and the required tariff updates with the formula from the model&apos;s Engine tab. The buttons load the model&apos;s
                own cases; each one reproduces the workbook&apos;s result, and a test in the repository checks the match.
              </p>
              <Calculator
                presets={data.presets as Preset[]}
                sites={data.sites}
                heatRate={o.heatRate}
                marks={[
                  { label: "Najran bid", value: h.tariff, color: "amber" },
                  { label: "Oman gas fuel", value: h.gas, color: "muted" },
                  { label: "IRENA global", value: h.irena, color: "grey" },
                  { label: "LNG value", value: h.lng, color: "grey" },
                ]}
              />
            </div>
          </div>
        </section>

        <section className="chapter" id="credit" aria-labelledby="credit-h">
          <div className="wrap">
            <Head id="credit" />
            <div className="intro">
              <div>
                <p className="finding">Each notch of Oman&apos;s credit rating adds about {cr.perNotch.toFixed(3)}¢ to its solar tariff.</p>
                <Takeaways items={[
                  ["shield", <>{cr.notches}<small>notches</small></>, `between Saudi Arabia's ${ksaRating} and Oman's ${omanRating} at Moody's`],
                  ["bank", <>{signed(waccGap * 1e4)}<small>bp</small></>, "on the same plant's WACC at Oman's rating instead of Saudi Arabia's"],
                  ["risk", `${alike} of ${ksaRisks.length}`, "main PPA risks sit with the same party in both markets"],
                ]} />
                <p className="lead prose">
                  Moody&apos;s rates Saudi Arabia {ksaRating} and Oman {omanRating}, {cr.notches} notches apart, and keeps Nama PWP level with its
                  sovereign.
                </p>
              </div>
              <div className="kpis duo">
                <div className="kpi">
                  <p className="kpi-v">{cr.perNotch.toFixed(3)}<small>¢</small></p>
                  <p>per notch on average, from {ksaRating} to {omanRating}</p>
                </div>
                <div className="kpi">
                  <p className="kpi-v">{cr.support.toFixed(3)}<small>¢</small></p>
                  <p>a kWh saved if Nama PWP&apos;s contracts carried Saudi-grade credit</p>
                </div>
                <div className="kpi dark">
                  <p className="kpi-v">USD {Math.round(cr.supportUsdm)}<small>m a year</small></p>
                  <p>that saving on Nama PWP&apos;s {planYear} solar plan</p>
                </div>
                <div className="kpi">
                  <Flag iso="om" />
                  <p className="kpi-v">+{cr.downgrade.toFixed(3)}<small>¢</small></p>
                  <p>if Oman fell one notch, to {down.rating}</p>
                </div>
              </div>
            </div>
            <div className="split">
              <div>
                <h3 className="block">The ratings behind each buyer</h3>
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
                <Working>
                  <p>
                    Re-pricing one GW-scale, {omanMoves.years}-year Oman tender at each rating puts Saudi-grade credit support at {cents(cr.support, 3)} a
                    kWh, about USD {Math.round(cr.supportUsdm)}m a year on the solar in Nama PWP&apos;s {planYear} plan. That plan has{" "}
                    {o.twh2031.toFixed(1)} TWh of solar.
                  </p>
                  <p>
                    The ladder keeps every input of Oman&apos;s case fixed except the cost of capital. Debt pays each rating&apos;s default spread over the
                    same base, and equity moves with it, so the two ends match Saudi and Omani financing. A buyer rated like Saudi Arabia would pay
                    {" "}{cents(cr.ladder[rung(ksaRating)].tariff, 3)}; at Oman&apos;s own rating the same plant needs {cents(cr.ladder[rung(omanRating)].tariff, 3)}.
                  </p>
                  <p>A rating of {down.rating} is below investment grade.</p>
                </Working>
              </div>
              <div className="fig">
                <Exhibit id="ladder" file="credit-ladder.csv"
                  title={`From ${ksaRating} to ${omanRating}, each notch adds about ${cr.perNotch.toFixed(3)}¢, so credit support that closes the ${cr.notches}-notch gap saves ${cents(cr.support, 3)} a kWh`}
                  sub={`US cents per kWh for Oman's tender with GW-scale sites and ${omanMoves.years}-year PPAs, re-priced at each Moody's rating. Only the buyer's credit changes.`}
                  note="model Credit tab; default spreads from Damodaran"
                  sources={src("S22", "S85", "S89")}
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

            <Exhibit id="risk-matrix" file="risk-allocation.csv" toggle={false}
              title={alike === ksaRisks.length
                ? `Oman's PPAs put each of the ${ksaRisks.length} main risks with the same party as Saudi Arabia's; what differs is the credit of the buyer and the state behind it`
                : `Oman's PPAs put ${alike} of ${ksaRisks.length} main risks with the same party as Saudi Arabia's`}
              sub="Who carries each risk under the solar PPAs. Switch markets to compare how each contract handles it. Where clause text is not public, the entry follows typical Gulf IPP practice and says so."
              note="model Credit tab, from PPA, lender and rating agency disclosures"
              sources={src("S09", "S14", "S51", "S84", "S85")}
              table={{ columns: ["Market", "Risk", "Buyer", "Sponsor", "Lenders", "Government", "How the contract handles it"],
                rows: cr.matrix.map((m) => [m.market, m.risk, m.buyer ?? "", m.sponsor ?? "", m.lender ?? "", m.government ?? "", m.mechanism]) }}>
              <RiskMatrix rows={cr.matrix} markets={[{ id: "KSA", label: "Saudi Arabia", iso: "sa" }, { id: "Oman", label: "Oman", iso: "om" }]} />
            </Exhibit>
          </div>
        </section>

        <section className="chapter" id="oman" aria-labelledby="oman-h">
          <div className="wrap">
            <Head id="oman" />
            <div className="split">
              <div>
                <p className="finding">
                  With credit support, GW-scale sites and {omanMoves.years}-year PPAs, Oman&apos;s solar could cost {cents(h.omanMoves)}, below the fuel cost of its gas power.
                </p>
                <Takeaways items={[
                  ["solar", `${signed(-(h.omanCommercial - h.omanMoves), 2)}¢`, `from credit support, GW-scale sites and ${omanMoves.years}-year PPAs`],
                  ["gas", cents(h.gas), "fuel cost of Oman's gas power, the price solar has to beat"],
                  ["money", <>USD {Math.round(o.movesValue)}<small>m a year</small></>, `from those three moves, on the solar in Nama PWP's ${planYear} plan`],
                ]} />
                <p className="lead prose">
                  Three tender choices close most of the gap to a Saudi-quality site. The fourth lever, bidder appetite, is the part Nama PWP cannot design.
                </p>
                <Working>
                  <p>
                    Oman has bought {om.gw} GW of solar so far, in {om.mw} MW lots. The headline {cents(h.omanMoves)} is set against today&apos;s
                    terms and the fuel cost of Oman&apos;s gas power.
                  </p>
                  <p>
                    Its gas price is not published, but solar wins as long as gas costs more than USD {o.breakeven[0].toFixed(1)}/MMBtu today,
                    or {o.breakeven[1].toFixed(1)} with the moves, against an assumed {o.gasPrice.toFixed(2)}.
                  </p>
                </Working>
              </div>
              <div className="fig">
                <Exhibit id="oman-cases" file="oman-cases.csv"
                  title={`With Saudi-style tender design Oman could reach about ${cents(o.cases[2].value, 1)}, below the ${cents(h.gas, 1)} fuel cost of gas power at regulated prices and ${cents(h.lng, 1)} at LNG export value`}
                  sub="US cents per kWh. Cases add one change at a time; gas bars are fuel cost only, before any capacity value"
                  note={`model Oman tab; gas price escalated from the regulated price set in ${year(SOURCES.S31.date)}; LNG at a Brent-linked netback; Oman risk from Damodaran`}
                  sources={src("S22", "S25", "S31", "S32")}
                  table={{ columns: ["Case", "US¢/kWh"], rows: [...o.cases.map((c) => [c.label, fix(c.value, 3)]), ["Gas fuel cost, regulated price", fix(h.gas, 3)], ["Gas fuel cost, LNG export value", fix(h.lng, 3)]] }}>
                  <PriceLadder marks={[
                    ...o.cases.map((c, i) => ({ label: c.label, value: c.value, iso: "om", kind: i === 2 ? ("focus" as const) : ("oman" as const) })),
                    { label: "Najran tariff", value: h.tariff, iso: "sa", kind: "ksa" as const },
                    { label: "Gas fuel cost, regulated price", value: h.gas, kind: "ref" as const },
                    { label: "Gas fuel cost, LNG export value", value: h.lng, kind: "ref" as const },
                  ]} />
                </Exhibit>
              </div>
            </div>

            <Exhibit id="four-moves" file="four-moves.csv" toggle={false}
              title={`Four moves for Nama PWP, in order of what it controls; the first three are worth about USD ${Math.round(o.movesValue)}m a year on the solar in its ${planYear} plan`}
              sub={`On ${o.twh2031.toFixed(0)} TWh of solar in ${planYear}, every tenth of a cent off the tariff is worth USD ${o.per01.toFixed(0)}m a year. The gas that solar saves is worth USD ${Math.round(o.gasValue)}m at the regulated price and USD ${(o.lngValue / 1000).toFixed(2)}bn as LNG`}
              note={`model Oman and Impact tabs; ${cite("S55")}; Oman's record from the Tracker tab`}
              sources={src("S55", "S60", "S62", "S64", "S25", "S22")}
              table={{ columns: ["Move", "What it changes", "Effect on tariff (¢)", "USD m a year", "Saudi precedent", "Oman so far"],
                rows: o.moves.map((m, i) => [`${i + 1}. ${m.move}`, m.what, fix(-m.cents, 2), fix(m.usdm, 0), m.saudi, m.oman]) }}>
              <div className="table-wrap">
                <table className="wide">
                  <thead>
                    <tr><th>Move</th><th>What it changes</th><th className="n">Effect on tariff</th><th className="n">USD m a year</th><th>Saudi precedent</th><th>Oman so far</th></tr>
                  </thead>
                  <tbody>
                    {o.moves.map((m, i) => (
                      <tr key={m.move}>
                        <td>{i + 1}. {m.move}</td><td>{m.what}</td>
                        <td className="n">{i === o.moves.length - 1 ? "up to " : ""}-{m.cents.toFixed(2)}¢</td>
                        <td className="n">{i === o.moves.length - 1 ? "up to " : ""}{Math.round(m.usdm)}</td>
                        <td>{m.saudi}</td><td>{m.oman}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Exhibit>
          </div>
        </section>

        <section className="chapter" id="next" aria-labelledby="next-h">
          <div className="wrap">
            <Head id="next" />
            <div className="intro">
              <div>
                <p className="finding">
                  Saudi Arabia has opened Round {nextRound}; Nama PWP plans RFPs for {qty(ev.OMN_RFP26.value!, ev.OMN_RFP26.unit!)} of solar by {month(ev.OMN_RFP26.date)},
                  and Oman&apos;s direct link to the GCC grid follows in {month(ev.GCCIA_SVC.date)}.
                </p>
                <Takeaways items={[
                  ["calendar", ahead.length, `planned milestones from ${month(meta.asOf)} on`],
                  ["grid", <>{num(g.linkMw)}<small>MW</small></>, `Oman's direct link to the GCC grid, due ${month(ev.GCCIA_SVC.date)}`],
                  ["battery", <>{g.bessGwhPerSolarGw.toFixed(2)}<small>GWh</small></>, "of Saudi battery storage for each GW of solar running"],
                ]} />
                <p className="lead prose">
                  In {nowYear} the tenders shared the calendar with a war, a rate rise and the first Saudi battery awards, and each changed either what a
                  bid costs or what solar output is worth.
                </p>
              </div>
              <div>
                <h3 className="block">Next on the calendar</h3>
                <ol className="agenda">
                  {ahead.map((e) => (
                    <li key={e.id}>
                      <time dateTime={e.date}>{month(e.date)}</time>
                      <span>{e.event}{label(e) && <b>, {label(e)}</b>}<small>{country(e.country)}, {e.stream.toLowerCase()}</small></span>
                    </li>
                  ))}
                </ol>
              </div>
            </div>
            <Exhibit id="roadmap" file="roadmap.csv"
              title={`${ahead.length} milestones are scheduled from here, led by Nama PWP's ${qty(ev.OMN_RFP26.value!, ev.OMN_RFP26.unit!)} of solar RFPs and a ${qty(ev.OMN_RTC.value!, ev.OMN_RTC.unit!)} round-the-clock project`}
              sub={`Events by stream, ${month(shown[0].date)} to ${month(shown[shown.length - 1].date)}. Filled dots have happened; hollow dots are planned. Outside this window: ${outside.map((e) => `${month(e.date)}, ${e.event}${label(e) ? ` (${label(e)})` : ""}`).join("; ")}.`}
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

            <div className="split">
              <div>
                <h3 className="block">Grid, storage and curtailment</h3>
                <div className="kpis duo">
                  <div className="kpi">
                    <Flag iso="om" />
                    <p className="kpi-v">{pct(g.cagr, 1)}<small>a year</small></p>
                    <p>growth in peak demand on Oman&apos;s main grid</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">{pct(g.solarShare2031, 0)}</p>
                    <p>of main-grid demand met by solar in {planYear}</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">{pct(g.solarPeakShare, 0)}</p>
                    <p>of that year&apos;s peak: the solar the plan needs</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">{pct(g.linkPeakShare, 0)}</p>
                    <p>of peak: the {num(g.linkMw)} MW direct link to the GCC grid</p>
                  </div>
                </div>
                <Working>
                  <p>
                    The timeline above puts these events in one view, by stream. Peak demand on Oman&apos;s main grid reaches {num(g.peak2031)} MW
                    by {planYear}. Solar meets {g.solarTwh2031} of {g.demandTwh2031} TWh of demand that year, and all renewables
                    reach {pct(g.reShare2031, 0)} of generation. The plan needs {g.solarGw2031.toFixed(1)} GW of solar.
                  </p>
                  <p>
                    Nama PWP runs a spot market alongside its PPAs, open since {month(ev.OMN_SPOT.date)}. With solar capacity at {pct(g.solarPeakShare, 0)} of
                    peak demand, midday prices in that market will fall toward the cost of the cheapest plant still running, and on mild days solar output
                    will exceed what the grid can use.
                    {curtailment?.buyer === "Carries" && " Under the PPAs the buyer pays for output it cannot take, so that surplus becomes Nama PWP's cost."}
                  </p>
                  <p>
                    Saudi Arabia is already pairing solar with batteries: its two SPPC battery groups store {g.bessHours} hours per MW, {g.bessGwhPerSolarGw.toFixed(2)} GWh
                    for each GW of solar running. Oman&apos;s first solar plant with batteries, Ibri III, reached financial close in {month(ev.IBRI3_FC.date)}. How
                    much storage, export capacity and daytime demand Oman adds will decide how much of a {pct(g.solarShare2031, 0)} solar share it can use.
                  </p>
                </Working>
              </div>
              <div className="fig">
                <Photo file="cm-desert-power-lines.jpg"
                  caption={`A transmission line in the desert near Riyadh. Oman's ${num(g.linkMw)} MW link to the GCC grid is due in ${month(ev.GCCIA_SVC.date)}.`} />
              </div>
            </div>
          </div>
        </section>

        <section className="chapter" id="frees" aria-labelledby="frees-h">
          <div className="wrap">
            <Head id="frees" />
            <div className="split">
              <div>
                <p className="finding">
                  Saudi solar frees {op.kbd.toFixed(0)} kb/d of crude for export, worth USD {fleets[0].base.toFixed(1)}bn a year at Brent USD {brent.base} and
                  USD {fleets[0].peak.toFixed(1)}bn at the {peakMonth} peak.
                </p>
                <Takeaways items={[
                  ["oil", <>{ct.kbd.toFixed(0)}<small>kb/d</small></>, `freed once all ${ct.gw.toFixed(1)} GW under contract is running`],
                  ["money", `${op.ratio.toFixed(1)}×`, "oil value freed for each dollar of tariff, at the base Brent price"],
                  ["gas", <>USD {(gas.base / 1000).toFixed(2)}<small>bn</small></>, `a year for the gas Oman's ${planYear} solar saves, at the base netback`],
                ]} />
                <p className="lead prose">
                  Saudi power plants still burn crude, so every kWh of solar leaves oil that can be sold abroad. Once all {ct.gw.toFixed(1)} GW
                  under contract is running, the {op.kbd.toFixed(0)} kb/d freed today rises to about {ct.kbd.toFixed(0)} kb/d, {pct(ct.share, 0)} of the
                  crude burned for power.
                </p>
                {(yanbu || rasTanura) && (
                  <div className="photo-pair">
                    {rasTanura && (
                      <Photo file={rasTanura.file}
                        caption={`Ras Tanura, on Saudi Arabia's Gulf coast. Tankers loading there must pass Hormuz, where ${tr.oil.hormuzMbd} mb/d still moves.`} />
                    )}
                    {yanbu && (
                      <Photo file={yanbu.file}
                        caption={`Yanbu on the Red Sea, end of the East-West pipeline, which carries up to ${tr.oil.pipelineMbd} mb/d.`} />
                    )}
                  </div>
                )}
              </div>
              <div className="fig">
                <Exhibit id="oil-freed" file="oil-freed-by-solar.csv"
                  title={`The ${op.gw.toFixed(1)} GW of solar now running frees about ${op.kbd.toFixed(0)} kb/d of crude, worth USD ${fleets[0].base.toFixed(1)} to ${fleets[0].peak.toFixed(1)}bn a year across this year's Brent prices, against USD ${op.cost.toFixed(1)}bn of tariffs`}
                  sub={`USD bn a year. Every dollar of tariff frees about ${op.ratio.toFixed(1)} dollars of oil at the base price. Values are Brent less a USD ${tr.oil.discount}/bbl discount on a saved barrel, and assume each one can be exported.`}
                  note="model Impact and Trade tabs; crude burn from JODI via S&P Global; installed capacity from KAPSARC; heat rate from EIA; CO2 factor from EPA; Brent from the World Bank, EIA and Euronews"
                  sources={src("S44", "S45", "S56", "S49", "S32", "S73", "S74")}
                  table={{ columns: ["Fleet", "GW", "TWh a year", "kb/d of crude", "Share of crude burn", "Million bbl a year", "Tariffs USD bn", ...impactSeries.slice(1).map((s) => `${s}, USD bn`), "CO2 Mt"],
                    rows: fleets.map((r) => [r.name, fix(r.f.gw, 1), fix(r.f.twh, 1), fix(r.f.kbd, 0), pct(r.f.share, 0), fix(r.mbbl, 1), fix(r.f.cost, 2), fix(r.base, 2), fix(r.nov26, 2), fix(r.peak, 2), fix(r.f.co2, 1)]) }}>
                  <ArrowChart rows={fleets.map((r) => ({ name: r.name, iso: "sa", cost: r.f.cost, values: [
                    { label: `Brent USD ${brent.base}`, value: r.base }, { label: `USD ${brent.nov26}`, value: r.nov26 }, { label: `USD ${brent.peak}`, value: r.peak }] }))} />
                </Exhibit>
              </div>
            </div>

            <div className="pair">
              <Exhibit id="hormuz-flows" file="hormuz-flows.csv"
                title={`The crude Saudi solar frees equals ${pct(tr.oil.bypassShare, 0)} of the Hormuz losses that bypass routes have made up since ${month(ev.HORMUZ.date)}`}
                sub="Each square is 1% of the oil that bypass routes carry in place of Hormuz flows. The bypass figure is the average since the war began; the pipeline figure is its capacity."
                note="IEA via Hellenic Shipping News; Al Jazeera; model Trade tab"
                sources={src("S77", "S78", "S105")}
                table={{ columns: ["Flow", "mb/d"], rows: [
                  ["Still moving through Hormuz", tr.oil.hormuzMbd], ["East-West pipeline capacity", tr.oil.pipelineMbd],
                  ["Hormuz losses made up by bypass routes", tr.oil.bypassMbd], ["Crude freed by Saudi solar", fix(op.kbd / 1000, 3)]] }}>
                <Waffle unit={tr.oil.bypassMbd / 100}
                  caption={`Bypass routes carry ${tr.oil.bypassMbd} mb/d; ${tr.oil.hormuzMbd} mb/d still moves through the strait, and the East-West pipeline can carry ${tr.oil.pipelineMbd}.`}
                  parts={[{ label: "Crude freed by Saudi solar", value: op.kbd / 1000, kind: "accent" }, { label: "Rest of the bypass flows", value: tr.oil.bypassMbd - op.kbd / 1000, kind: "muted" }]} />
              </Exhibit>
              <Exhibit id="nama-cost" file="nama-cost.csv"
                title={`In its latest annual report Nama PWP paid an average ${cents(nama.avgC)} a kWh for power, ${nama.xNajran.toFixed(1)} times Najran's tariff and ${nama.xOman3.toFixed(1)} times what Oman's solar could cost with Saudi-style design`}
                sub={`US cents per kWh. Nama's figure is its main-grid purchase cost over the energy it bought: OMR ${nama.costOmrM}m for ${num(nama.gwh)} GWh.`}
                note="Nama PWP Annual Report; model Trade and Oman tabs"
                sources={src("S84", "S55")}
                table={{ columns: ["Measure", "US¢/kWh"], rows: [
                  ["Nama PWP average purchase cost", fix(nama.avgC, 3)], ["Gas fuel cost, regulated price", fix(h.gas, 3)], ["Oman solar as today", fix(h.omanCommercial, 3)],
                  ["Oman solar, Saudi-style design", fix(h.omanMoves, 3)], ["Najran tariff", fix(h.tariff, 5)]] }}>
                <PriceLadder marks={[
                  { label: "Nama PWP average purchase cost", value: nama.avgC, iso: "om", kind: "focus" },
                  { label: "Gas fuel cost, regulated price", value: h.gas, kind: "ref" },
                  { label: "Oman solar as today", value: h.omanCommercial, iso: "om", kind: "oman" },
                  { label: "Oman solar, Saudi-style design", value: h.omanMoves, iso: "om", kind: "oman" },
                  { label: "Najran tariff", value: h.tariff, iso: "sa", kind: "ksa" },
                ]} />
              </Exhibit>
            </div>

            <div className="split">
              <div>
                <h3 className="block">Oman&apos;s gas, its LNG and the GCC link</h3>
                <p className="prose">Oman burns gas for power, so its solar saves gas that could be sold as LNG instead.</p>
                <div className="kpis duo">
                  <div className="kpi">
                    <Flag iso="om" />
                    <p className="kpi-v">{pct(gas.share, 0)}</p>
                    <p>of Oman&apos;s LNG exports, matched by the gas its {planYear} solar saves</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">USD {(gas.jkm / 1000).toFixed(1)}<small>bn</small></p>
                    <p>a year for that gas at JKM&apos;s {month(ev.JKM_HIGH.date)} high</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">USD {Math.round(link.valueUsdm)}<small>m at most</small></p>
                    <p>a year from the {num(link.mw)} MW GCC link</p>
                  </div>
                  <div className="kpi">
                    <p className="kpi-v">{hydrom.x.toFixed(1)}×</p>
                    <p>Oman&apos;s {planYear} peak demand, in renewables for Hydrom&apos;s hydrogen awards</p>
                  </div>
                </div>
                <Working>
                  <p>
                    Saudi solar now running is {op.gw.toFixed(1)} GW; the crude it frees is {pct(op.share, 0)} of the crude burned for power.
                    With tanker traffic through Hormuz largely stopped since {month(ev.HORMUZ.date)}, a freed barrel earns its price only if it can leave by the
                    Red Sea. The East-West pipeline to Yanbu carries up to {tr.oil.pipelineMbd} mb/d, and bypass routes have made up {tr.oil.bypassMbd} mb/d of
                    lost Hormuz flows on average. The crude solar frees is {pct(tr.oil.bypassShare, 0)} of that.
                  </p>
                  <p>
                    Nama PWP&apos;s average purchase cost is set against Najran&apos;s tariff and against what Oman&apos;s solar could cost with
                    Saudi-style design.
                  </p>
                  <p>
                    The gas its {planYear} solar plan saves equals {pct(gas.share, 0)} of a year&apos;s LNG exports of {gas.lngMt2025} Mt. That gas is worth
                    USD {(gas.base / 1000).toFixed(2)}bn a year at the base netback and USD {(gas.nov26 / 1000).toFixed(2)}bn at {month(brent.nov26Date)} prices.
                    JKM&apos;s {month(ev.JKM_HIGH.date)} high was USD {gas.jkmPrice}/MMBtu.
                  </p>
                  <p>
                    The link figure assumes exports at full capacity {pct(link.loadFactor, 0)} of hours at {cents(linkCents)}, the LNG value
                    of gas power.{link.ceiling && " This is a ceiling: the export market does not exist yet."} Hydrom&apos;s hydrogen awards rest
                    on {hydrom.gw} GW of renewables, for {hydrom.mtpa} Mt a year.
                  </p>
                </Working>
              </div>
              <div className="fig">
                <Photo file="cm-lng-carrier.jpg"
                  caption="The Qatari LNG carrier Lijmiliya at sea. Oman's own LNG ships from Qalhat on the Arabian Sea, outside the Strait of Hormuz." />
                {qalhat && (
                  <Photo file={qalhat.file}
                    caption={`Qalhat from space: Oman's LNG terminal on the Arabian Sea. It shipped ${gas.lngMt2025} Mt in a year without passing Hormuz.`} />
                )}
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
                  Tariffs come from buyer announcements as reported by the trade press or the winning developer. Yields come from PVGIS for a
                  single-axis tracker, calibrated to Sakaka&apos;s measured output in {cite("S41")}. Capex is triangulated from ACWA Power and Masdar
                  disclosures, a bottom-up build and IRENA. The engine is a closed-form after-tax levelised cost; attribution uses Shapley values;
                  Oman&apos;s financing adds Damodaran&apos;s sovereign spreads. The workbook has {meta.tabs} tabs and {meta.checks} integrity checks, and
                  the repository tests every output against an independent Python calculation.
                </p>
                <ul>
                  <li>Yield rests on one calibration plant, Sakaka, the first Saudi award; newer bifacial plants probably produce more.</li>
                  <li>Disclosed &ldquo;total investment&rdquo; may include fees paid to sponsor affiliates, so the true build cost may be lower.</li>
                  <li>No value is given to output after the PPA, except in the plant-life test in chapter {CH.findIndex((c) => c.id === "why") + 1}.</li>
                  <li>Debt margin, O&amp;M and the equity hurdle are assumptions with ranges; no public source gives them for Saudi solar.</li>
                  <li>Oil displacement rests on one heat rate and an assumed {pct(data.impact.liquidsShare, 0)} share of solar output displacing liquids.</li>
                  <li>Nama PWP does not publish tariffs, so the Oman figures are estimates, not a back-test.</li>
                  <li>The war-risk premium, the link&apos;s load factor and the LNG netback are assumptions; the exhibits that use them say so.</li>
                </ul>
                <h3 className="block">Image credits</h3>
                <ul className="credits">
                  {credits.map(([k, list]) => (
                    <li key={k}>
                      {list.length > 1 && "Satellite views of "}
                      {list.map((i, n) => (
                        <span key={i.file}>{n > 0 && ", "}<a href={i.source_url}>{map.projects.find((p) => p.id === i.subject)?.project ?? i.alt.split(":")[0]}</a></span>
                      ))}
                      : {list[0].credit}. <a href={list[0].license_url}>{list[0].credit.includes(list[0].license) ? "Licence terms" : list[0].license}</a>
                    </li>
                  ))}
                </ul>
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
          sponsor or firm named. Code MIT licensed; figures belong to the sources cited. Live at <a href={SITE}>gulf-solar-web.vercel.app</a>. Built by Shreshtha.
        </div>
      </footer>
    </>
  );
}
