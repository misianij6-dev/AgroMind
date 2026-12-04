import type { Result } from "../../types";

const HORIZON: Record<string, { color: string; text: string }> = {
  S: { color: "#8a5a00", text: "#ffffff" },
  W: { color: "#6f9bb3", text: "#17301f" },
  P: { color: "#e2a817", text: "#17301f" },
  Y: { color: "#2e6b3f", text: "#ffffff" },
  R: { color: "#2c6e91", text: "#ffffff" },
};

/** The IASDS drawn as a soil profile: each component is a horizon whose width is its score (0-100).
 *  Missing components are hatched and labelled; they are never drawn as zero or as full. */
export function SoilProfile({ components, compact }: { components: Result[]; compact?: boolean }) {
  return (
    <div className={compact ? "space-y-1" : "space-y-2"}>
      {components.map((c) => {
        const h = HORIZON[c.key];
        const missing = c.score === null || c.score === undefined;
        return (
          <div key={c.key} className="grid grid-cols-[minmax(0,1fr)] items-center gap-x-3 sm:grid-cols-[11rem_minmax(0,1fr)]">
            {!compact && (
              <div className="text-sm">
                <span className="font-bold">{c.label}</span>
                <span className="block text-ink-soft">weight {Math.round(c.weight * 100)}%</span>
              </div>
            )}
            <div className={`relative w-full overflow-hidden rounded-md bg-ground ${compact ? "h-3" : "h-11"}`}
              role="img" aria-label={`${c.label}: ${missing ? "missing" : `${Math.round(c.score)} out of 100`}`}>
              {missing ? (
                <div className="flex h-full items-center px-3 text-sm font-bold text-ink-soft"
                  style={{ backgroundImage: "repeating-linear-gradient(135deg, #d5ded3 0 6px, transparent 6px 12px)" }}>
                  {!compact && "Missing: not counted"}
                </div>
              ) : (
                <div className="flex h-full items-center justify-end rounded-md px-3" style={{ width: `${Math.max(4, c.score)}%`, background: h.color, color: h.text }}>
                  {!compact && <span className="num text-lg font-bold">{Math.round(c.score)}</span>}
                </div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
