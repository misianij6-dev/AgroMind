import { useCallback, useState, type FormEvent } from "react";
import { Button, Caveats, Checkbox, Disclaimer, ErrorNotice, Field, List, Notice, PageHeader, Panel, Select, Sources } from "../../components/common/ui";
import { FarmCropPicker } from "../../components/forms/FarmCropPicker";
import { useAction } from "../../hooks/useApi";
import { api } from "../../services/api";
import type { CropKey, Farm, Result } from "../../types";
import { fmtNum } from "../../utils/format";

function RangeBar({ low, est, high, typical, attainable }: { low: number; est: number; high: number; typical: number; attainable: number }) {
  const max = Math.max(high, attainable) * 1.1;
  const p = (x: number) => `${(x / max) * 100}%`;
  return (
    <figure className="mt-4">
      <div className="relative h-14" role="img" aria-label={`Estimate ${est} t/ha, likely range ${low} to ${high}. Typical ${typical}, well-managed ${attainable} t/ha.`}>
        <div className="absolute top-5 h-4 w-full rounded-full bg-ground" />
        <div className="absolute top-5 h-4 rounded-full bg-maize/60" style={{ left: p(low), width: `calc(${p(high)} - ${p(low)})` }} />
        <div className="absolute top-3 h-8 w-1.5 -translate-x-1/2 rounded bg-ink" style={{ left: p(est) }} />
        <div className="absolute top-11 -translate-x-1/2 text-xs text-ink-soft" style={{ left: p(typical) }}>▲ typical</div>
        <div className="absolute top-11 -translate-x-1/2 text-xs text-ink-soft" style={{ left: p(attainable) }}>▲ well-managed</div>
      </div>
      <figcaption className="mt-4 text-sm text-ink-soft">Dark mark: estimate. Gold band: likely range. Markers: Kenyan reference yields.</figcaption>
    </figure>
  );
}

export default function Yield() {
  const [farmId, setFarmId] = useState("");
  const [farm, setFarm] = useState<Farm | undefined>();
  const [crop, setCrop] = useState<CropKey>("maize");
  const [fert, setFert] = useState("low");
  const [seed, setSeed] = useState(false);
  const [irr, setIrr] = useState(false);
  const [area, setArea] = useState("");
  const onFarm = useCallback((id: string, f?: Farm) => { setFarmId(id); setFarm(f); }, []);
  const { run, result: r, error, running } = useAction((b: object) => api<Result>("/yield/predict", { method: "POST", json: b }));
  const submit = (e: FormEvent) => {
    e.preventDefault();
    void run({ farm_id: farmId, crop, fertiliser: fert, improved_seed: seed, irrigated: irr, area_hectares: area ? Number(area) : null });
  };
  return (
    <>
      <PageHeader title="Yield predictor" intro="Estimates harvest per hectare from your soil, local climate and how you manage the crop." />
      <Panel>
        <form onSubmit={submit} className="space-y-4">
          <FarmCropPicker farmId={farmId} crop={crop} onFarm={onFarm} onCrop={setCrop} />
          <div className="grid gap-4 sm:grid-cols-2">
            <Select label="Fertiliser or manure use" value={fert} onChange={(e) => setFert(e.target.value)}>
              <option value="none">None</option>
              <option value="low">Some, below recommended rates</option>
              <option value="recommended">At recommended rates</option>
            </Select>
            <Field label="Area planted" unit="hectares" type="number" step="0.01" min="0.01" value={area} onChange={(e) => setArea(e.target.value)}
              placeholder={farm ? String(farm.area_hectares) : ""} hint="Leave blank to use the whole farm area" />
          </div>
          <div className="flex flex-wrap gap-6">
            <Checkbox label="Certified or improved seed" checked={seed} onChange={(e) => setSeed(e.target.checked)} />
            <Checkbox label="Irrigated" checked={irr} onChange={(e) => setIrr(e.target.checked)} />
          </div>
          <Button type="submit" busy={running} disabled={!farmId}>Estimate yield</Button>
        </form>
      </Panel>
      <div className="mt-6 space-y-6" aria-live="polite">
        <ErrorNotice error={error} />
        {r?.status === "insufficient_data" && <Notice tone="caution" title={r.message}><List items={r.missing_data} /></Notice>}
        {r?.status === "ok" && (
          <>
            <Panel>
              <p className="text-sm text-ink-soft">Estimated yield, {r.crop}</p>
              <p><span className="num text-5xl font-bold">{fmtNum(r.yield_t_per_ha, 2)}</span> <span className="text-lg">{r.unit}</span></p>
              <p className="mt-1">Likely range {r.range_t_per_ha[0]} to {r.range_t_per_ha[1]} t/ha.
                {r.total_production_t !== null && <> On {r.area_hectares} ha that's about <strong>{fmtNum(r.total_production_t, 1)} tonnes</strong> ({r.total_range_t[0]}–{r.total_range_t[1]} t).</>}
              </p>
              <RangeBar low={r.range_t_per_ha[0]} est={r.yield_t_per_ha} high={r.range_t_per_ha[1]} typical={r.reference_yields_t_per_ha.typical} attainable={r.reference_yields_t_per_ha.attainable} />
              {r.model.type === "rule_based_baseline" && (
                <div className="mt-4"><Notice tone="caution" title="Indicative estimate">This comes from a documented agronomic baseline, not a validated machine-learning model. Use it to compare options, not to plan sales.</Notice></div>
              )}
              <h3 className="mt-5 mb-2">What drives this estimate</h3>
              <List items={r.factors} />
              <Sources sources={r.data_sources} method={`${r.model.name} (${r.method_version})`} />
            </Panel>
            <Caveats warnings={r.warnings.filter((w: string) => !w.includes("baseline"))} missing={r.missing_data} limitations={r.limitations} />
          </>
        )}
      </div>
      <Disclaimer />
    </>
  );
}
