import { useCallback, useState, type FormEvent } from "react";
import { PlantingStrip } from "../../components/charts/RainStrip";
import { Button, Caveats, Checkbox, Disclaimer, ErrorNotice, Notice, PageHeader, Panel, ScoreMeter, Select, Sources } from "../../components/common/ui";
import { FarmCropPicker } from "../../components/forms/FarmCropPicker";
import { useAction } from "../../hooks/useApi";
import { api } from "../../services/api";
import { MONTHS, type CropKey, type Result } from "../../types";
import { fmtDate } from "../../utils/format";

function WindowCard({ w, title }: { w: Result; title: string }) {
  return (
    <div className="rounded-panel border border-line p-4">
      <p className="text-sm text-ink-soft">{title}</p>
      <p className="text-xl font-bold">{w.start_month_name}: {w.suitability}</p>
      {w.next_window_start && <p className="text-sm text-ink-soft">Next: {fmtDate(w.next_window_start)} to {fmtDate(w.next_window_end)}</p>}
      <div className="mt-3 space-y-2">
        <ScoreMeter label="Overall" score={w.score} />
        <ScoreMeter label="Rain fit" score={w.rain_fit} />
        <ScoreMeter label="Temperature fit" score={w.temperature_fit} />
      </div>
      <ul className="mt-3 list-disc space-y-1 pl-5 text-[0.95rem] marker:text-leaf">{w.explanation?.map((e: string) => <li key={e}>{e}</li>)}</ul>
    </div>
  );
}

export default function Planting() {
  const [farmId, setFarmId] = useState("");
  const [crop, setCrop] = useState<CropKey>("maize");
  const [irrigated, setIrrigated] = useState(false);
  const [month, setMonth] = useState("");
  const onFarm = useCallback((id: string) => setFarmId(id), []);
  const { run, result: r, error, running } = useAction((body: object) => api<Result>("/planting/recommend", { method: "POST", json: body }));

  const submit = (e: FormEvent) => {
    e.preventDefault();
    void run({ farm_id: farmId, crop, irrigated, intended_month: month ? Number(month) : null });
  };

  return (
    <>
      <PageHeader title="Planting advisor" intro="Ranks every month as a start date, using ten years of rainfall and temperature at your farm, and the crop's needs." />
      <Panel>
        <form onSubmit={submit} className="space-y-4">
          <FarmCropPicker farmId={farmId} crop={crop} onFarm={onFarm} onCrop={setCrop} />
          <div className="grid gap-4 sm:grid-cols-2">
            <Select label="Month you're planning to plant" value={month} onChange={(e) => setMonth(e.target.value)} hint="Optional: we'll rate it alongside the best months">
              <option value="">No plan yet</option>
              {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
            </Select>
            <div className="sm:pt-8"><Checkbox label="I can irrigate this crop" checked={irrigated} onChange={(e) => setIrrigated(e.target.checked)} hint="Then rainfall matters less than temperature" /></div>
          </div>
          <Button type="submit" busy={running} disabled={!farmId}>{running ? "Analysing ten years of weather" : "Find planting windows"}</Button>
        </form>
      </Panel>

      <div className="mt-6 space-y-6" aria-live="polite">
        <ErrorNotice error={error} />
        {r?.status === "insufficient_data" && <Notice tone="caution" title={r.message} />}
        {r?.status === "ok" && (
          <>
            <Panel title={`Plant ${r.crop} in ${r.recommended.start_month_name}`}>
              <p className="mb-4 text-ink-soft">
                Confidence: <strong className="text-ink">{r.confidence}</strong>, based on {r.recommended.years_evaluated} seasons.
                {r.calendar_agreement === true && " This matches the national crop calendar."}
              </p>
              <PlantingStrip months={r.all_months} best={r.recommended.start_month}
                alternatives={r.alternatives.map((a: Result) => a.start_month)} calendar={r.crop_calendar_reference} />
            </Panel>
            <div className="grid gap-4 lg:grid-cols-3">
              <WindowCard w={r.recommended} title="Best window" />
              {r.alternatives.map((a: Result, i: number) => <WindowCard key={a.start_month} w={a} title={`Alternative ${i + 1}`} />)}
            </div>
            {r.intended_window && (
              <Panel title={`Your plan: ${r.intended_window.start_month_name}`}>
                <WindowCard w={r.intended_window} title="Planned start month" />
              </Panel>
            )}
            {r.near_term_check && <Notice title="Rain forecast for the next two weeks">{r.near_term_check.forecast_rain_14d_mm} mm forecast. {r.near_term_check.comment}</Notice>}
            <Caveats warnings={r.warnings} missing={r.missing_data} limitations={r.limitations} />
            <Sources sources={r.data_sources} method={r.method_version} />
          </>
        )}
      </div>
      <Disclaimer />
    </>
  );
}
