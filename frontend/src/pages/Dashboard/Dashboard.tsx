import { Link } from "react-router-dom";
import { EmptyState, ErrorNotice, LinkButton, Loading, Notice, Panel } from "../../components/common/ui";
import { Icon, type IconName } from "../../components/layout/icons";
import { useAuth } from "../../context/AuthContext";
import { useApi } from "../../hooks/useApi";
import type { FarmCrop, PredictionItem, Result } from "../../types";
import { fmtDate, fmtDateTime, MODULE_LABEL, STAGE_LABEL } from "../../utils/format";

const MODULES: { to: string; name: string; what: string; icon: IconName }[] = [
  { to: "/planting", name: "Planting advisor", what: "When to plant, from ten years of local rain", icon: "planting" },
  { to: "/soil-weather", name: "Soil & weather", what: "How well your soil and climate suit a crop", icon: "soil" },
  { to: "/irrigation", name: "Irrigation advisor", what: "How much water to apply this week", icon: "irrigation" },
  { to: "/yield", name: "Yield predictor", what: "Expected harvest per hectare", icon: "yield" },
  { to: "/disease", name: "Crop disease", what: "Check a leaf photo for common diseases", icon: "disease" },
  { to: "/reports", name: "Reports & history", what: "Every past result, with its inputs and method", icon: "reports" },
];

interface Dash {
  user: { name: string };
  farm_count: number;
  total_area_ha: number;
  primary_farm: Result | null;
  active_crops: FarmCrop[];
  recent_predictions: PredictionItem[];
  recent_reports: PredictionItem[];
  alerts: { level: string; message: string; farm_id: string }[];
}

