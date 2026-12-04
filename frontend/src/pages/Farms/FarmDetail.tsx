import { lazy, Suspense, useId, useState, type FormEvent } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Button, Checkbox, EmptyState, ErrorNotice, Field, LinkButton, Loading, Notice, PageHeader, Panel, Select, SourceTag } from "../../components/common/ui";
import { useApi } from "../../hooks/useApi";
import { api, downloadReport } from "../../services/api";
import { CROPS, TEXTURES, type Farm, type FarmCrop, type SoilRecord } from "../../types";
import { fmtDate, fmtNum, STAGE_LABEL } from "../../utils/format";

const MapPicker = lazy(() => import("../../components/forms/MapPicker"));
const WeatherPanel = lazy(() => import("../../components/charts/WeatherCharts").then((m) => ({ default: m.WeatherPanel })));

const today = () => new Date().toISOString().slice(0, 10);

function SoilForm({ farmId, onSaved }: { farmId: string; onSaved: () => void }) {
  const empty = { ph: "", nitrogen_g_per_kg: "", phosphorus_mg_per_kg: "", potassium_mg_per_kg: "", organic_carbon_g_per_kg: "", texture: "", source_type: "user_entered", source_name: "", recorded_at: today() };
  const [f, setF] = useState(empty);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const num = (v: string) => (v === "" ? null : Number(v));
    try {
      await api(`/farms/${farmId}/soil`, { method: "POST", json: { ...f, ph: num(f.ph), nitrogen_g_per_kg: num(f.nitrogen_g_per_kg),
        phosphorus_mg_per_kg: num(f.phosphorus_mg_per_kg), potassium_mg_per_kg: num(f.potassium_mg_per_kg),
        organic_carbon_g_per_kg: num(f.organic_carbon_g_per_kg), texture: f.texture || null, source_name: f.source_name || null } });
      setF(empty);
      onSaved();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit} className="space-y-4">
      <ErrorNotice error={error} />
      <p className="text-ink-soft">Fill in what you know. Leave the rest blank; AgroMind will not guess blank values as good ones.</p>
      <div className="grid gap-3 sm:grid-cols-3">
        <Field label="pH" type="number" step="0.1" min="2" max="11" value={f.ph} onChange={set("ph")} />
        <Field label="Total nitrogen" unit="g/kg" type="number" step="0.01" min="0" value={f.nitrogen_g_per_kg} onChange={set("nitrogen_g_per_kg")} hint="0.1% = 1 g/kg" />
        <Field label="Phosphorus (Olsen)" unit="mg/kg" type="number" step="0.1" min="0" value={f.phosphorus_mg_per_kg} onChange={set("phosphorus_mg_per_kg")} />
        <Field label="Potassium" unit="mg/kg" type="number" step="1" min="0" value={f.potassium_mg_per_kg} onChange={set("potassium_mg_per_kg")} hint="1 cmol/kg ≈ 391 mg/kg" />
        <Field label="Organic carbon" unit="g/kg" type="number" step="0.1" min="0" value={f.organic_carbon_g_per_kg} onChange={set("organic_carbon_g_per_kg")} hint="1% = 10 g/kg" />
        <Select label="Texture" value={f.texture} onChange={set("texture")}>
          <option value="">Not known</option>
          {TEXTURES.map((t) => <option key={t} value={t}>{t[0].toUpperCase() + t.slice(1)}</option>)}
        </Select>
        <Select label="Where do these values come from?" value={f.source_type} onChange={set("source_type")}>
          <option value="laboratory">Laboratory soil test</option>
          <option value="user_entered">My own estimate or test kit</option>
        </Select>
        <Field label="Lab or source name" value={f.source_name} onChange={set("source_name")} hint="Optional" />
        <Field label="Date measured" type="date" max={today()} required value={f.recorded_at} onChange={set("recorded_at")} />
      </div>
      <Button type="submit" busy={busy}>Save soil record</Button>
    </form>
  );
}

