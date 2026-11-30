import Calculator, { type Preset } from "@/components/Calculator";
import ChapterNav from "@/components/ChapterNav";
import { BridgeChart, GulfMap, HistoryChart, ImpactChart, OmanChart, RangeChart, ValueChainChart, WhtbtChart } from "@/components/charts";
import Exhibit, { type Source } from "@/components/Exhibit";
import { cents, fix, pct } from "@/lib/format";
import data from "@/public/data/case.json";
import map from "@/public/data/map.json";

const REPO = "https://github.com/nightraven4545/Gulf-Solar";
const SITE = "https://gulf-solar-web.vercel.app";
const SOURCES = data.sources as Record<string, { publisher: string; title: string; date: string; url: string }>;
const src = (...ids: string[]): Source[] => ids.map((id) => ({ id, url: SOURCES[id].url, title: `${SOURCES[id].publisher}: ${SOURCES[id].title}` }));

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
const month = (ym: string) => new Date(`${ym}-01T00:00:00Z`).toLocaleDateString("en-GB", { month: "long", year: "numeric", timeZone: "UTC" });

export default function Page() {
  const h = data.headline;
  const ms = data.mapStats;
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
  const ppaYears = data.presets[1].years;

  // Facts read off the award list and the project map
  const najran = data.history.find((p) => p.id === "NAJRAN")!;
  const awardRound = String(najran.round).slice(1);
  const ksa = data.history.filter((p) => p.country === "KSA").sort((a, b) => a.t - b.t);
  const later = ksa.slice(1); // every Saudi award after the first round
  const [lowT, highT] = [Math.min(...later.map((p) => p.tariff)), Math.max(...later.map((p) => p.tariff))];
  const omanPlants = map.projects.filter((p) => p.country === "Oman");
  const omanGw = omanPlants.reduce((s, p) => s + p.mw, 0) / 1000;
  const omanLot = Math.max(...omanPlants.map((p) => p.mw));
  const bidRound = map.projects.find((p) => p.status === "bidding")?.round.slice(1);
  const [omanToday, omanMoves] = [data.presets[2], data.presets[3]];

  // Exhibit 3: Najran's required tariff, built up from what it costs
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

  // Exhibit 4: what has to be true
  const lives = data.whtbt.lives;
  const wt = lives.flatMap(([life, ...v]) => data.whtbt.waccs.map((w, j) => ({ life: `${life} years`, wacc: w, capex: v[j] })));
  const best = lives[lives.length - 1][1];
  const hIdx = data.whtbt.waccs.findIndex((w) => Math.abs(w - h.wacc) < 1e-9);
  const hole = h.capexDisclosed - lives[0][hIdx + 1];

  // Exhibit 5: Shapley bridge
  const steps = ["Energy yield", "Return accepted (and life)", "Capex", "O&M"].map((k) => ({ k, v: wf[k] })).sort((a, b) => a.v - b.v);
  const orders = steps.reduce((n, _, i) => n * (i + 1), 1);
  let lvl = start;
  const bridge = [
    { name: "IRENA global 2025", y1: 0, y2: start, kind: "end" as const, label: start.toFixed(1) },
    ...steps.map(({ k, v }) => ({ name: k.replace(" (and life)", ""), y1: lvl + v, y2: (lvl += v) - v, kind: "step" as const, label: v.toFixed(1) })),
    { name: "Najran, real", y1: 0, y2: real, kind: "end" as const, label: real.toFixed(1) },
    { name: "Flat nominal basis", y1: real, y2: end, kind: "basis" as const, label: `+${(end - real).toFixed(1)}` },
    { name: "Najran tariff", y1: 0, y2: end, kind: "end" as const, label: end.toFixed(1) },
  ];

  const omanRows = [
    ...o.cases.map((c) => ({ name: c.label, value: c.value, kind: "case" as const })),
    { name: "Gas fuel cost, regulated price", value: h.gas, kind: "gas" as const },
    { name: "Gas fuel cost, LNG export value", value: h.lng, kind: "gas" as const },
  ];

  const impactSeries = ["Tariffs paid", `Oil freed at Brent USD ${data.impact.brent}`, `Oil freed at Brent USD ${data.impact.brentHi} (severe Hormuz case)`];
  const fleets: [string, typeof op][] = [[`Solar running now (${op.gw.toFixed(1)} GW)`, op], [`All contracted utility PV (${ct.gw.toFixed(1)} GW)`, ct]];
  const impactBars = fleets.flatMap(([fleet, f]) => [f.cost, f.value, f.value_hi].map((value, i) => ({ fleet, series: impactSeries[i], value })));

  const miniMax = Math.max(h.gas, h.omanCommercial, h.omanMoves);
  const mini: [string, number, boolean][] = [["As today", h.omanCommercial, false], ["Saudi-style design", h.omanMoves, false], ["Gas fuel cost", h.gas, true]];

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
          {/* TODO(lead): add the hero image credit line once the imagery agent supplies it */}
          <img className="hero-img" src="/img/s2-hero-1920.jpg" srcSet="/img/s2-hero-1280.jpg 1280w, /img/s2-hero-1920.jpg 1920w" sizes="100vw" alt="" fetchPriority="high" decoding="async" />
          <div className="hero-body wrap">
            <div className="hero-lede">
              <p className="award-kicker">
                {najran.project} solar PV, {(najran.mw / 1000).toFixed(1)} GW, {najran.track} Round {awardRound}, awarded {month(najran.date)}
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
                  <b>The record is real, but it is not a cost.</b> At the 2025 disclosed cost of USD {h.capexDisclosed}/kWac, Najran&apos;s bid
                  returns {pct(h.irr)} a year before leverage, below the {pct(h.kd, 2)} its lenders charge. In real terms it is {cents(h.real)}.
                </span>
              </li>
              <li>
                <span>
                  <b>About {pct(shareSun, 0)} of the gap to the global average is sunshine and cost; {pct(shareRet, 0)} is the return sponsors accept.</b>
                  Building and running Najran costs {cents(h.preFin)} before any return, so the bid leaves {cents(h.left)} for capital.
                </span>
              </li>
              <li>
                <span>
                  <b>Oman can copy the design, not the returns, and still beat gas.</b> Credit support, GW-scale sites and {ppaYears}-year PPAs take it
                  from {cents(h.omanCommercial)} to {cents(h.omanMoves)}, below the {cents(h.gas)} fuel cost of its gas power and worth about
                  USD {Math.round(o.movesValue)}m a year by 2031.
                </span>
              </li>
            </ol>
          </div>
        </section>

        <section className="wrap kpis" aria-label="Headline figures">
          <div className="kpi">
            <p className="kpi-v">{h.contractedGw.toFixed(0)}<small>GW</small></p>
            <p>of utility solar contracted in Saudi Arabia since {Math.floor(ksa[0].t)}</p>
          </div>
          <div className="kpi">
            <p className="kpi-v">{op.kbd.toFixed(0)}<small>kb/d</small></p>
            <p>of crude freed for export by the {op.gw.toFixed(1)} GW of solar running now, {pct(op.share, 0)} of the crude burned for power</p>
          </div>
          <div className="kpi">
            <p className="kpi-v">{op.ratio.toFixed(1)}<small>USD</small></p>
            <p>of oil freed for export for every dollar of solar tariff paid, at Brent USD {data.impact.brent}</p>
          </div>
          <div className="kpi dark wide">
            <p className="kpi-v">{cents(h.omanMoves)}<small>a kWh</small></p>
            <ul className="mini" aria-label="Oman solar tariff against gas, US cents per kWh">
              {mini.map(([label, v, ref]) => (
                <li key={label} className={ref ? "ref" : undefined}>
                  {label}
                  <span><i style={{ width: `${(v / miniMax) * 100}%` }} /><b>{v.toFixed(2)}</b></span>
                </li>
              ))}
            </ul>
            <p>What Oman could pay for solar with Saudi-style tender design, against today&apos;s terms and the fuel cost of its gas power</p>
          </div>
          {/* TODO(lead): KPI tiles for chapters 4, 5 and 7 need new headline keys in case.json */}
        </section>

        <section className="chapter" id="record" aria-labelledby="record-h">
          <div className="wrap">
            <Head id="record" />
            <div className="split">
              <div>
                <p className="lead prose">
                  Saudi Arabia has contracted {h.contractedGw.toFixed(0)} GW of utility solar since {Math.floor(ksa[0].t)}, through open SPPC rounds and
                  deals negotiated with PIF-backed sponsors. Every plant sells to one buyer under a flat {ppaYears}-year price. The sun is strong almost
                  everywhere, and the cheapest bids come from the sunniest and largest sites.
                </p>
                <div className="compare">
                  <h3 className="block">Oman&apos;s sun is nearly as strong as Saudi Arabia&apos;s; its contracts, credit and plant sizes are not</h3>
                  <div className="table-wrap">
                    <table>
                      <thead><tr><th scope="col"><span className="sr">Measure</span></th><th scope="col">Saudi Arabia</th><th scope="col">Oman</th></tr></thead>
                      <tbody>
                        <tr><th scope="row">Utility solar contracted</th><td><b>{h.contractedGw.toFixed(0)} GW</b></td><td><b>{omanGw.toFixed(1)} GW</b>in {omanLot} MW lots</td></tr>
                        <tr><th scope="row">Tariff, US¢/kWh</th><td><b>{h.tariff.toFixed(3)}</b>Najran, lowest award</td><td><b>{h.omanCommercial.toFixed(3)}</b>model estimate; tariffs are not published</td></tr>
                        <tr><th scope="row">Flagship site yield, kWh/kWp</th><td><b>{fix(ms.najran, 0).toLocaleString("en-US")}</b>Najran</td><td><b>{fix(ms.ibri, 0).toLocaleString("en-US")}</b>Ibri</td></tr>
                        <tr><th scope="row">After-tax cost of capital in the model</th><td><b>{pct(data.presets[0].wacc, 2)}</b>commercial hurdle</td><td><b>{pct(omanToday.wacc, 2)}</b>today; {pct(omanMoves.wacc, 2)} with credit support</td></tr>
                        <tr><th scope="row">Buyer credit</th><td>{o.moves[0].saudi}</td><td>{o.moves[0].oman}</td></tr>
                        <tr><th scope="row">Plant size</th><td>{o.moves[1].saudi}</td><td>{o.moves[1].oman}</td></tr>
                        <tr><th scope="row">PPA length</th><td>{o.moves[2].saudi}</td><td>{o.moves[2].oman}</td></tr>
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
              <div className="fig">
                <Exhibit n={1} file="saudi-solar-tariffs.csv"
                  title={`Saudi awards have held between ${lowT.toFixed(1)} and ${highT.toFixed(1)}¢ since ${Math.floor(later[0].t)}, ${pct(lowT / h.irena, 0)} to ${pct(highT / h.irena, 0)} of IRENA's ${h.irena.toFixed(1)}¢ global average`}
                  sub="Each dot is an award, in US cents per kWh, flat for the PPA term"
                  note="model Tracker and Engine tabs; IRENA Renewable Power Generation Costs in 2025 (real LCOE for plants commissioned in 2025)"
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
            <Exhibit n={2} file="yield-and-projects.csv"
              title={`Sunshine is strongest inland and in the north-west; Najran's site beats ${pct(ms.najranBeats, 0)} of Saudi Arabia, while Oman's Ibri would beat only ${pct(ms.ibriBeatsSau, 0)}`}
              sub="Tracked PV yield on a 1° grid, shown as half-degree cells, with every utility solar project in both countries. Select a circle, or pick a plant from the list, for its tariff, sponsor and site yield."
              note={`PVGIS 5.3 (SARAH3) at ${ms.cells} grid points; projects and tariffs from the model's Tracker and Engine tabs; borders from Natural Earth; base map from OpenFreeMap`}
              sources={src("S35", "S14", "S66")}
              table={{ columns: ["Measure", "kWh/kWp a year"], rows: [
                ["Saudi grid, lowest cell", fix(ms.sauMin, 0)], ["Saudi grid, highest cell", fix(ms.sauMax, 0)], ["Najran site", fix(ms.najran, 0)],
                ["Samtah site", fix(ms.samtah, 0)], ["Ibri site (Oman)", fix(ms.ibri, 0)], ["Oman grid, highest cell (Dhofar)", fix(ms.omnMax, 0)]] }}>
              <GulfMap />
            </Exhibit>
            <section className="shell" id="deals" aria-labelledby="deals-h">
              <h3 className="block" id="deals-h">Deals</h3>
              {/* TODO(lead): deals content for chapter 2 goes here (full width) */}
            </section>
          </div>
        </section>

        <section className="chapter" id="why" aria-labelledby="why-h">
          <div className="wrap">
            <Head id="why" />
            <div className="split">
              <div>
                <p className="lead prose">
                  At disclosed costs the bids barely pay back. The exhibits in this chapter split the tariff by who earns it, test what would have to be
                  true for it to work, and attribute the gap to the global average.
                </p>
                <h3 className="block">Who captures each slice</h3>
                <div className="table-wrap">
                  <table>
                    <thead><tr><th scope="col">Slice</th><th scope="col">Who captures it</th></tr></thead>
                    <tbody>{vc.who.map(([k, v]) => <tr key={k}><th scope="row">{k}</th><td>{v}</td></tr>)}</tbody>
                  </table>
                </div>
              </div>
              <div className="fig">
                <Exhibit n={3} file="najran-cost-stack.csv"
                  title={`Najran costs about ${cents(h.preFin)} to build and run before any return; its ${cents(h.tariff)} bid leaves ${cents(h.left)} for lenders, equity and tax, against ${cents(vc.ret + vc.tax)} at a commercial hurdle`}
                  sub="US cents per kWh. Cost before return is lifetime capex and O&M over lifetime energy, undiscounted"
                  note="model Value_chain tab; Najran at base capex, split by the bottom-up shares on the Capex tab"
                  sources={src("S43", "S18", "S20", "S51", "S52", "S53", "S54")}
                  table={{ columns: ["Slice", "US¢/kWh", "Who captures it"], rows: [
                    ...vc.parts.map((p) => [p.name, fix(p.value, 3), ""]),
                    ["Return on capital at the hurdle", fix(vc.ret, 3), vc.who[3][1]], ["Tax and Zakat", fix(vc.tax, 3), vc.who[4][1]],
                    ["Required at the hurdle", fix(h.required, 3), ""], ["Najran awarded tariff", fix(h.tariff, 5), ""]] }}>
                  <ValueChainChart steps={vcSteps} />
                </Exhibit>
              </div>
            </div>

            <div className="pair">
              <Exhibit n={4} file="what-has-to-be-true.csv"
                title={`No mix of plant life and return in reach gets Najran to its disclosed cost: even ${lives[lives.length - 1][0]} years at a ${pct(data.whtbt.waccs[0], 0)} WACC supports only USD ${best.toFixed(0)}/kWac, against USD ${h.capexDisclosed}`}
                sub={`Capex at which Najran's tariff earns each WACC, after tax. At the ${pct(h.wacc)} hurdle over ${lives[0][0]} years the hole is USD ${hole.toFixed(0)}/kWac, about USD ${((hole * data.whtbt.mw) / 1000).toFixed(0)}m on Najran's ${(data.whtbt.mw / 1000).toFixed(1)} GW`}
                note={`model Value_chain tab; lives beyond ${ppaYears} years assume the PPA is extended at the same tariff`}
                sources={src("S43")}
                table={{ columns: ["Life (years)", ...data.whtbt.waccs.map((w) => `WACC ${pct(w)}`)], rows: lives.map(([l, ...v]) => [l, ...v.map((x) => fix(x, 0))]) }}>
                <p className="legend">
                  {lives.map(([l], i) => <span key={l}><i style={{ background: ["var(--grey)", "var(--blue)", "var(--amber)"][i] }} />{l}-year life</span>)}
                  <span>Dashed line: disclosed 2025 cost</span>
                </p>
                <WhtbtChart points={wt} disclosed={h.capexDisclosed} hurdle={h.wacc} />
              </Exhibit>

              <Exhibit n={5} file="irena-to-najran-bridge.csv"
                title={`Of the USD ${gap.toFixed(0)}/MWh gap from IRENA's global average to Najran, energy yield explains ${(-wf["Energy yield"]).toFixed(0)}, accepted return ${(-wf["Return accepted (and life)"]).toFixed(0)}, capex ${(-wf["Capex"]).toFixed(0)} and O&M ${(-wf["O&M"]).toFixed(0)}`}
                sub={`USD/MWh on IRENA's basis (real, per kWdc, before tax). Each bar is the driver's average effect over all ${orders} orders of change (Shapley)`}
                note="model Bridge tab; IRENA Renewable Power Generation Costs in 2025"
                sources={src("S21", "S14")}
                table={{ columns: ["Step", "USD/MWh"], rows: data.bridge.map((b) => [b.name, fix(b.value, 2)]) }}>
                <BridgeChart steps={bridge} />
              </Exhibit>
            </div>
          </div>
        </section>

        <section className="chapter" id="cost" aria-labelledby="cost-h">
          <div className="wrap">
            <Head id="cost" />
            <div className="split">
              <div>
                <p className="lead prose">
                  The engine that rebuilds past awards also prices bids still under evaluation. The forecast covers all {r7.sites.length} sites in Round {bidRound};
                  the calculator below runs the same formula on any inputs you choose.
                </p>
                {/* TODO(lead): chapter 4 content beyond the Round 7 forecast goes here */}
              </div>
              <div className="fig">
                <Exhibit n={6} file="round-7-forecast.csv" badge={`Forecast made ${new Date(data.asOf).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })}, before any Round ${bidRound} award`}
                  title={`If Round ${bidRound} bidders accept Round ${awardRound} returns, the ${r7.sites.length} sites should clear at ${cents(Math.min(...r7.sites.map((s) => s.low)))} to ${cents(Math.max(...r7.sites.map((s) => s.high)))}, most likely near ${cents(r7.midAvg)}`}
                  sub={`Bars run from Najran's return (${pct(r7.rates.low)}) to the highest Round ${awardRound} return (${pct(r7.rates.high)}); the tick is the MW-weighted Round ${awardRound} return (${pct(r7.rates.mid)}). Same engine, 2025 disclosed cost, each site's PVGIS yield`}
                  note="model Forecast tab; bids closed on 13 September 2026" /* TODO(lead): needs case.json key round7.bidsClosed for this date */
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
            {/* TODO(lead): chapter 5 content (credit and risk) goes here */}
          </div>
        </section>

        <section className="chapter" id="oman" aria-labelledby="oman-h">
          <div className="wrap">
            <Head id="oman" />
            <div className="split">
              <div>
                <p className="lead prose">
                  Oman has bought {omanGw.toFixed(1)} GW of solar so far, in {omanLot} MW lots. Three tender choices close most of the gap to a
                  Saudi-quality site. The fourth lever, bidder appetite, is the part Nama PWP cannot design.
                </p>
                <p className="prose">
                  Its gas price is not published, but solar wins as long as gas costs more than USD {o.breakeven[0].toFixed(1)}/MMBtu today,
                  or {o.breakeven[1].toFixed(1)} with the moves, against an assumed {o.gasPrice.toFixed(2)}.
                </p>
              </div>
              <div className="fig">
                <Exhibit n={7} file="oman-cases.csv"
                  title={`With Saudi-style tender design Oman could reach about ${cents(o.cases[2].value, 1)}, below the ${cents(h.gas, 1)} fuel cost of gas power at regulated prices and ${cents(h.lng, 1)} at LNG export value`}
                  sub="US cents per kWh. Cases add one change at a time; gas bars are fuel cost only, before any capacity value"
                  note="model Oman tab; gas price escalated from the 2015 regulated price; LNG at a Brent-linked netback; Oman risk from Damodaran"
                  sources={src("S22", "S25", "S31", "S32")}
                  table={{ columns: ["Case", "US¢/kWh"], rows: omanRows.map((r) => [r.name, fix(r.value, 3)]) }}>
                  <OmanChart rows={omanRows} />
                </Exhibit>
              </div>
            </div>

            <Exhibit n={8} file="four-moves.csv" toggle={false}
              title={`Four moves for Nama PWP, in order of what it controls; the first three are worth about USD ${Math.round(o.movesValue)}m a year on the solar in its 2031 plan`}
              sub={`On ${o.twh2031.toFixed(0)} TWh of solar in 2031, every 0.1¢ off the tariff is worth USD ${o.per01.toFixed(0)}m a year. The gas that solar saves is worth USD ${Math.round(o.gasValue)}m at the regulated price and USD ${(o.lngValue / 1000).toFixed(2)}bn as LNG`}
              note="model Oman and Impact tabs; Nama PWP 7-Year Statement 2025-2031; Oman's record from the Tracker tab"
              sources={src("S55", "S60", "S62", "S64", "S25", "S22")}
              table={{ columns: ["Move", "What it changes", "Effect on tariff (¢)", "USD m a year, 2031", "Saudi precedent", "Oman so far"],
                rows: o.moves.map((m, i) => [`${i + 1}. ${m.move}`, m.what, fix(-m.cents, 2), fix(m.usdm, 0), m.saudi, m.oman]) }}>
              <div className="table-wrap">
                <table className="wide">
                  <thead>
                    <tr><th>Move</th><th>What it changes</th><th className="n">Effect on tariff</th><th className="n">USD m a year, 2031</th><th>Saudi precedent</th><th>Oman so far</th></tr>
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
            {/* TODO(lead): chapter 7 roadmap content goes here (full width) */}
          </div>
        </section>

        <section className="chapter" id="frees" aria-labelledby="frees-h">
          <div className="wrap">
            <Head id="frees" />
            <div className="split">
              <div>
                <p className="lead prose">
                  Saudi power plants still burn crude, so every kWh of solar leaves oil that can be sold abroad. Once all {ct.gw.toFixed(1)} GW
                  under contract is running, the {op.kbd.toFixed(0)} kb/d freed today rises to about {ct.kbd.toFixed(0)} kb/d, {pct(ct.share, 0)} of the
                  crude burned for power, worth USD {ct.value.toFixed(1)}bn a year at Brent USD {data.impact.brent}.
                </p>
              </div>
              <div className="fig">
                <Exhibit n={9} file="oil-freed-by-solar.csv"
                  title={`The ${op.gw.toFixed(1)} GW of solar now running frees about ${op.kbd.toFixed(0)} kb/d of crude, ${pct(op.share, 0)} of 2025 burn, worth USD ${op.value.toFixed(1)}bn a year against USD ${op.cost.toFixed(1)}bn of tariffs`}
                  sub={`Every dollar of tariff frees about ${op.ratio.toFixed(1)} dollars of oil for export. Values assume each saved barrel can be exported; with Hormuz shut in 2026, that depends on room on the Red Sea route.`}
                  note="model Impact tab; crude burn from JODI via S&P Global; installed capacity from KAPSARC; heat rate from EIA; CO2 factor from EPA; Brent from the World Bank"
                  sources={src("S44", "S45", "S56", "S49", "S32")}
                  table={{ columns: ["Fleet", "GW", "TWh a year", "kb/d of crude", "Share of 2025 burn", "Oil value USD bn", "Tariffs USD bn", "CO2 Mt"],
                    rows: fleets.map(([name, f]) => [name, fix(f.gw, 1), fix(f.twh, 1), fix(f.kbd, 0), pct(f.share, 0), fix(f.value, 2), fix(f.cost, 2), fix(f.co2, 1)]) }}>
                  <p className="legend">
                    {impactSeries.map((s, i) => <span key={s}><i style={{ background: ["var(--grey)", "var(--amber)", "var(--sun-1)"][i] }} />{s}</span>)}
                  </p>
                  <ImpactChart bars={impactBars} series={impactSeries} />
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
                  Tariffs come from buyer announcements as reported by the trade press or the winning developer. Yields come from PVGIS 5.3 for a
                  single-axis tracker, calibrated to Sakaka&apos;s measured 2022 output. Capex is triangulated from ACWA Power and Masdar disclosures,
                  a bottom-up build and IRENA. The engine is a closed-form after-tax levelised cost; attribution uses Shapley values; Oman&apos;s
                  financing adds Damodaran&apos;s sovereign spreads. The workbook carries its own integrity checks and the repository tests every output
                  against an independent Python calculation.
                  {/* TODO(lead): needs case.json key for the count of workbook integrity checks, if it should be shown */}
                </p>
                <ul>
                  <li>Yield rests on one calibration plant from 2020; newer bifacial plants probably produce more.</li>
                  <li>Disclosed &ldquo;total investment&rdquo; may include fees paid to sponsor affiliates, so the true build cost may be lower.</li>
                  <li>No value is given to output after the PPA, except in Exhibit 4.</li>
                  <li>Debt margin, O&amp;M and the equity hurdle are assumptions with ranges; no public source gives them for Saudi solar.</li>
                  {/* TODO(lead): needs case.json key impact.liquidsShare; the 80% below is typed */}
                  <li>Oil displacement rests on one heat rate and an assumed 80% share of solar output displacing liquids.</li>
                  <li>Nama PWP does not publish tariffs, so the Oman figures are estimates, not a back-test.</li>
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
          Outside-in analysis on public data, as of {new Date(data.asOf).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })}. Not affiliated with or endorsed by any buyer,
          sponsor or firm named. Code MIT licensed; figures belong to the sources cited. Live at <a href={SITE}>gulf-solar-web.vercel.app</a>. Built by Shreshtha.
        </div>
      </footer>
    </>
  );
}
