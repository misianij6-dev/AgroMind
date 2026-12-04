import { useCallback, useState, type FormEvent } from "react";
import { Bar, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Button, Caveats, Disclaimer, ErrorNotice, Field, List, Notice, PageHeader, Panel, Select, Sources } from "../../components/common/ui";
import { FarmCropPicker } from "../../components/forms/FarmCropPicker";
import { useAction } from "../../hooks/useApi";
import { api } from "../../services/api";
import { TEXTURES, type CropKey, type Farm, type Result } from "../../types";
import { fmtDate, fmtNum, STAGE_LABEL } from "../../utils/format";

export default function Irrigation() {
  const [farmId, setFarmId] = useState("");
  const [farm, setFarm] = useState<Farm | undefined>();
  const [crop, setCrop] = useState<CropKey>("maize");
  const [f, setF] = useState({ planting_date: "", growth_stage: "", soil_texture: "", soil_moisture_percent: "", irrigation_method: "" });
  const onFarm = useCallback((id: string, fm?: Farm) => { setFarmId(id); setFarm(fm); }, []);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const { run, result: r, error, running } = useAction((body: object) => api<Result>("/irrigation/recommend", { method: "POST", json: body }));

  const submit = (e: FormEvent) => {
    e.preventDefault();
    void run({ farm_id: farmId, crop, planting_date: f.planting_date || null, growth_stage: f.growth_stage || null,
      soil_texture: f.soil_texture || null, soil_moisture_percent: f.soil_moisture_percent === "" ? null : Number(f.soil_moisture_percent),
      irrigation_method: f.irrigation_method || null });
  };

  return (
    <>
      <PageHeader title="Irrigation advisor" intro="Works out this week's crop water use from the forecast (FAO-56 method), subtracts useful rain, and tells you how much to apply." />
      <Panel>
        <form onSubmit={submit} className="space-y-4">
          <FarmCropPicker farmId={farmId} crop={crop} onFarm={onFarm} onCrop={setCrop} />
          <p className="text-ink-soft">If you leave the planting date and stage blank, we use what's recorded for this crop on the farm.</p>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <Field label="Planting date" type="date" max={new Date().toISOString().slice(0, 10)} value={f.planting_date} onChange={set("planting_date")} />
            <Select label="Growth stage" value={f.growth_stage} onChange={set("growth_stage")} hint="Used if no planting date">
              <option value="">Use farm record</option>
              {["initial", "development", "mid", "late"].map((k) => <option key={k} value={k}>{STAGE_LABEL[k]}</option>)}
            </Select>
            <Select label="Soil texture" value={f.soil_texture} onChange={set("soil_texture")}>
              <option value="">Use farm soil record</option>
              {TEXTURES.map((t) => <option key={t} value={t}>{t}</option>)}
            </Select>
            <Field label="Soil moisture now" unit="% of field capacity" type="number" min="0" max="100" value={f.soil_moisture_percent} onChange={set("soil_moisture_percent")}
              hint="Optional. From a sensor, or 100 = soil fully wet after heavy rain." />
            <Select label="Irrigation method" value={f.irrigation_method} onChange={set("irrigation_method")}>
              <option value="">{farm && farm.irrigation_method !== "none" ? `Farm setting (${farm.irrigation_method})` : "Not known"}</option>
              <option value="surface">Furrow or basin</option><option value="sprinkler">Sprinkler</option><option value="drip">Drip</option>
            </Select>
          </div>
          <Button type="submit" busy={running} disabled={!farmId}>Calculate water needs</Button>
        </form>
      </Panel>

      <div className="mt-6 space-y-6" aria-live="polite">
        <ErrorNotice error={error} />
        {r && r.status === "not_applicable" && <Notice title={r.message} />}
        {r?.status === "ok" && (
          <>
            <section className={`rounded-panel border p-5 ${r.action === "irrigate" ? "border-water/50 bg-water-pale" : "border-leaf/40 bg-leaf-pale"}`}>
              <p className="text-sm text-ink-soft">{fmtDate(r.period.start)} to {fmtDate(r.period.end)}</p>
              <h2 className="mt-1">{r.action === "irrigate" ? "Irrigation needed" : "No irrigation needed"}</h2>
              <p className="mt-1 max-w-2xl">{r.headline}</p>
              <dl className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
                <div><dt className="text-sm text-ink-soft">Apply (gross)</dt><dd className="num text-3xl font-bold text-water">{fmtNum(r.gross_irrigation_mm)} <span className="text-base">mm</span></dd></div>
                <div><dt className="text-sm text-ink-soft">Per hectare</dt><dd className="num text-2xl font-bold">{fmtNum(r.litres_per_hectare, 0)} <span className="text-base">L</span></dd></div>
                <div><dt className="text-sm text-ink-soft">Whole field ({r.area_hectares} ha)</dt><dd className="num text-2xl font-bold">{r.total_litres !== null ? fmtNum(r.total_litres / 1000, 1) : "—"} <span className="text-base">m³</span></dd></div>
                <div><dt className="text-sm text-ink-soft">Crop water use</dt><dd className="num text-2xl font-bold">{fmtNum(r.etc_mm)} <span className="text-base">mm</span></dd></div>
              </dl>
              <p className="mt-3 text-sm text-ink-soft">{r.unit_note}</p>
            </section>

            {r.schedule.length > 0 && (
              <Panel title="Suggested schedule">
                <ol className="space-y-2">
                  {r.schedule.map((s: Result, i: number) => (
                    <li key={i} className="flex flex-wrap justify-between gap-2 rounded-ctl border border-line px-3 py-2">
                      <span className="font-bold">{fmtDate(s.date)}</span>
                      <span><span className="num">{s.gross_mm}</span> mm ({fmtNum(s.litres_per_hectare, 0)} L/ha)</span>
                    </li>
                  ))}
                </ol>
                <p className="mt-2 text-sm text-ink-soft">Check the forecast again before each application; skip it if heavy rain falls.</p>
              </Panel>
            )}

            <Panel title="Daily water balance">
              <p className="mb-2 text-sm text-ink-soft">Bars: crop water use and useful rain each day (mm). Line: daily surplus (+) or deficit (−).</p>
              <div className="h-64">
                <ResponsiveContainer>
                  <ComposedChart data={r.daily.map((d: Result) => ({ ...d, day: new Date(d.date).toLocaleDateString(undefined, { weekday: "short", day: "numeric" }) }))}>
                    <CartesianGrid stroke="#d5ded3" vertical={false} />
                    <XAxis dataKey="day" tick={{ fontSize: 12, fill: "#4a5d4f" }} />
                    <YAxis tick={{ fontSize: 12, fill: "#4a5d4f" }} unit=" mm" width={52} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="etc_mm" name="Crop water use" fill="#8a5a00" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="effective_rain_mm" name="Useful rain" fill="#2c6e91" radius={[3, 3, 0, 0]} />
                    <Line dataKey="balance_mm" name="Balance" stroke="#17301f" strokeWidth={2} />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
              <h3 className="mt-4 mb-2">Why</h3>
              <List items={r.factors} />
              {r.recent_observed && (
                <p className="mt-3 text-sm text-ink-soft">
                  Last {r.recent_observed.days} observed days: {r.recent_observed.rain_mm} mm rain against about {r.recent_observed.etc_mm} mm crop use
                  ({r.recent_observed.et0_method}, up to {r.recent_observed.latest_date}).
                </p>
              )}
            </Panel>
            <Caveats warnings={r.warnings} missing={r.missing_data} limitations={r.limitations} />
            <Sources sources={r.data_sources} method={r.method_version} />
          </>
        )}
      </div>
      <Disclaimer />
    </>
  );
}
