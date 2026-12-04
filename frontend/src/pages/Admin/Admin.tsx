import { ErrorNotice, Loading, PageHeader, Panel } from "../../components/common/ui";
import { useApi } from "../../hooks/useApi";
import { api } from "../../services/api";
import type { Result } from "../../types";
import { fmtDateTime } from "../../utils/format";

export default function Admin() {
  const models = useApi<Result>("/admin/models");
  const health = useApi<Result>("/admin/health");
  const crops = useApi<Result[]>("/crops?include_disabled=true");

  async function toggle(key: string, enabled: boolean) {
    await api(`/crops/${key}`, { method: "PUT", json: { enabled } });
    crops.reload();
  }
  return (
    <>
      <PageHeader title="Administration" intro="Model status, service health and the crop catalogue." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Trained models">
          <ErrorNotice error={models.error} />
          {models.loading && <Loading />}
          <ul className="divide-y divide-line">
            {models.data?.trained_models.map((m: Result) => (
              <li key={m.module} className="py-2">
                <p className="font-bold">{m.module}: {m.available ? `${m.model_name} ${m.version}` : "Not deployed"}</p>
                {!m.available && <p className="text-sm text-ink-soft">{m.reason}</p>}
                {m.metrics && <p className="text-sm text-ink-soft">{Object.entries(m.metrics).map(([k, v]) => `${k}: ${typeof v === "number" ? v.toFixed(3) : v}`).join(", ")}</p>}
              </li>
            ))}
          </ul>
          <h3 className="mt-4 mb-1">Rule-based methods</h3>
          <ul className="text-sm">{models.data?.rule_based_methods.map((m: Result) => <li key={m.module}>{m.module}: <code>{m.version}</code></li>)}</ul>
        </Panel>
        <Panel title="Service health (7 days)">
          <ErrorNotice error={health.error} />
          {health.data && (
            <>
              <p>{health.data.counts.users} users, {health.data.counts.farms} farms, {health.data.counts.predictions} analyses.</p>
              <h3 className="mt-3 mb-1">External data errors</h3>
              {Object.keys(health.data.external_errors_7d).length === 0 ? <p className="text-ink-soft">None recorded.</p> : (
                <ul>{Object.entries(health.data.external_errors_7d).map(([k, v]) => <li key={k}>{k}: {String(v)}</li>)}</ul>
              )}
              <ul className="mt-2 max-h-48 overflow-y-auto text-sm text-ink-soft">
                {health.data.recent_events.map((e: Result) => <li key={e.id}>{fmtDateTime(e.created_at)}: {e.source} ({e.detail})</li>)}
              </ul>
            </>
          )}
        </Panel>
        <Panel title="Crop catalogue" className="lg:col-span-2">
          <p className="mb-3 text-ink-soft">Disable a crop to hide it from farmers until data and models for it are validated.</p>
          <ul className="divide-y divide-line">
            {crops.data?.map((c) => (
              <li key={c.key} className="flex items-center justify-between gap-3 py-2">
                <span><strong>{c.crop_name}</strong> <em className="text-ink-soft">{c.scientific_name}</em>, {c.enabled ? "enabled" : "disabled"}</span>
                <button className="min-h-11 rounded-ctl border border-line px-3 font-bold" onClick={() => toggle(c.key, !c.enabled)}>{c.enabled ? "Disable" : "Enable"}</button>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </>
  );
}
