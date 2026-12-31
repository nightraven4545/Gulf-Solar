import "@fontsource-variable/archivo/wdth.css";
import "@fontsource-variable/source-serif-4/opsz.css";
import "./globals.css";
import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import data from "@/public/data/case.json";

const SITE = "https://gulf-solar-web.vercel.app";
const REPO = "https://github.com/nightraven4545/Gulf-Solar";
const h = data.headline;
const dr = data.drivers;
const cr = data.credit;
const bt = data.backtest;
const u = data.uncertainty;
const ppa = data.presets[1].years;
const pct = (v: number) => `${(v * 100).toFixed(1)}%`;
const wf = Object.fromEntries(data.bridge.map((b) => [b.name, b.value]));

const title = "Saudi Arabia's record solar tariffs, and what Oman can copy";
const description = `Oman already got a Saudi-style thin return at its first large solar plant. What it lacks is Saudi contract design: 1 GW lots with ${ppa}-year contracts would take its solar from ${h.omanCommercial.toFixed(2)} to ${h.omanDesign.toFixed(2)} US cents, clearly below gas.`;
const authors = [
  { name: "Shreshtha", url: "https://github.com/nightraven4545" },
  { name: "Anklesh", url: "https://github.com/DogInfantry" },
];

export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  title: { default: `${title} | Gulf solar tariffs`, template: "%s | Gulf solar tariffs" },
  description,
  authors,
  keywords: ["Saudi solar tariff", "LCOE", "NREP", "SPPC", "Najran solar", "Oman solar", "Nama PWP", "solar PPA", "project finance", "Strait of Hormuz", "Gulf renewables"],
  alternates: { canonical: "/" },
  openGraph: {
    type: "article", url: SITE, siteName: "Gulf solar tariffs", title, description, locale: "en_GB",
    images: [{ url: "/og.jpg", width: 1280, height: 640, alt: `Najran solar PV, awarded at ${h.tariff} US cents per kWh, over a satellite view of a Saudi solar plant` }],
  },
  twitter: { card: "summary_large_image", title, description, images: ["/og.jpg"] },
};

export const viewport: Viewport = { width: "device-width", initialScale: 1 };

// Structured data for search and answer engines; every figure is read from case.json, as on the page
const firstYear = Math.floor(Math.min(...data.history.map((p) => p.t)));
const person = authors.map((a) => ({ "@type": "Person", ...a }));
const faq: [string, string][] = [
  ["Why are Saudi solar tariffs so low?",
    `Strong sun, low disclosed build costs and thin accepted returns. Bridging IRENA's global average of USD ${wf["IRENA global average 2025"].toFixed(0)}/MWh to Najran's USD ${wf["Najran, real equivalent"].toFixed(1)} (real), energy yield explains USD ${(-wf["Energy yield"]).toFixed(0)}, accepted return ${(-wf["Return accepted (and life)"]).toFixed(0)}, capex ${(-wf["Capex"]).toFixed(0)} and O&M ${(-wf["O&M"]).toFixed(0)}. Najran earns about ${pct(h.irr)} a year before leverage at its disclosed cost of USD ${Math.round(h.capexDisclosed)}/kWac.`],
  ["Is a 1.1 cent solar tariff a real cost?",
    `No. Najran's ${h.tariff} US cents per kWh is a price, flat for ${ppa} years; in constant real terms it is ${h.real.toFixed(2)} cents. The plant costs about ${h.preFin.toFixed(2)} cents to build and run before any return, so the bid leaves ${h.left.toFixed(2)} cents for lenders, equity and tax, against ${(h.required - h.preFin).toFixed(2)} cents at a commercial hurdle.`],
  ["What would a Saudi solar bid cost today?",
    `About ${dr.r8Now.toFixed(2)} US cents per kWh at Najran's own return: ${dr.scenarios[0].tariff.toFixed(2)} with normal shipping through the Strait of Hormuz and ${dr.scenarios[dr.scenarios.length - 1].tariff.toFixed(2)} with the strait closed for the whole build.`],
  ["Can Oman match Saudi solar prices?",
    `Not at commercial returns, but it can beat gas. A ${data.omanRecord.mw} MW Omani plant needs ${h.omanCommercial.toFixed(2)} cents today (P10 to P90 ${u.today.low.toFixed(2)} to ${u.today.high.toFixed(2)}) against ${h.gas.toFixed(2)} cents of gas fuel; 1 GW lots with ${ppa}-year contracts bring it to ${h.omanDesign.toFixed(2)} cents (${u.design.low.toFixed(2)} to ${u.design.high.toFixed(2)}).`],
  ["Has Oman already bought solar at a thin return?",
    `At its first large solar plant, yes. Filed accounts imply Ibri II is paid ${bt.implied.toFixed(2)} cents per kWh, ${(-bt.gapPpa * 100).toFixed(0)}% below what a commercial return needs there. That is one plant awarded in 2019, priced from its owner's accounts; if it runs 30 years it returns ${pct(u.ibriIrr30.base)} a year.`],
  ["What does Oman's credit rating cost its solar tariffs?",
    `Each Moody's notch between Saudi Arabia's and Oman's sovereign ratings adds about ${cr.perNotch.toFixed(3)} cents per kWh to a GW-scale Omani solar tariff. Closing the whole gap saves ${cr.support.toFixed(2)} cents before a guarantor's fee and ${cr.supportNet.toFixed(2)} cents after an illustrative one.`],
];
const ld = [
  {
    "@context": "https://schema.org", "@type": "Report", headline: title, description, url: SITE, image: `${SITE}/og.jpg`,
    author: person, dateModified: data.meta.asOf, inLanguage: "en", isBasedOn: REPO,
    about: ["Solar power in Saudi Arabia", "Solar power in Oman", "Levelized cost of electricity", "Power purchase agreement"],
  },
  {
    "@context": "https://schema.org", "@type": "Dataset", name: "NREP tariff and LCOE model", description, url: SITE,
    creator: person, license: "https://www.apache.org/licenses/LICENSE-2.0", isAccessibleForFree: true,
    spatialCoverage: ["Saudi Arabia", "Oman"], temporalCoverage: `${firstYear}/${data.meta.asOf}`, dateModified: data.meta.asOf,
    distribution: [
      { "@type": "DataDownload", encodingFormat: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", contentUrl: `${SITE}/downloads/NREP_Tariff_LCOE_Model.xlsx` },
      { "@type": "DataDownload", encodingFormat: "application/json", contentUrl: `${SITE}/data/case.json` },
    ],
  },
  {
    "@context": "https://schema.org", "@type": "FAQPage",
    mainEntity: faq.map(([q, a]) => ({ "@type": "Question", name: q, acceptedAnswer: { "@type": "Answer", text: a } })),
  },
];

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        {children}
        {ld.map((x) => (
          // JSON from our own data; "<" is escaped so no value can close the script tag
          <script key={x["@type"]} type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(x).replace(/</g, "\\u003c") }} />
        ))}
      </body>
    </html>
  );
}