function CropForm({ farmId, onSaved }: { farmId: string; onSaved: () => void }) {
  const [f, setF] = useState({ crop_name: "", planting_date: "", growth_stage: "planned", irrigated: false });
  const listId = useId();
  const typed = f.crop_name.trim().toLowerCase();
  const known = CROPS.some((c) => c.name.toLowerCase() === typed || c.key === typed);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api(`/farms/${farmId}/crops`, { method: "POST", json: { ...f, planting_date: f.planting_date || null } });
      onSaved();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit} className="space-y-4">
      <ErrorNotice error={error} />
      <div className="grid gap-3 sm:grid-cols-3">
        <div>
          <Field label="Crop" required value={f.crop_name} list={listId} autoComplete="off" maxLength={40} placeholder="e.g. Maize, Cassava, Sukuma wiki"
            onChange={(e) => setF({ ...f, crop_name: e.target.value })}
            hint={typed.length < 2 || known ? "Type any crop, or pick a suggestion" : "Will be recorded. Advice covers maize, beans, tomatoes and potatoes."} />
          <datalist id={listId}>{CROPS.map((c) => <option key={c.key} value={c.name} />)}</datalist>
        </div>
        <Field label="Planting date" type="date" value={f.planting_date} onChange={(e) => setF({ ...f, planting_date: e.target.value })} hint="Leave blank if not planted yet" />
        <Select label="Growth stage" value={f.growth_stage} onChange={(e) => setF({ ...f, growth_stage: e.target.value })}>
          {Object.entries(STAGE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </Select>
      </div>
      <Checkbox label="This crop is irrigated" checked={f.irrigated} onChange={(e) => setF({ ...f, irrigated: e.target.checked })} />
      <Button type="submit" busy={busy}>Add crop</Button>
    </form>
  );
}

