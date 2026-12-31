"use client";

import "maplibre-gl/dist/maplibre-gl.css";
import type { ExpressionSpecification, FilterSpecification, Map as MlMap, Popup as MlPopup } from "maplibre-gl";
import { useEffect, useRef, useState, type CSSProperties } from "react";

type Project = {
  id: string; project: string; country: string; track: string; status: string; round: string;
  mw: number; lat: number; lon: number; sponsor: string; tariff: number | null; implied: number | null; yield: number | null;
  image?: string | null; credit?: string | null;
  exact: boolean; // checked on a satellite image; otherwise near the closest town
};
type Factory = { place: string; lat: number; lon: number; plants: { stage: string; plant: string; owner: string; gw: number; status: string }[] };
type Route = {
  id: string; kind: "crude" | "lng" | "power" | "port" | "chokepoint"; name: string; via: string;
  status: "operating" | "planned" | "disrupted"; capacity: number | null; capacityUnit: string | null;
};
type MapData = {
  borders: GeoJSON.FeatureCollection<GeoJSON.Polygon | GeoJSON.MultiPolygon, { iso: string; name: string }>;
  grid: { lon: number; lat: number; y: number }[];
  projects: Project[];
  factories: Factory[];
  routes?: GeoJSON.FeatureCollection<GeoJSON.Geometry, Route>; // optional: every route layer is skipped when it is absent
};

const STYLE = "https://tiles.openfreemap.org/styles/positron";
const FOCUS = ["SAU", "OMN"];
const KEY = ["NAJRAN", "SHUAIBAH1", "SAKAKA", "SADAWI", "SAMTAH", "SUDAIR", "IBRI2"]; // plants labelled on the map
const GROUPS = [["country", "Country"], ["track", "Buying track"], ["status", "Status"]] as const;
type Group = (typeof GROUPS)[number][0];
const NAME: Record<string, string> = {
  KSA: "Saudi Arabia", SPPC: "SPPC tender", PIF: "PIF bilateral", "IPP tender": "Nama PWP tender",
  operating: "Operating", construction: "Under construction", development: "In development", bidding: "Bidding, no award yet",
  unconfirmed: "Not confirmed", qualified: "Bidders qualified", awarded: "Awarded", announced: "Announced only",
  crude: "Crude route", lng: "LNG route", power: "Power link", port: "Port", chokepoint: "Chokepoint", planned: "Planned", disrupted: "Disrupted",
};
const SWATCH: Record<string, string> = { SPPC: "amber", PIF: "blue", "IPP tender": "teal" };
const ROUTE_LAYERS = ["routes", "routes-planned", "route-points", "route-labels"];
const H = 0.25; // half the 0.5° display cell

const fmt = (v: number) => Math.round(v).toLocaleString("en-US");
const tariffOf = (p: Project) => (p.tariff ? `${p.tariff.toFixed(3)}¢/kWh` : p.implied ? `${p.implied.toFixed(2)}¢/kWh, implied by filed accounts` : p.status === "bidding" || p.status === "qualified" ? "No award yet" : "Not published");
const summary = (p: Project) => `${p.project}: ${fmt(p.mw)} MWac${p.sponsor ? `, led by ${p.sponsor}` : ""}. Tariff: ${tariffOf(p)}.`;

