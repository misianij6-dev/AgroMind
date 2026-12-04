import { lazy, Suspense, useCallback, useState } from "react";
import { Button, Caveats, Checkbox, Disclaimer, ErrorNotice, List, Loading, Notice, PageHeader, Panel, ScoreMeter, Sources, SourceTag } from "../../components/common/ui";
import { FarmCropPicker } from "../../components/forms/FarmCropPicker";
import { useAction } from "../../hooks/useApi";
import { api } from "../../services/api";
import type { CropKey, Result } from "../../types";
import { fmtNum } from "../../utils/format";

const WeatherPanel = lazy(() => import("../../components/charts/WeatherCharts").then((m) => ({ default: m.WeatherPanel })));

export default function SoilWeather() {
  const [farmId, setFarmId] = useState("");
  const [crop, setCrop] = useState<CropKey>("maize");
  const [irrigated, setIrrigated] = useState(false);
  const onFarm = useCallback((id: string) => setFarmId(id), []);
  const soil = useAction(() => api<Result>("/soil/analyse", { method: "POST", json: { farm_id: farmId } }));
  const suit = useAction(() => api<Result>("/suitability/evaluate", { method: "POST", json: { farm_id: farmId, crop, irrigated } }));
  const s = soil.result;
  const r = suit.result;

  return (
    <>
      <PageHeader title="Soil & weather" intro="See what your soil and climate are like, and how well they suit a crop. Measured values always take priority over map estimates." />
      <Panel>
        <div className="space-y-4">
          <FarmCropPicker farmId={farmId} crop={crop} onFarm={onFarm} onCrop={setCrop} />
          <Checkbox label="The crop will be irrigated" checked={irrigated} onChange={(e) => setIrrigated(e.target.checked)} />
          <div className="flex flex-wrap gap-3">
            <Button busy={suit.running} disabled={!farmId} onClick={() => void suit.run()}>Check crop suitability</Button>
            <Button variant="secondary" busy={soil.running} disabled={!farmId} onClick={() => void soil.run()}>Analyse soil only</Button>
          </div>
        </div>
      </Panel>

      <div className="mt-6 space-y-6" aria-live="polite">
        <ErrorNotice error={suit.error ?? soil.error} />
        {r?.status === "insufficient_data" && <Notice tone="caution" title={r.message}><List items={r.missing_data} /></Notice>}
        {r?.status === "ok" && (
          <Panel title={`${r.class.label} for ${r.crop} (${r.class.code})`}>
            <p className="mb-4 text-ink-soft">{r.explanation} {r.season && `Season assessed: starting ${r.season.start_month_name}, ${r.season.length_months} months.`}</p>
            <div className="grid gap-4 sm:grid-cols-3">
              <ScoreMeter label="Overall suitability" score={r.score} />
              <ScoreMeter label="Soil" score={r.soil_score} />
              <ScoreMeter label="Weather" score={r.weather_score} />
            </div>
            <div className="mt-5 overflow-x-auto">
              <table className="w-full min-w-[560px] text-left">
                <caption className="sr-only">Suitability factors</caption>
                <thead className="border-b border-line text-sm text-ink-soft"><tr><th className="py-2 pr-3">Factor</th><th className="pr-3">Value</th><th className="pr-3">Score</th><th className="pr-3">Source</th><th>Why</th></tr></thead>
                <tbody>
                  {r.factors.map((f: Result) => (
                    <tr key={f.factor} className="border-b border-line/60 align-top last:border-0">
                      <td className="py-2 pr-3 font-bold">{f.label}{f.limiting && <span className="block text-sm font-normal text-danger">Limiting</span>}</td>
                      <td className="num pr-3">{typeof f.value === "number" ? fmtNum(f.value, 2) : f.value} <span className="font-sans text-sm text-ink-soft">{f.unit !== "class" ? f.unit : ""}</span></td>
                      <td className="num pr-3">{Math.round(f.score)}</td>
                      <td className="pr-3"><SourceTag type={f.source_type} title={f.source} /></td>
                      <td className="text-sm text-ink-soft">{f.reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 text-sm text-ink-soft">Data completeness: {Math.round(r.completeness * 100)}% of factors available.</p>
            {r.suggestions?.length > 0 && <div className="mt-4"><h3 className="mb-2">What you can do</h3><List items={r.suggestions} /></div>}
            <div className="mt-4"><Caveats warnings={r.warnings} missing={r.missing_data} /></div>
            <Sources sources={r.data_sources} method={r.method_version} />
          </Panel>
        )}

        {s && (
          <Panel title="Soil analysis">
            <div className="overflow-x-auto">
              <table className="w-full min-w-[560px] text-left">
                <thead className="border-b border-line text-sm text-ink-soft"><tr><th className="py-2 pr-3">Property</th><th className="pr-3">Value</th><th className="pr-3">Level</th><th className="pr-3">Source</th><th>Meaning</th></tr></thead>
                <tbody>
                  {s.properties.map((p: Result) => (
                    <tr key={p.property} className="border-b border-line/60 align-top last:border-0">
                      <td className="py-2 pr-3 font-bold">{p.label}</td>
                      <td className="num pr-3">{typeof p.value === "number" ? fmtNum(p.value, 2) : p.value} <span className="font-sans text-sm text-ink-soft">{p.unit}</span></td>
                      <td className="pr-3">{p.band}</td>
                      <td className="pr-3"><SourceTag type={p.source_type} title={`${p.source}, ${p.recorded_at}`} /></td>
                      <td className="text-sm text-ink-soft">{p.advice}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {s.suggestions?.length > 0 && <div className="mt-4"><List items={s.suggestions} /></div>}
            <div className="mt-4"><Caveats warnings={s.warnings} missing={s.missing} /></div>
          </Panel>
        )}

        {farmId && (
          <Panel title="Weather at this farm">
            <Suspense fallback={<Loading label="Loading charts" />}><WeatherPanel farmId={farmId} /></Suspense>
          </Panel>
        )}
      </div>
      <Disclaimer>Map soil estimates (SoilGrids) are modelled at 250 m and are not a substitute for a laboratory test of your field.</Disclaimer>
    </>
  );
}