function WeatherSummary({ farmId, name }: { farmId: string; name: string }) {
  const { data, loading, error } = useApi<Result>(`/weather/${farmId}`);
  if (loading) return <Loading label="Fetching weather" />;
  if (error) return <p className="text-ink-soft">Weather is unavailable right now. {error}</p>;
  const fc = data?.forecast?.days ?? [];
  if (!fc.length) return <p className="text-ink-soft">No forecast available for {name}.</p>;
  const rain = fc.reduce((s: number, d: Result) => s + (d.rain_mm ?? 0), 0);
  const hi = Math.max(...fc.map((d: Result) => d.t_max_c ?? -99));
  const lo = Math.min(...fc.map((d: Result) => d.t_min_c ?? 99));
  return (
    <div>
      <p className="text-ink-soft">Next 7 days at {name}</p>
      <div className="mt-2 flex flex-wrap gap-x-8 gap-y-2">
        <p><span className="num text-3xl font-bold text-water">{rain.toFixed(0)}</span> <span className="text-ink-soft">mm rain</span></p>
        <p><span className="num text-3xl font-bold">{lo.toFixed(0)}–{hi.toFixed(0)}</span> <span className="text-ink-soft">°C</span></p>
      </div>
      <ol className="mt-3 grid grid-cols-7 gap-1 text-center text-xs" aria-label="Daily rain forecast">
        {fc.map((d: Result) => (
          <li key={d.date} className="flex flex-col items-center gap-1">
            <span className="flex h-12 w-full items-end justify-center rounded bg-water-pale">
              <span className="w-3/5 rounded-t bg-water" style={{ height: `${Math.min(100, ((d.rain_mm ?? 0) / 20) * 100)}%` }} />
            </span>
            <span>{new Date(d.date).toLocaleDateString(undefined, { weekday: "narrow" })}</span>
            <span className="num">{(d.rain_mm ?? 0).toFixed(0)}</span>
          </li>
        ))}
      </ol>
      <p className="mt-2 text-xs text-ink-soft">Forecast from {data?.forecast?.source}. Forecasts are not observations.</p>
    </div>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const { data, error, loading, reload } = useApi<Dash>("/dashboard");
  const hour = new Date().getHours();
  const greet = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";

  return (
    <>
      <header className="mb-8">
        <h1>{greet}, {user?.name.split(" ")[0]}</h1>
        {data && data.farm_count > 0 && (
          <p className="mt-2 text-ink-soft">
            {data.farm_count} farm{data.farm_count > 1 ? "s" : ""}, {data.total_area_ha} ha in total, {data.active_crops.length} active crop{data.active_crops.length === 1 ? "" : "s"}.
          </p>
        )}
      </header>
      <ErrorNotice error={error} onRetry={reload} />
      {loading && <Loading label="Loading your dashboard" />}
      {data && data.farm_count === 0 && (
        <EmptyState icon="farms" title="Start by adding your farm" action={<LinkButton to="/farms/new">Add a farm</LinkButton>}>
          AgroMind needs your farm's location and size to look up rainfall, temperature and soil for you.
        </EmptyState>
      )}
      {data && data.farm_count > 0 && (
        <div className="grid gap-6 lg:grid-cols-3">
          <Panel className="lg:col-span-2" title="Weather">
            {data.primary_farm && <WeatherSummary farmId={data.primary_farm.id} name={data.primary_farm.farm_name} />}
          </Panel>

          <Panel title="Needs attention">
            {data.alerts.length === 0 ? <p className="text-ink-soft">Nothing missing. Your farm records are complete.</p> : (
              <ul className="space-y-2">
                {data.alerts.map((a) => (
                  <li key={a.message}>
                    <Link to={`/farms/${a.farm_id}`} className="block rounded-ctl border border-line px-3 py-2 hover:bg-leaf-pale">
                      <span className="sr-only">{a.level === "warning" ? "Warning: " : "Note: "}</span>{a.message}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Panel>

          <section className="lg:col-span-3" aria-labelledby="tools-h">
            <h2 id="tools-h" className="mb-3">Analyse</h2>
            <div className="grid gap-px overflow-hidden rounded-panel border border-line bg-line sm:grid-cols-2 lg:grid-cols-3">
              <Link to="/intelligence" className="tool-tile flex flex-col bg-leaf-deep p-6 text-white hover:bg-leaf sm:row-span-2 lg:row-span-3">
                <span aria-hidden className="mb-4 flex size-11 items-center justify-center rounded-panel bg-white/10 text-maize"><Icon name="intelligence" className="size-6" /></span>
                <span className="block font-display text-2xl font-extrabold" style={{ fontStretch: "85%" }}>Intelligence Centre</span>
                <span className="mt-2 block text-white/85">Combines soil, weather, planting time, water and yield into one explained score, and compares crops for your farm.</span>
                <span className="mt-auto flex items-center gap-1.5 pt-5 font-bold text-maize">Open <span aria-hidden className="tool-arrow">→</span></span>
              </Link>
              {MODULES.map((m) => (
                <Link key={m.to} to={m.to} className="tool-tile flex gap-4 bg-panel p-5 hover:bg-leaf-pale">
                  <span aria-hidden className="page-icon flex size-10 shrink-0 items-center justify-center rounded-ctl"><Icon name={m.icon} className="size-5" /></span>
                  <span className="min-w-0 flex-1">
                    <span className="flex items-center justify-between gap-2 text-lg font-bold">{m.name}<span aria-hidden className="tool-arrow text-leaf">→</span></span>
                    <span className="text-ink-soft">{m.what}</span>
                  </span>
                </Link>
              ))}
            </div>
          </section>

          <Panel title="Active crops">
            {data.active_crops.length === 0 ? <p className="text-ink-soft">No crops registered. Add them from a farm's page.</p> : (
              <ul className="divide-y divide-line">
                {data.active_crops.map((c) => (
                  <li key={c.id} className="py-2">
                    <p className="font-bold">{c.crop_name} <span className="font-normal text-ink-soft">at {c.farm_name}</span></p>
                    <p className="text-sm text-ink-soft">{STAGE_LABEL[c.growth_stage]}{c.planting_date ? `, planted ${fmtDate(c.planting_date)}` : ""}</p>
                  </li>
                ))}
              </ul>
            )}
          </Panel>

          <Panel title="Recent results" action={<Link to="/reports" className="font-bold text-leaf-deep underline underline-offset-2">All history</Link>}>
            {data.recent_predictions.length === 0 ? <p className="text-ink-soft">No analyses yet. Try the Planting advisor first.</p> : (
              <ul className="divide-y divide-line">
                {data.recent_predictions.map((p) => (
                  <li key={p.id} className="py-2">
                    <p className="text-sm text-ink-soft">{MODULE_LABEL[p.module]}{p.crop_key ? `, ${p.crop_key}` : ""}</p>
                    <p>{p.summary}</p>
                  </li>
                ))}
              </ul>
            )}
          </Panel>

          <Panel title="Integrated reports">
            {data.recent_reports.length === 0 ? (
              <p className="text-ink-soft">Run the Intelligence Centre to get a combined farm report.</p>
            ) : (
              <ul className="divide-y divide-line">
                {data.recent_reports.map((p) => (
                  <li key={p.id} className="py-2">
                    <p className="font-bold">{p.farm_name}, {p.crop_key}</p>
                    <p>{p.summary}</p>
                    <p className="text-sm text-ink-soft">{fmtDateTime(p.created_at)}</p>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        </div>
      )}
      {data && data.farm_count > 0 && <div className="mt-6"><Notice>AgroMind gives decision support. Check important decisions with your extension officer.</Notice></div>}
    </>
  );
}