// Even-odd point-in-polygon over every ring, so a cell shows only if its centre is in Saudi Arabia or Oman
function inside(x: number, y: number, rings: GeoJSON.Position[][]) {
  let c = false;
  for (const r of rings)
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const [xi, yi] = r[i], [xj, yj] = r[j];
      if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
    }
  return c;
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, text = "") {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  return e;
}
function facts(rows: [string, string][]) {
  const dl = el("dl");
  for (const [k, v] of rows) dl.append(el("dt", k), el("dd", v));
  return dl;
}
/** Popup body, built node by node: data never reaches innerHTML. */
function card(ps: Project[], rs: Route[], fs: Factory[] = []) {
  const root = el("div");
  root.className = "pop";
  for (const p of ps) {
    const sec = el("section");
    if (p.image && /^[\w-]+\.(jpe?g|png|webp)$/i.test(p.image)) {
      const fig = el("figure"), img = el("img");
      img.src = `/img/${p.image}`;
      img.alt = `Satellite view of the ${p.project} site`;
      img.loading = "lazy";
      fig.append(img);
      if (p.credit) fig.append(el("figcaption", p.credit));
      sec.append(fig);
    }
    sec.append(el("h4", p.project), facts([
      ["Country", NAME[p.country] ?? p.country], ["Lead sponsor", p.sponsor || "Not yet awarded"], ["Capacity", `${fmt(p.mw)} MWac`],
      ["Tariff", tariffOf(p)], ["PVGIS yield", p.yield ? `${fmt(p.yield)} kWh/kWp` : "n/a"], ["Status", NAME[p.status] ?? p.status],
      ["Position", p.exact ? "Checked on a satellite image" : "Approximate, near the closest town"],
    ]));
    root.append(sec);
  }
  for (const f of fs.flatMap((x) => x.plants)) {
    const sec = el("section");
    sec.append(el("h4", f.plant), facts([["Makes", f.stage], ["Owner", f.owner], ["Capacity", `${f.gw} GW a year`], ["Status", NAME[f.status] ?? f.status]]));
    root.append(sec);
  }
  for (const r of rs) {
    const sec = el("section");
    const rows: [string, string][] = [["Type", NAME[r.kind] ?? r.kind], ["Status", NAME[r.status] ?? r.status ?? ""]];
    if (r.via) rows.push(["Via", r.via]);
    if (r.capacity != null) rows.push(["Capacity", `${r.capacity.toLocaleString("en-US")} ${r.capacityUnit ?? ""}`.trim()]);
    sec.append(el("h4", r.name), facts(rows));
    root.append(sec);
  }
  return root;
}

