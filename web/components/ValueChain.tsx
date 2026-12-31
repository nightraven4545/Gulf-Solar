import { Flag, Icon } from "./Icon";

type Step = {
  step: number; stage: string; plant: string; place: string | null; country: string; owner: string | null; gw: number | null;
  status: string; share: number | null; line: string | null; note: string | null;
};
const ISO: Record<string, [string, string]> = { KSA: ["sa", "Saudi Arabia"], Oman: ["om", "Oman"], China: ["cn", "China"] };
const STATUS: Record<string, string> = { operating: "Running", construction: "Being built", announced: "Announced only", imported: "Shipped in" };
const LANES = [
  { id: "made", name: "Made in a factory", steps: [1, 2, 3, 5, 6] },
  { id: "built", name: "Shipped and built", steps: [4, 7, 8, 9] },
  { id: "run", name: "Run", steps: [10] },
  { id: "owned", name: "Owned, taxed and connected", steps: [11, 12] },
];
const pct = (v: number) => `${Math.round(v * 100)}%`;

function Place({ s, rich }: { s: Step; rich?: boolean }) {
  const [iso, name] = ISO[s.country];
  return (
    <li>
      <Flag iso={iso} label={name} size={16} />
      <span>
        <b>{s.plant}</b>
        {s.gw !== null && <span className="fl-gw">{s.gw} GW a year</span>}
        {rich && STATUS[s.status] && <span className={`fl-status ${s.status}`}>{STATUS[s.status]}{s.note?.includes("ramping up") && ", still ramping up"}</span>}
        {s.owner && s.owner !== s.plant && <small>{s.owner}</small>}
      </span>
    </li>
  );
}

/** From polysilicon to the grid: who makes, builds, runs and owns a Gulf solar plant, and what each part costs. */
export default function ValueChain({ rows }: { rows: Step[] }) {
  const of = (ids: number[]) => rows.filter((r) => ids.includes(r.step));
  const share = (ids: number[]) => of(ids).reduce((t, r) => t + (r.share ?? 0), 0);
  const stages = [...new Map(of(LANES[0].steps).map((r) => [r.stage, r])).keys()];
  return (
    <div className="flow">
      <div className="fl-bar" role="img" aria-label={`Share of the tariff Najran needs at commercial returns: ${LANES.map((l) => `${l.name.toLowerCase()} ${pct(share(l.steps))}`).join(", ")}`}>
        {LANES.map((l) => <span key={l.id} className={l.id} style={{ flexGrow: share(l.steps) }}>{pct(share(l.steps))}</span>)}
      </div>
      <section className="made" aria-label={LANES[0].name}>
        <h4><i />{LANES[0].name}</h4>
        <ol className="fl-steps">
          {stages.map((stage) => {
            const set = rows.filter((r) => r.stage === stage);
            const cost = set.find((r) => r.share !== null)?.share;
            const here = set.filter((r) => r.status === "operating").reduce((t, r) => t + (r.gw ?? 0), 0);
            return (
              <li key={stage} className={here ? "here" : undefined}>
                <Icon name="arrow" size={20} />
                <h5>{stage}</h5>
                <p className="fl-cost">{here ? `${here} GW a year at full output in the Gulf` : "None running in the Gulf"}{cost ? `; ${pct(cost)} of the tariff` : ""}</p>
                <ul>{set.map((s) => <Place key={s.plant} s={s} rich />)}</ul>
              </li>
            );
          })}
        </ol>
      </section>
      <div className="fl-lanes">
        {LANES.slice(1).map((l) => (
          <section key={l.id} className={l.id} aria-label={l.name}>
            <h4><i />{l.name}</h4>
            {of(l.steps).map((s) => (
              <div key={s.stage + s.plant} className="fl-row">
                <h5>{s.stage}{s.share !== null && <span>{pct(s.share)}</span>}</h5>
                <ul><Place s={s} /></ul>
              </div>
            ))}
          </section>
        ))}
      </div>
    </div>
  );
}
