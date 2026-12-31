"use client";

import { createContext, useState, type ReactNode } from "react";

export type Source = { id: string; url: string; title: string };
/** The name a chart inside an exhibit gives to screen readers. */
export const ChartLabel = createContext<string | undefined>(undefined);
export type TableData = { columns: string[]; rows: (string | number)[][] };

function TableView({ table }: { table: TableData }) {
  return (
    <div className="table-wrap" role="region" aria-label="Data table" tabIndex={0}>
      <table>
        <thead>
          <tr>
            {table.columns.map((c, j) => (
              <th key={c} scope="col" className={typeof table.rows[0]?.[j] === "number" ? "n" : undefined}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (j === 0 ? <th key={j} scope="row">{v}</th> :
                <td key={j} className={typeof v === "number" ? "n" : undefined}>{typeof v === "number" ? v.toLocaleString("en-US") : v}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function download(table: TableData, file: string) {
  const esc = (v: string | number) => {
    const s = String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const csv = [table.columns, ...table.rows].map((r) => r.map(esc).join(",")).join("\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url)); // revoking in the same tick can cancel the download in some browsers
}

/** Exhibit numbers come from a CSS counter in page order, so adding one never renumbers the source. */
export default function Exhibit({ id, title, sub, badge, note, sources, table, file, toggle = true, fold, children }: {
  id: string;
  title: string;
  sub?: string;
  badge?: string;
  note: string;
  sources: Source[];
  table: TableData;
  file: string;
  toggle?: boolean;
  /** Second-order evidence: the finding stays in view and the chart opens on demand. */
  fold?: boolean;
  children: ReactNode;
}) {
  const [asTable, setAsTable] = useState(false);
  // The first sentence of the subtitle (usually the units) stays in view; the method behind it opens on demand
  const [lead, more] = sub?.match(/^(.+?\.)\s+(?=[A-Z])(.+)$/s)?.slice(1) ?? [sub, ""];
  const body = (
    <>
      {lead && <p className="sub">{lead}</p>}
      {badge && <p className="badge">{badge}</p>}
      {asTable ? <TableView table={table} /> : <ChartLabel value={`Chart: ${title}. The numbers are in the table view.`}>{children}</ChartLabel>}
      {more && <details className="ex-notes"><summary>Notes on this exhibit</summary><p>{more}</p></details>}
      <figcaption className="exhibit-foot">
        <span>
          Source: {note}
          {sources.length > 0 && (
            <details className="ex-sources">
              <summary>{sources.length === 1 ? "1 document" : `${sources.length} documents`}</summary>
              <ul>{sources.map((s) => <li key={s.id}><a href={s.url} target="_blank" rel="noopener noreferrer">{s.title}</a> ({s.id})</li>)}</ul>
            </details>
          )}
        </span>
        <span className="actions">
          {toggle && (
            <button type="button" className="textbtn" aria-describedby={`${id}-t`} onClick={() => setAsTable(!asTable)}>
              {asTable ? "Show chart" : "Show table"}
            </button>
          )}
          <button type="button" className="textbtn" aria-describedby={`${id}-t`} onClick={() => download(table, file)}>Download data (CSV)</button>
        </span>
      </figcaption>
    </>
  );
  return (
    <figure className="exhibit" id={id} aria-labelledby={`${id}-t`}>
      <p className="exhibit-n">Exhibit</p>
      <h3 id={`${id}-t`}>{title}</h3>
      {fold ? <details className="ex-fold"><summary aria-describedby={`${id}-t`}>Show this exhibit</summary>{body}</details> : body}
    </figure>
  );
}