export default function GulfMap() {
  const box = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MlMap | null>(null);
  const popRef = useRef<MlPopup | null>(null);
  const [data, setData] = useState<MapData | null>(null);
  const [state, setState] = useState<"waiting" | "ready" | "fallback">("waiting");
  const [off, setOff] = useState<Record<Group, string[]>>({ country: [], track: [], status: [] });
  const [show, setShow] = useState({ yield: true, routes: true, factories: true });
  const [picked, setPicked] = useState("");

  // Fetch the data, the library and the base map only once the map is within ~600px of the viewport
  useEffect(() => {
    const host = box.current;
    if (!host) return;
    let map: MlMap | undefined;
    let gone = false;
    const fail = () => {
      map?.remove();
      map = undefined;
      mapRef.current = null;
      if (!gone) setState("fallback");
    };
    const io = new IntersectionObserver(async ([entry]) => {
      if (!entry.isIntersecting) return;
      io.disconnect();
      try {
        const res = await fetch("/data/map.json");
        if (!res.ok) throw new Error(`map.json: HTTP ${res.status}`);
        const d: MapData = await res.json();
        if (gone) return;
        setData(d);
        if (!document.createElement("canvas").getContext("webgl2")) return fail(); // MapLibre 6 draws with WebGL2 only
        const ml = await import("maplibre-gl");
        if (gone) return;
        // MapLibre 6 looks for its worker beside its own file, which the bundler moves; point it at the copy the bundler emits
        ml.setWorkerUrl(new URL("maplibre-gl/dist/maplibre-gl-worker.mjs", import.meta.url).href);

        const css = getComputedStyle(document.documentElement);
        const c = (n: string) => css.getPropertyValue(`--${n}`).trim();
        const rings = d.borders.features
          .filter((f) => FOCUS.includes(f.properties.iso))
          .flatMap((f) => (f.geometry.type === "Polygon" ? f.geometry.coordinates : f.geometry.coordinates.flat()));
        const xs = rings.flat().map((p) => p[0]), ys = rings.flat().map((p) => p[1]);
        const [w, s, e, n] = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];

        map = new ml.Map({
          container: host, style: STYLE, bounds: [w, s, e, n], fitBoundsOptions: { padding: 24 },
          maxBounds: [w - 14, s - 9, e + 14, n + 9],
          cooperativeGestures: true, dragRotate: false, pitchWithRotate: false, touchPitch: false,
        });
        mapRef.current = map;
        map.touchZoomRotate.disableRotation();
        map.keyboard.disableRotation();
        map.addControl(new ml.NavigationControl({ showCompass: false }), "top-right");
        map.addControl(new ml.ScaleControl({ unit: "metric" }), "bottom-left");
        let styled = false;
        map.on("style.load", () => (styled = true));
        // Before the style loads an error means no base map, so fall back; later ones (a missing tile) are only logged
        map.on("error", (ev) => (styled ? console.warn(ev.error) : fail()));

        const m = map;
        m.on("load", () => {
          const below = m.getStyle().layers.find((l) => l.type === "symbol")?.id; // keep the base map's place names on top
          const yv = d.grid.map((g) => g.y), lo = Math.min(...yv), hi = Math.max(...yv);
          m.addSource("yield", {
            type: "geojson",
            data: {
              type: "FeatureCollection",
              features: d.grid.filter((g) => inside(g.lon, g.lat, rings)).map((g) => ({
                type: "Feature", properties: { y: g.y },
                geometry: { type: "Polygon", coordinates: [[[g.lon - H, g.lat - H], [g.lon + H, g.lat - H], [g.lon + H, g.lat + H], [g.lon - H, g.lat + H], [g.lon - H, g.lat - H]]] },
              })),
            },
          });
          m.addLayer({
            id: "yield", type: "fill", source: "yield",
            paint: { "fill-color": ["interpolate", ["linear"], ["get", "y"], lo, c("sun-0"), (lo + hi) / 2, c("sun-1"), hi, c("sun-2")], "fill-opacity": 0.8, "fill-antialias": false },
          }, below);
          m.addSource("borders", { type: "geojson", data: d.borders });
          m.addLayer({ id: "outline", type: "line", source: "borders", filter: ["in", ["get", "iso"], ["literal", FOCUS]], paint: { "line-color": c("ink"), "line-width": 1.2 } }, below);

          const clickable = ["projects"];
          if (d.routes?.features?.length) {
            m.addSource("routes", { type: "geojson", data: d.routes });
            const color: ExpressionSpecification = ["case", ["==", ["get", "status"], "disrupted"], c("alert"),
              ["match", ["get", "kind"], "crude", c("route-crude"), "lng", c("route-lng"), "power", c("route-power"), c("ink-2")]];
            for (const planned of [false, true]) {
              m.addLayer({
                id: planned ? "routes-planned" : "routes", type: "line", source: "routes",
                filter: ["all", ["!=", ["geometry-type"], "Point"], [planned ? "==" : "!=", ["get", "status"], "planned"]],
                layout: { "line-cap": "round", "line-join": "round" },
                paint: { "line-color": color, "line-width": 2.5, ...(planned ? { "line-dasharray": [2, 1.5] } : {}) },
              });
            }
            const choke: ExpressionSpecification = ["==", ["get", "kind"], "chokepoint"];
            m.addLayer({
              id: "route-points", type: "circle", source: "routes", filter: ["==", ["geometry-type"], "Point"],
              paint: { "circle-radius": ["case", choke, 6, 4], "circle-color": c("paper"), "circle-stroke-width": 2, "circle-stroke-color": ["case", choke, c("alert"), c("ink")] },
            });
            m.addLayer({
              id: "route-labels", type: "symbol", source: "routes", filter: ["==", ["geometry-type"], "Point"],
              layout: { "text-field": ["get", "name"], "text-font": ["Noto Sans Italic"], "text-size": 12, "text-anchor": "top", "text-offset": [0, 0.8], "text-optional": true },
              paint: { "text-color": c("ink-2"), "text-halo-color": c("paper"), "text-halo-width": 1.6 },
            });
            clickable.push("routes", "routes-planned", "route-points");
          }

          m.addSource("projects", {
            type: "geojson",
            data: {
              type: "FeatureCollection",
              features: d.projects.map((p) => ({
                type: "Feature", properties: { id: p.id, exact: p.exact, country: p.country, track: p.track, status: p.status, mw: p.mw, label: `${p.project}${p.tariff ? ` ${p.tariff.toFixed(2)}¢` : ""}` },
                geometry: { type: "Point", coordinates: [p.lon, p.lat] },
              })),
            },
          });
          // Circle area tracks MW; radius and label offset grow together with zoom
          const r = (k: number): ExpressionSpecification => ["*", k, ["sqrt", ["get", "mw"]]];
          const zoomed = (f: (k: number) => ExpressionSpecification): ExpressionSpecification => ["interpolate", ["linear"], ["zoom"], 3, f(0.16), 5, f(0.28), 8, f(0.6)];
          const bidding: ExpressionSpecification = ["in", ["get", "status"], ["literal", ["bidding", "qualified"]]];
          m.addLayer({
            id: "projects", type: "circle", source: "projects",
            layout: { "circle-sort-key": ["-", 0, ["get", "mw"]] },
            paint: {
              "circle-radius": zoomed(r),
              "circle-color": ["match", ["get", "track"], "PIF", c("blue"), "IPP tender", c("teal"), c("amber")],
              "circle-opacity": ["case", bidding, 0, 1],
              // The edge says how sure the position is, and keeps amber plants visible on the amber end of the yield ramp
              "circle-stroke-color": ["case", ["any", bidding, ["get", "exact"]], c("ink"), c("paper")],
              "circle-stroke-width": ["case", bidding, 2.5, ["get", "exact"], 2.5, 1.5],
            },
          });
          m.addLayer({
            id: "labels", type: "symbol", source: "projects", filter: ["in", ["get", "id"], ["literal", KEY]],
            layout: {
              "text-field": ["get", "label"], "text-font": ["Noto Sans Regular"], "text-size": 12, "text-optional": true,
              "text-variable-anchor": ["left", "right", "top", "bottom"], "text-radial-offset": zoomed((k) => ["+", 0.4, ["/", r(k), 12]]),
            },
            paint: { "text-color": c("ink"), "text-halo-color": c("paper"), "text-halo-width": 1.6 },
          });

          // Factories are squares, so shape tells them from plants; the icon is drawn here because the base style has none
          const [side, px] = [30, new Uint8ClampedArray(30 * 30 * 4)];
          const ink = [15, 25, 35], paper = [255, 255, 255];
          for (let i = 0; i < side * side; i++) {
            const edge = Math.min(i % side, side - 1 - (i % side), Math.floor(i / side), side - 1 - Math.floor(i / side));
            px.set([...(edge < 4 ? paper : ink), 255], i * 4);
          }
          m.addImage("factory", { width: side, height: side, data: px }, { pixelRatio: 2 });
          m.addSource("factories", {
            type: "geojson",
            data: { type: "FeatureCollection", features: d.factories.map((f) => ({ type: "Feature", properties: { place: f.place, label: `${f.place}: ${[...new Set(f.plants.filter((x) => x.status === "operating").map((x) => x.stage.toLowerCase()))].join(", ")}` }, geometry: { type: "Point", coordinates: [f.lon, f.lat] } })) },
          });
          m.addLayer({
            id: "factories", type: "symbol", source: "factories",
            layout: { "icon-image": "factory", "icon-allow-overlap": true, "text-field": ["get", "label"], "text-font": ["Noto Sans Regular"], "text-size": 12, "text-optional": true, "text-variable-anchor": ["right", "top", "bottom", "left"], "text-radial-offset": 0.9 },
            paint: { "text-color": c("ink"), "text-halo-color": c("paper"), "text-halo-width": 1.6 },
          });
          clickable.push("factories");

          const pop = new ml.Popup({ maxWidth: "290px", focusAfterOpen: false });
          popRef.current = pop;
          const byId = new Map(d.projects.map((p) => [p.id, p]));
          for (const id of clickable) {
            m.on("mouseenter", id, () => (m.getCanvas().style.cursor = "pointer"));
            m.on("mouseleave", id, () => (m.getCanvas().style.cursor = ""));
          }
          m.on("click", (ev) => {
            const hits = m.queryRenderedFeatures(ev.point, { layers: clickable });
            if (!hits.length) return;
            const ps = [...new Set(hits.filter((f) => f.layer.id === "projects").map((f) => byId.get(f.properties.id)!))];
            const fs = hits.filter((f) => f.layer.id === "factories").map((f) => d.factories.find((x) => x.place === f.properties.place)!);
            const rs = hits.filter((f) => !["projects", "factories"].includes(f.layer.id)).map((f) => f.properties as Route);
            pop.setLngLat(ev.lngLat).setDOMContent(card(ps, rs, fs)).addTo(m);
          });
          setState("ready");
        });
      } catch {
        fail();
      }
    }, { rootMargin: "600px" });
    io.observe(host);
    return () => {
      gone = true;
      io.disconnect();
      map?.remove();
      mapRef.current = null;
    };
  }, []);

  // Chips and layer toggles drive the map through filters and visibility, not by redrawing it
  useEffect(() => {
    const m = mapRef.current;
    if (state !== "ready" || !m) return;
    const f = ["all", ...GROUPS.map(([g]) => ["!", ["in", ["get", g], ["literal", off[g]]]])] as FilterSpecification;
    m.setFilter("projects", f);
    m.setFilter("labels", ["all", f, ["in", ["get", "id"], ["literal", KEY]]] as FilterSpecification);
  }, [off, state]);
  useEffect(() => {
    const m = mapRef.current;
    if (state !== "ready" || !m) return;
    m.setLayoutProperty("yield", "visibility", show.yield ? "visible" : "none");
    m.setLayoutProperty("factories", "visibility", show.factories ? "visible" : "none");
    for (const id of ROUTE_LAYERS) if (m.getLayer(id)) m.setLayoutProperty(id, "visibility", show.routes ? "visible" : "none");
  }, [show, state]);

  const goTo = (id: string) => {
    setPicked(id);
    const m = mapRef.current, p = data?.projects.find((x) => x.id === id);
    if (!m || !p) return;
    const view = { center: [p.lon, p.lat] as [number, number], zoom: Math.max(m.getZoom(), 7) };
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) m.jumpTo(view);
    else m.flyTo({ ...view, essential: false });
    popRef.current?.setLngLat(view.center).setDOMContent(card([p], [])).addTo(m);
  };

  if (state === "fallback")
    return (
      <div className="map-fallback">
        <img src="/img/cm-pvout-saudi.jpg" alt="Static map of solar PV output potential across Saudi Arabia" onError={(e) => (e.currentTarget.hidden = true)} />
        <p>The interactive map needs WebGL and the OpenFreeMap base map, and one of them did not load here. The projects are listed below.</p>
        {data && (
          <div className="table-wrap">
            <table>
              <thead><tr><th scope="col">Project</th><th scope="col">Country</th><th scope="col">Track</th><th scope="col">Status</th><th scope="col" className="n">MWac</th><th scope="col" className="n">US¢/kWh</th><th scope="col" className="n">kWh/kWp</th></tr></thead>
              <tbody>
                {data.projects.map((p) => (
                  <tr key={p.id}>
                    <th scope="row">{p.project}</th><td>{NAME[p.country] ?? p.country}</td><td>{NAME[p.track] ?? p.track}</td><td>{NAME[p.status] ?? p.status}</td>
                    <td className="n">{fmt(p.mw)}</td><td className="n">{p.tariff ? p.tariff.toFixed(3) : ""}</td><td className="n">{p.yield ? fmt(p.yield) : ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    );

  const shown = data?.projects.filter((p) => GROUPS.every(([g]) => !off[g].includes(p[g]))).length ?? 0;
  const yv = data?.grid.map((g) => g.y) ?? [];
  const kinds = [...new Set(data?.routes?.features?.map((f) => f.properties.kind) ?? [])];
  const choice = data?.projects.find((p) => p.id === picked);
  const toggle = (g: Group, v: string) => setOff((o) => ({ ...o, [g]: o[g].includes(v) ? o[g].filter((x) => x !== v) : [...o[g], v] }));

  return (
    <div className="map-shell">
      <div className="map-rail" aria-busy={!data}>
        {data && (
          <>
            {GROUPS.map(([g, label]) => (
              <fieldset key={g}>
                <legend>{label}</legend>
                <div className="chips">
                  {[...new Set(data.projects.map((p) => p[g]))].map((v) => (
                    <button key={v} type="button" className="chip" aria-pressed={!off[g].includes(v)} onClick={() => toggle(g, v)}>
                      {g === "track" && <i className="dot" style={{ "--c": `var(--${SWATCH[v] ?? "grey"})` } as CSSProperties} />}
                      {g === "status" && <i className={v === "bidding" || v === "qualified" ? "dot ring" : "dot"} style={{ "--c": "var(--ink-2)" } as CSSProperties} />}
                      {NAME[v] ?? v}
                      <span className="n">{data.projects.filter((p) => p[g] === v).length}</span>
                    </button>
                  ))}
                </div>
              </fieldset>
            ))}
            <fieldset>
              <legend>Layers</legend>
              <label className="check">
                <input type="checkbox" checked={show.yield} onChange={(e) => setShow((s) => ({ ...s, yield: e.target.checked }))} />
                Tracked PV yield, kWh/kWp a year
              </label>
              <div className="ramp" aria-hidden="true" />
              <div className="ramp-scale"><span>{fmt(Math.min(...yv))}</span><span>{fmt(Math.max(...yv))}</span></div>
              <label className="check" style={{ marginTop: 12 }}>
                <input type="checkbox" checked={show.factories} onChange={(e) => setShow((s) => ({ ...s, factories: e.target.checked }))} />
                <i className="dot square" /> Solar factories
              </label>
              {kinds.length > 0 && (
                <>
                  <label className="check" style={{ marginTop: 12 }}>
                    <input type="checkbox" checked={show.routes} onChange={(e) => setShow((s) => ({ ...s, routes: e.target.checked }))} />
                    Export routes, ports and chokepoints
                  </label>
                  <ul className="key">
                    {kinds.map((k) => (
                      <li key={k}>
                        <i className={k === "port" || k === "chokepoint" ? "dot ring" : "dot line"} style={{ "--c": `var(--${k === "chokepoint" ? "alert" : k === "port" ? "ink" : `route-${k}`})`, borderColor: k === "port" ? "var(--ink)" : k === "chokepoint" ? "var(--alert)" : undefined } as CSSProperties} />
                        {NAME[k] ?? k}
                      </li>
                    ))}
                    <li><i className="dot line dash" style={{ "--c": "var(--ink-2)" } as CSSProperties} />{NAME.planned}</li>
                    <li><i className="dot line" style={{ "--c": "var(--alert)" } as CSSProperties} />{NAME.disrupted}</li>
                  </ul>
                </>
              )}
            </fieldset>
          </>
        )}
      </div>
      <div className="map-side">
        {state === "waiting" && <p className="map-wait" role="status">Loading the map</p>}
        <div ref={box} className="map-canvas" role="region" aria-label="Map of solar yield, tendered plants, factories and export routes. The list below it opens any plant; the table view lists them all." />
        {data && (
          <div className="map-foot">
            <div>
              <label className="lbl" htmlFor="goto">Go to plant</label>
              <select id="goto" value={picked} disabled={state !== "ready"} onChange={(e) => goTo(e.target.value)}>
                <option value="">Choose a plant</option>
                {[...data.projects].sort((a, b) => a.project.localeCompare(b.project)).map((p) => <option key={p.id} value={p.id}>{p.project}</option>)}
              </select>
            </div>
            <p className="map-status" aria-live="polite">
              Showing {shown} of {data.projects.length} projects. {choice && summary(choice)}
            </p>
            <p className="map-note">Circle area shows capacity. A dark edge marks a position checked on a satellite image, a white edge one near the closest town. A hollow ring has no award yet.</p>
          </div>
        )}
      </div>
    </div>
  );
}
