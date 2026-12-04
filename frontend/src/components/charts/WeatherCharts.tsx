import { Bar, BarChart, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useApi } from "../../hooks/useApi";
import type { Result } from "../../types";
import { ErrorNotice, Loading, Notice, SourceTag } from "../common/ui";

const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const axis = { fontSize: 12, fill: "#4a5d4f" };

export function WeatherPanel({ farmId }: { farmId: string }) {
  const { data, error, loading, reload } = useApi<Result>(`/weather/${farmId}`);
  if (loading) return <Loading label="Fetching weather for this farm" />;
  if (error) return <ErrorNotice error={error} onRetry={reload} />;
  if (!data) return null;
  const fc = data.forecast?.days ?? [];
  const obs = data.observed?.days ?? [];
  const obsRain = obs.reduce((s: number, d: Result) => s + (d.rain_mm ?? 0), 0);
  const fcRain = fc.reduce((s: number, d: Result) => s + (d.rain_mm ?? 0), 0);
  return (
    <div className="space-y-6">
      {data.errors?.length > 0 && <Notice tone="caution" title="Some weather data is unavailable">{data.errors.join(" ")}</Notice>}

      {fc.length > 0 && (
        <section aria-labelledby="fc-h">
          <div className="flex flex-wrap items-center gap-2">
            <h3 id="fc-h">Next 7 days</h3> <SourceTag type="forecast" title={data.forecast.source} />
          </div>
          <p className="text-sm text-ink-soft">{fcRain.toFixed(0)} mm of rain forecast in total. Bars show daily rain; the line shows the day's high temperature.</p>
          <div className="mt-2 h-56">
            <ResponsiveContainer>
              <ComposedChart data={fc.map((d: Result) => ({ ...d, day: new Date(d.date).toLocaleDateString(undefined, { weekday: "short" }) }))}>
                <CartesianGrid stroke="#d5ded3" vertical={false} />
                <XAxis dataKey="day" tick={axis} />
                <YAxis yAxisId="r" tick={axis} unit=" mm" width={52} />
                <YAxis yAxisId="t" orientation="right" tick={axis} unit="°C" width={44} />
                <Tooltip />
                <Legend />
                <Bar yAxisId="r" dataKey="rain_mm" name="Rain (mm)" fill="#2c6e91" radius={[3, 3, 0, 0]} />
                <Line yAxisId="t" dataKey="t_max_c" name="High (°C)" stroke="#8a5a00" strokeWidth={2} dot />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      {obs.length > 0 && (
        <section aria-labelledby="obs-h">
          <div className="flex flex-wrap items-center gap-2">
            <h3 id="obs-h">Last {obs.length} days</h3> <SourceTag type="observed" title={data.observed.source} />
          </div>
          <p className="text-sm text-ink-soft">
            {obsRain.toFixed(0)} mm of rain recorded. Satellite-based data, latest day {data.observed.latest_date}
            {data.observed.lag_days ? ` (${data.observed.lag_days} days ago)` : ""}.
          </p>
          <div className="mt-2 h-44">
            <ResponsiveContainer>
              <BarChart data={obs.map((d: Result) => ({ ...d, day: d.date.slice(5) }))}>
                <CartesianGrid stroke="#d5ded3" vertical={false} />
                <XAxis dataKey="day" tick={axis} interval={4} />
                <YAxis tick={axis} unit=" mm" width={52} />
                <Tooltip />
                <Bar dataKey="rain_mm" name="Rain (mm)" fill="#2c6e91" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      {data.climatology?.length > 0 && (
        <section aria-labelledby="cl-h">
          <div className="flex flex-wrap items-center gap-2">
            <h3 id="cl-h">Typical year</h3> <SourceTag type="observed" title={data.monthly?.source} />
          </div>
          <p className="text-sm text-ink-soft">Average monthly rain and temperature, {data.monthly?.start_year}–{data.monthly?.end_year}. Use it to see when the rainy seasons usually come.</p>
          <div className="mt-2 h-56">
            <ResponsiveContainer>
              <ComposedChart data={data.climatology.map((c: Result) => ({ ...c, m: MON[c.month - 1] }))}>
                <CartesianGrid stroke="#d5ded3" vertical={false} />
                <XAxis dataKey="m" tick={axis} />
                <YAxis yAxisId="r" tick={axis} unit=" mm" width={52} />
                <YAxis yAxisId="t" orientation="right" tick={axis} unit="°C" width={44} />
                <Tooltip />
                <Legend />
                <Bar yAxisId="r" dataKey="rain_mm" name="Avg rain (mm/month)" fill="#6f9bb3" radius={[3, 3, 0, 0]} />
                <Line yAxisId="t" dataKey="t_mean_c" name="Avg temp (°C)" stroke="#8a5a00" strokeWidth={2} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}
    </div>
  );
}
