// Icons are Phosphor (MIT, regular weight, 256 grid), copied as path data so the page loads no icon package.
// Flags are HatScripts circle-flags (MIT), served from /flags/{iso2}.svg.

const PATHS = {
  sun: "",
  solar: "",
  power: "",
  bank: "",
  deal: "",
  rules: "",
  calendar: "",
  battery: "",
  grid: "",
  oil: "",
  gas: "",
  ship: "",
  port: "",
  plant: "",
  shield: "",
  risk: "",
  globe: "",
  trend: "",
  money: "",
  clock: "",
} as const;
export type IconName = keyof typeof PATHS;

/** Decorative by default; pass label when the icon carries meaning on its own. */
export function Icon({ name, size = 18, label }: { name: IconName; size?: number; label?: string }) {
  return (
    <svg className="icon" width={size} height={size} viewBox="0 0 256 256" fill="currentColor" role={label ? "img" : undefined}
      aria-label={label} aria-hidden={label ? undefined : true}>
      <path d={PATHS[name]} />
    </svg>
  );
}

/** Country flag by ISO 3166-1 alpha-2 code (lower case). Decorative unless label is given. */
export function Flag({ iso, size = 18, label }: { iso: string; size?: number; label?: string }) {
  return <img className="flag" src={`/flags/${iso}.svg`} width={size} height={size} alt={label ?? ""} aria-hidden={label ? undefined : true} />;
}
