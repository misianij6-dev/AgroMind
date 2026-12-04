import type { Result } from "../../types";

const MON = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"];
const MONTH = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

/** Twelve start months scored for planting. Height = score; best and alternative windows are marked with text. */
export function PlantingStrip({ months, best, alternatives, calendar }: { months: Result[]; best: number; alternatives: number[]; calendar?: Result[] | null }) {
  const calMonths = new Set((calendar ?? []).flatMap((s) => s.plant_months as number[]));
  return (
    <figure>
      <div className="grid grid-cols-12 items-end gap-1 sm:gap-2" role="list" aria-label="Planting score for each start month">
        {Array.from({ length: 12 }, (_, i) => {
          const m = months.find((x) => x.start_month === i + 1);
          const s = m?.score ?? 0;
          const isBest = i + 1 === best;
          const isAlt = alternatives.includes(i + 1);
          return (
            <div key={i} role="listitem" className="flex flex-col items-center gap-1"
              aria-label={`${MONTH[i]}: score ${m ? Math.round(s) : "not available"}${isBest ? ", best window" : isAlt ? ", alternative window" : ""}${calMonths.has(i + 1) ? ", national calendar planting month" : ""}`}>
              <span className="num text-xs text-ink-soft">{m ? Math.round(s) : "–"}</span>
              <div className="flex h-32 w-full items-end rounded-t bg-ground">
                <div className={`w-full rounded-t ${isBest ? "bg-maize" : isAlt ? "bg-leaf" : "bg-leaf/35"}`} style={{ height: `${s}%` }} />
              </div>
              <span className={`text-sm ${isBest ? "font-bold" : ""}`}>{MON[i]}</span>
              <span aria-hidden className="h-4 text-xs font-bold text-leaf-deep">{isBest ? "Best" : isAlt ? "Alt" : ""}</span>
              <span aria-hidden className={`h-1.5 w-full rounded-full ${calMonths.has(i + 1) ? "bg-water" : "bg-transparent"}`} />
            </div>
          );
        })}
      </div>
      <figcaption className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-ink-soft">
        <span><span aria-hidden className="mr-1 inline-block size-3 rounded-sm bg-maize align-middle" />Best start month</span>
        <span><span aria-hidden className="mr-1 inline-block size-3 rounded-sm bg-leaf align-middle" />Alternative</span>
        {calendar && <span><span aria-hidden className="mr-1 inline-block h-1.5 w-4 rounded-full bg-water align-middle" />National crop calendar planting months</span>}
      </figcaption>
    </figure>
  );
}
