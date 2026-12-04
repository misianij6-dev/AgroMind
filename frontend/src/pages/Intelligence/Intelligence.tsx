import { useCallback, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { SoilProfile } from "../../components/charts/SoilProfile";
import { Button, Caveats, Checkbox, Disclaimer, ErrorNotice, List, Notice, PageHeader, Panel, Select } from "../../components/common/ui";
import { FarmCropPicker } from "../../components/forms/FarmCropPicker";
import { useAction } from "../../hooks/useApi";
import { api } from "../../services/api";
import { MONTHS, type CropKey, type Result } from "../../types";

const BAND_STYLE: Record<string, string> = {
  favourable: "bg-leaf text-white", workable: "bg-maize text-ink", high_risk: "bg-caution text-white",
  not_recommended: "bg-danger text-white", insufficient_data: "bg-ink-soft text-white",
};

function ModuleSummary({ name, to, r }: { name: string; to: string; r?: Result }) {
  let line = "Not run";
  if (r?.status === "ok") {
    if (r.class) line = `${r.class.label} (${Math.round(r.score)}/100)`;
    else if (r.recommended) line = `Best start: ${r.recommended.start_month_name} (${r.recommended.suitability})`;
    else if (r.yield_t_per_ha !== undefined) line = `${r.yield_t_per_ha} t/ha (${r.range_t_per_ha[0]}–${r.range_t_per_ha[1]})`;
    else if (r.headline) line = r.headline;
  } else if (r?.message) line = r.message;
  return (
    <li className="py-3">
      <Link to={to} className="font-bold text-leaf-deep underline underline-offset-2">{name}</Link>
      <p>{line}</p>
    </li>
  );
}

export default function Intelligence() {
  const [params] = useSearchParams();
  const [farmId, setFarmId] = useState(params.get("farm") ?? "");
  const [crop, setCrop] = useState<CropKey>("maize");
  const [fert, setFert] = useState("low");
  const [seed, setSeed] = useState(false);
  const [month, setMonth] = useState("");
  const onFarm = useCallback((id: string) => setFarmId(id), []);
  const single = useAction((b: object) => api<Result>("/decision/analyse", { method: "POST", json: b }));
  const compare = useAction((b: object) => api<Result>("/decision/analyse", { method: "POST", json: b }));
  const base = { farm_id: farmId, fertiliser: fert, improved_seed: seed, planting_month: month ? Number(month) : null };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    compare.setResult(null);
    void single.run({ ...base, crop });
  };
  const r = single.result;
  const c = compare.result;

  return (
    <>
      <PageHeader title="Intelligence Centre"
        intro="Runs every module for one farm and crop, then combines them into a single score (IASDS) that shows each part, its weight, and anything that disagrees." />
      <Panel>
        <form onSubmit={submit} className="space-y-4">
          <FarmCropPicker farmId={farmId} crop={crop} onFarm={onFarm} onCrop={setCrop} />
          <div className="grid gap-4 sm:grid-cols-2">
            <Select label="Fertiliser or manure use" value={fert} onChange={(e) => setFert(e.target.value)}>
              <option value="none">None</option><option value="low">Some</option><option value="recommended">Recommended rates</option>
            </Select>
            <Select label="Planned planting month" value={month} onChange={(e) => setMonth(e.target.value)} hint="Optional: otherwise the best month, or the recorded planting date">
              <option value="">Use best or recorded</option>
              {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
            </Select>
          </div>
          <Checkbox label="Certified or improved seed" checked={seed} onChange={(e) => setSeed(e.target.checked)} />
          <div className="flex flex-wrap gap-3">
            <Button type="submit" busy={single.running} disabled={!farmId || compare.running}>{single.running ? "Running all modules" : "Analyse this crop"}</Button>
            <Button type="button" variant="secondary" busy={compare.running} disabled={!farmId || single.running}
              onClick={() => { single.setResult(null); void compare.run({ ...base, compare_all: true }); }}>
              {compare.running ? "Comparing four crops" : "Compare all crops"}
            </Button>
          </div>
          {(single.running || compare.running) && <p className="text-sm text-ink-soft">This fetches weather and soil data for your farm and can take up to a minute.</p>}
        </form>
      </Panel>

      <div className="mt-6 space-y-6" aria-live="polite">
        <ErrorNotice error={single.error ?? compare.error} />

        {r && (
          <>
            <section className="overflow-hidden rounded-panel border border-line bg-panel">
              <div className="grid gap-6 p-5 lg:grid-cols-[15rem_1fr] lg:p-6">
                <div>
                  <p className="text-ink-soft">{r.crop_name} at this farm</p>
                  <p className="num text-7xl leading-none font-extrabold">{r.overall_score !== null ? Math.round(r.overall_score) : "—"}</p>
                  <p className="text-ink-soft">IASDS out of 100</p>
                  <p className={`mt-3 inline-block rounded-ctl px-3 py-1 font-bold ${BAND_STYLE[r.recommendation.code]}`}>{r.recommendation.label}</p>
                  <p className="mt-3 text-sm">Reliability: <strong>{r.reliability}</strong>. Data available: {Math.round(r.completeness * 100)}% of the weighted components.</p>
                </div>
                <div>
                  <h2 className="mb-1">Score profile</h2>
                  <p className="mb-4 text-sm text-ink-soft">Each layer is one component; a full-width layer scores 100. Missing layers are left out of the score, not counted as zero.</p>
                  <SoilProfile components={r.components} />
                </div>
              </div>
              <div className="border-t border-line bg-ground/60 p-5 lg:p-6">
                <p className="max-w-3xl text-lg">{r.recommendation.advice}</p>
              </div>
            </section>

            {r.conflicts.length > 0 && (
              <Notice tone="caution" title={`${r.conflicts.length} point${r.conflicts.length > 1 ? "s" : ""} where the modules disagree`}>
                <List items={r.conflicts.map((x: Result) => x.message)} tone="caution" />
              </Notice>
            )}

            <div className="grid gap-6 lg:grid-cols-2">
              <Panel title="Why this result">
                <List items={r.explanation} />
              </Panel>
              <Panel title="Each module on its own">
                <ul className="divide-y divide-line">
                  <ModuleSummary name="Soil & weather suitability" to="/soil-weather" r={r.module_results.suitability} />
                  <ModuleSummary name="Planting advisor" to="/planting" r={r.module_results.planting} />
                  <ModuleSummary name="Yield predictor" to="/yield" r={r.module_results.yield} />
                  <ModuleSummary name="Irrigation advisor" to="/irrigation" r={r.module_results.irrigation} />
                </ul>
                {Object.keys(r.module_errors).length > 0 && (
                  <p className="mt-2 text-sm text-danger">Could not run: {Object.entries(r.module_errors).map(([k, v]) => `${k} (${v})`).join("; ")}</p>
                )}
              </Panel>
            </div>

            <Caveats warnings={r.warnings} missing={r.missing_data} limitations={r.limitations} />
            <details className="rounded-panel border border-line bg-panel px-4 py-3">
              <summary className="cursor-pointer font-bold">How the score is calculated</summary>
              <div className="mt-2 space-y-2 text-[0.95rem]">
                <p>IASDS = 0.25 × Soil + 0.20 × Weather + 0.20 × Planting window + 0.20 × Yield potential + 0.15 × Water. Each part is scored 0–100.</p>
                <p>Missing parts are left out and the other weights are scaled up. If less than 60% of the weight is available, no overall score is given.</p>
                <p>Any part below 40 caps the result at "High risk". A soil and weather class of "Not suitable" caps it at "Not recommended".</p>
                <p className="text-sm text-ink-soft">Versions: {Object.entries(r.versions).filter(([, v]) => v).map(([k, v]) => `${k} ${v}`).join(", ")}</p>
              </div>
            </details>
          </>
        )}

        {c && (
          <Panel title="Crops compared for this farm">
            <p className="mb-4 text-ink-soft">{c.note}</p>
            <ol className="divide-y divide-line">
              {c.crops.map((x: Result, i: number) => (
                <li key={x.crop} className="grid gap-3 py-4 sm:grid-cols-[2rem_10rem_1fr_9rem] sm:items-center">
                  <span className="num text-2xl font-bold text-ink-soft">{i + 1}</span>
                  <div>
                    <p className="text-lg font-bold">{x.crop_name}</p>
                    <p className="text-sm">{x.recommendation.label}</p>
                  </div>
                  <SoilProfile components={x.components} compact />
                  <div className="sm:text-right">
                    <p><span className="num text-3xl font-bold">{x.overall_score !== null ? Math.round(x.overall_score) : "—"}</span><span className="text-ink-soft">/100</span></p>
                    <p className="text-sm text-ink-soft">{x.best_window ? `Plant ${x.best_window}` : ""}{x.yield_t_per_ha ? `, ~${x.yield_t_per_ha} t/ha` : ""}</p>
                  </div>
                </li>
              ))}
            </ol>
            <p className="mt-2 text-sm text-ink-soft">Bars per crop, top to bottom: soil, weather, planting window, yield potential, water.</p>
          </Panel>
        )}
      </div>
      <Disclaimer>The integrated score is decision support, not a guarantee of a good harvest. It never hides a severe constraint behind an average.</Disclaimer>
    </>
  );
}