export default function FarmDetail() {
  const { farmId = "" } = useParams();
  const nav = useNavigate();
  const farm = useApi<Farm>(`/farms/${farmId}`);
  const soil = useApi<SoilRecord[]>(`/farms/${farmId}/soil`);
  const crops = useApi<FarmCrop[]>(`/farms/${farmId}/crops`);
  const [showSoil, setShowSoil] = useState(false);
  const [showCrop, setShowCrop] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [reportBusy, setReportBusy] = useState(false);

  if (farm.loading) return <Loading label="Loading farm" />;
  if (farm.error || !farm.data) return <ErrorNotice error={farm.error ?? "Farm not found"} />;
  const f = farm.data;

  async function archive() {
    if (!confirm(`Archive ${f.farm_name}? Its history is kept, and you can restore it later.`)) return;
    await api(`/farms/${f.id}`, { method: "DELETE" });
    nav("/farms");
  }
  async function updateStage(c: FarmCrop, stage: string) {
    await api(`/farms/${f.id}/crops/${c.id}`, { method: "PUT", json: stage === "harvested" ? { growth_stage: stage, active: false } : { growth_stage: stage } });
    crops.reload();
  }
  async function report() {
    setReportBusy(true);
    try { await downloadReport(f.id, f.farm_name); } catch (e) { setMsg((e as Error).message); } finally { setReportBusy(false); }
  }

  return (
    <>
      <PageHeader
        title={f.farm_name}
        intro={<>{f.area_hectares} ha{f.county ? ` in ${f.county}` : ""}. {f.irrigation_method === "none" ? "Rain-fed." : `Irrigated (${f.irrigation_method}).`}</>}
        action={
          <div className="flex flex-wrap gap-2">
            <LinkButton to={`/intelligence?farm=${f.id}`}>Analyse this farm</LinkButton>
            <Button variant="secondary" busy={reportBusy} onClick={report}>Download report</Button>
            <LinkButton to={`/farms/${f.id}/edit`} variant="secondary">Edit</LinkButton>
          </div>
        }
      />
      {msg && <div className="mb-4"><ErrorNotice error={msg} /></div>}
      {f.archived && <div className="mb-4"><Notice tone="caution" title="This farm is archived." /></div>}

      <div className="grid gap-6 lg:grid-cols-[1.3fr_1fr]">
        <Panel title="Crops" action={<Button variant="secondary" onClick={() => setShowCrop((s) => !s)} aria-expanded={showCrop}>{showCrop ? "Close" : "Add crop"}</Button>}>
          {showCrop && <div className="mb-5 rounded-panel bg-ground p-4"><CropForm farmId={f.id} onSaved={() => { setShowCrop(false); crops.reload(); farm.reload(); }} /></div>}
          {crops.data?.length === 0 && <EmptyState title="No crops on this farm">Add what you grow or plan to grow; irrigation and integrated advice use the planting date.</EmptyState>}
          <ul className="divide-y divide-line">
            {crops.data?.map((c) => (
              <li key={c.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="flex flex-wrap items-center gap-2 font-bold">
                    <span>{c.crop_name}{c.irrigated && <span className="font-normal text-water"> (irrigated)</span>}</span>
                    {c.supported === false && <span title="Saved on the farm. AgroMind's advice covers maize, beans, tomatoes and potatoes." className="rounded-full bg-ground px-2 py-0.5 text-xs font-bold text-ink-soft">Records only</span>}
                  </p>
                  <p className="text-sm text-ink-soft">{c.planting_date ? `Planted ${fmtDate(c.planting_date)}` : "Not planted yet"}</p>
                </div>
                <label className="text-sm">
                  <span className="sr-only">Growth stage for {c.crop_name}</span>
                  <select value={c.growth_stage} onChange={(e) => updateStage(c, e.target.value)} className="ui-select min-h-11 rounded-ctl border border-line bg-panel py-2 pr-10 pl-3 hover:border-ink-soft/50">
                    {Object.entries(STAGE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                  </select>
                </label>
              </li>
            ))}
          </ul>
        </Panel>

        <Panel title="Location">
          <Suspense fallback={<Loading label="Loading map" />}>
            <MapPicker lat={f.latitude} lon={f.longitude} readOnly />
          </Suspense>
          <p className="mt-2 text-sm text-ink-soft">{f.latitude.toFixed(5)}, {f.longitude.toFixed(5)} (WGS84)</p>
        </Panel>

        <Panel className="lg:col-span-2" title="Soil records" action={<Button variant="secondary" onClick={() => setShowSoil((s) => !s)} aria-expanded={showSoil}>{showSoil ? "Close" : "Add soil record"}</Button>}>
          {showSoil && <div className="mb-5 rounded-panel bg-ground p-4"><SoilForm farmId={f.id} onSaved={() => { setShowSoil(false); soil.reload(); }} /></div>}
          {soil.data?.length === 0 && !showSoil && (
            <EmptyState icon="soil" title="No soil records yet">Without a soil test, AgroMind uses map estimates (SoilGrids), which are less reliable than a test of your own field.</EmptyState>
          )}
          {!!soil.data?.length && (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] text-left">
                <caption className="sr-only">Soil measurements, newest first</caption>
                <thead className="border-b border-line text-sm text-ink-soft">
                  <tr><th className="py-2 pr-3">Date</th><th className="pr-3">pH</th><th className="pr-3">N (g/kg)</th><th className="pr-3">P (mg/kg)</th><th className="pr-3">K (mg/kg)</th><th className="pr-3">OC (g/kg)</th><th className="pr-3">Texture</th><th>Source</th></tr>
                </thead>
                <tbody className="num">
                  {soil.data.map((s) => (
                    <tr key={s.id} className="border-b border-line/60 last:border-0">
                      <td className="py-2 pr-3 font-sans">{fmtDate(s.recorded_at)}</td>
                      <td className="pr-3">{fmtNum(s.ph)}</td><td className="pr-3">{fmtNum(s.nitrogen_g_per_kg, 2)}</td>
                      <td className="pr-3">{fmtNum(s.phosphorus_mg_per_kg)}</td><td className="pr-3">{fmtNum(s.potassium_mg_per_kg, 0)}</td>
                      <td className="pr-3">{fmtNum(s.organic_carbon_g_per_kg)}</td><td className="pr-3 font-sans">{s.texture ?? "—"}</td>
                      <td className="font-sans"><SourceTag type={s.source_type} title={s.source_name ?? undefined} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>

        <Panel className="lg:col-span-2" title="Weather">
          <Suspense fallback={<Loading label="Loading charts" />}><WeatherPanel farmId={f.id} /></Suspense>
        </Panel>
      </div>
      {!f.archived && <div className="mt-8"><Button variant="danger" onClick={archive}>Archive farm</Button></div>}
    </>
  );
}
