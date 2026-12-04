import { useEffect, useState } from "react";
import { Button, EmptyState, ErrorNotice, Loading, Notice, PageHeader, Panel } from "../../components/common/ui";
import { useAuth } from "../../context/AuthContext";
import { useApi } from "../../hooks/useApi";
import { api } from "../../services/api";
import type { AdminUser, AuditEvent, Result, Role } from "../../types";
import { fmtDateTime } from "../../utils/format";
import { can, ROLE_LABEL } from "../../utils/permissions";

const ROLES: Role[] = ["farmer", "staff", "admin"];
const ROLE_HELP: Record<Role, string> = {
  farmer: "Their own farms and advice",
  staff: "Plus read-only administration",
  admin: "Everything, including managing users",
};
const ACTION_LABEL: Record<string, string> = {
  "user.role_changed": "Role changed",
  "user.deactivated": "Account deactivated",
  "user.activated": "Account reactivated",
  "user.sessions_ended": "Signed out everywhere",
  "login.locked": "Sign-in locked after failed attempts",
};

function useDebounced<T>(value: T, ms = 300) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

function RoleBadge({ role }: { role: Role }) {
  const cls = role === "admin" ? "bg-leaf-deep text-white" : role === "staff" ? "bg-water-pale text-water" : "bg-ground text-ink-soft";
  return <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-bold whitespace-nowrap ${cls}`}>{ROLE_LABEL[role]}</span>;
}

function UsersPanel() {
  const { user: me } = useAuth();
  const manage = can(me?.role, "users.manage");
  const [q, setQ] = useState("");
  const [role, setRole] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const dq = useDebounced(q);
  const params = new URLSearchParams({ page: String(page), page_size: "20", ...(dq && { q: dq }), ...(role && { role }), ...(status && { status }) });
  const list = useApi<{ items: AdminUser[]; total: number; page: number; page_size: number }>(`/admin/users?${params}`);
  const [busy, setBusy] = useState<string | null>(null);
  const [note, setNote] = useState<{ ok?: string; err?: string }>({});
  useEffect(() => setPage(1), [dq, role, status]);

  async function act(u: AdminUser, label: string, run: () => Promise<unknown>, confirmText?: string) {
    if (confirmText && !confirm(confirmText)) return;
    setBusy(u.id);
    setNote({});
    try {
      await run();
      setNote({ ok: label });
      list.reload();
    } catch (e) {
      setNote({ err: (e as Error).message });
    } finally {
      setBusy(null);
    }
  }
  const patch = (u: AdminUser, body: object) => api(`/admin/users/${u.id}`, { method: "PATCH", json: body });
  const pages = list.data ? Math.max(1, Math.ceil(list.data.total / list.data.page_size)) : 1;

  return (
    <Panel title="Users" className="lg:col-span-2" action={list.data && <span className="text-sm text-ink-soft"><span className="num font-bold text-ink">{list.data.total}</span> account{list.data.total === 1 ? "" : "s"}</span>}>
      {!manage && <div className="mb-4"><Notice title="Read-only">Support staff can view accounts. Only administrators can change them.</Notice></div>}
      <div className="mb-4 grid gap-3 sm:grid-cols-[1fr_auto_auto]">
        <label className="block">
          <span className="sr-only">Search users</span>
          <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search by name or email"
            className="min-h-11 w-full rounded-ctl border border-line bg-panel px-3 hover:border-ink-soft/50" />
        </label>
        <label>
          <span className="sr-only">Filter by role</span>
          <select value={role} onChange={(e) => setRole(e.target.value)} className="ui-select min-h-11 w-full rounded-ctl border border-line bg-panel py-2 pr-10 pl-3">
            <option value="">All roles</option>
            {ROLES.map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}
          </select>
        </label>
        <label>
          <span className="sr-only">Filter by status</span>
          <select value={status} onChange={(e) => setStatus(e.target.value)} className="ui-select min-h-11 w-full rounded-ctl border border-line bg-panel py-2 pr-10 pl-3">
            <option value="">Any status</option>
            <option value="active">Active</option>
            <option value="inactive">Deactivated</option>
          </select>
        </label>
      </div>

      <div aria-live="polite" className="space-y-3">
        {note.ok && <Notice tone="success" title={note.ok} />}
        <ErrorNotice error={note.err ?? list.error} onRetry={note.err ? undefined : list.reload} />
      </div>
      {list.loading && !list.data && <Loading label="Loading users" />}
      {list.data && list.data.items.length === 0 && <EmptyState icon="admin" title="No users match">Try another search or filter.</EmptyState>}

      {list.data && list.data.items.length > 0 && (
        <div className="-mx-4 overflow-x-auto sm:-mx-6">
          <table className="w-full min-w-[46rem] text-left text-[0.95rem]">
            <thead>
              <tr className="border-y border-line bg-ground/60 text-xs font-bold text-ink-soft">
                <th scope="col" className="px-4 py-2.5 sm:pl-6">User</th>
                <th scope="col" className="px-3 py-2.5">Role</th>
                <th scope="col" className="px-3 py-2.5">Status</th>
                <th scope="col" className="px-3 py-2.5">Last sign-in</th>
                <th scope="col" className="px-3 py-2.5 text-right">Farms</th>
                {manage && <th scope="col" className="px-4 py-2.5 text-right sm:pr-6"><span className="sr-only">Actions</span></th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {list.data.items.map((u) => {
                const self = u.id === me?.id;
                return (
                  <tr key={u.id} className={u.active ? "" : "bg-ground/40 text-ink-soft"}>
                    <td className="px-4 py-3 sm:pl-6">
                      <p className="font-bold text-ink">{u.name}{self && <span className="font-normal text-ink-soft"> (you)</span>}</p>
                      <p className="text-sm text-ink-soft">{u.email}</p>
                    </td>
                    <td className="px-3 py-3">
                      {manage && !self ? (
                        <label>
                          <span className="sr-only">Role for {u.name}</span>
                          <select value={u.role} disabled={busy === u.id} title={ROLE_HELP[u.role]}
                            onChange={(e) => {
                              const r = e.target.value as Role;
                              void act(u, `${u.name} is now ${ROLE_LABEL[r].toLowerCase()}.`, () => patch(u, { role: r }),
                                `Change ${u.name}'s role to ${ROLE_LABEL[r]}? ${ROLE_HELP[r]}. They'll be signed out and must sign in again.`);
                            }}
                            className="ui-select min-h-10 rounded-ctl border border-line bg-panel py-1.5 pr-9 pl-2.5 text-sm">
                            {ROLES.map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}
                          </select>
                        </label>
                      ) : <RoleBadge role={u.role} />}
                    </td>
                    <td className="px-3 py-3">
                      <span className="inline-flex items-center gap-1.5 text-sm">
                        <span aria-hidden className={`size-2 rounded-full ${u.active ? "bg-leaf" : "bg-ink-soft/50"}`} />
                        {u.active ? "Active" : "Deactivated"}
                      </span>
                    </td>
                    <td className="px-3 py-3 text-sm">{u.last_login_at ? fmtDateTime(u.last_login_at) : <span className="text-ink-soft">Never</span>}</td>
                    <td className="num px-3 py-3 text-right">{u.farm_count}</td>
                    {manage && (
                      <td className="px-4 py-3 sm:pr-6">
                        {!self && (
                          <div className="flex justify-end gap-2">
                            <Button variant="quiet" className="min-h-10 px-3 text-sm" disabled={busy === u.id || !u.active}
                              onClick={() => act(u, `${u.name} has been signed out on all devices.`, () => api(`/admin/users/${u.id}/sign-out`, { method: "POST" }),
                                `Sign ${u.name} out on all devices?`)}>
                              Sign out
                            </Button>
                            {u.active ? (
                              <Button variant="danger" className="min-h-10 px-3 text-sm" busy={busy === u.id}
                                onClick={() => act(u, `${u.name}'s account is deactivated.`, () => patch(u, { active: false }),
                                  `Deactivate ${u.name}? They'll be signed out and can't sign in until reactivated. Their farms and history are kept.`)}>
                                Deactivate
                              </Button>
                            ) : (
                              <Button variant="secondary" className="min-h-10 px-3 text-sm" busy={busy === u.id}
                                onClick={() => act(u, `${u.name}'s account is active again.`, () => patch(u, { active: true }))}>
                                Reactivate
                              </Button>
                            )}
                          </div>
                        )}
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {list.data && pages > 1 && (
        <nav aria-label="User pages" className="mt-4 flex items-center justify-between gap-3">
          <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</Button>
          <span className="text-sm text-ink-soft">Page <span className="num">{page}</span> of <span className="num">{pages}</span></span>
          <Button variant="secondary" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>Next</Button>
        </nav>
      )}
    </Panel>
  );
}

function AuditPanel() {
  const log = useApi<AuditEvent[]>("/admin/audit?limit=30");
  return (
    <Panel title="Security log" className="lg:col-span-2" action={<Button variant="quiet" onClick={log.reload}>Refresh</Button>}>
      <ErrorNotice error={log.error} onRetry={log.reload} />
      {log.loading && !log.data && <Loading />}
      {log.data?.length === 0 && <p className="text-ink-soft">No security events yet. Role changes, deactivations, ended sessions and sign-in lockouts appear here.</p>}
      {!!log.data?.length && (
        <ol className="divide-y divide-line">
          {log.data.map((e) => (
            <li key={e.id} className="grid gap-1 py-2.5 sm:grid-cols-[11rem_1fr] sm:gap-4">
              <span className="text-sm text-ink-soft">{fmtDateTime(e.created_at)}</span>
              <span>
                <strong>{ACTION_LABEL[e.action] ?? e.action}</strong>
                {e.target_email && <>: {e.target_email}</>}
                {e.action === "user.role_changed" && <> ({ROLE_LABEL[e.details.before as Role] ?? "?"} → {ROLE_LABEL[e.details.after as Role] ?? "?"})</>}
                <span className="block text-sm text-ink-soft">{e.actor_email ? `by ${e.actor_email}` : "automatic"}{e.ip ? ` · ${e.ip}` : ""}</span>
              </span>
            </li>
          ))}
        </ol>
      )}
    </Panel>
  );
}

const ENGINES: { module: string; name: string; what: string; trained?: string; next?: string }[] = [
  { module: "disease", name: "Crop disease", what: "Leaf-photo classifier (MobileNetV3) trained on PlantVillage maize, potato and tomato images." },
  { module: "planting", name: "Planting advisor", what: "Scores every start month on rainfall fit, establishment reliability, temperature and how often the rains start that month, over ten years of NASA POWER data." },
  { module: "suitability", name: "Soil & weather", what: "Scores soil and season climate against each crop's requirement ranges; FAO land-suitability classes S1 to N." },
  { module: "irrigation", name: "Irrigation advisor", what: "FAO-56 crop water balance from the Penman-Monteith forecast, minus effective rain." },
  { module: "yield", name: "Yield predictor", what: "Attainable yield adjusted for management, soil and climate scores, with a ±35% range.", trained: "Random forest trained on 5,270 Kenyan county yield records (HarvestStat Africa, 1981–2024) with season weather and soil; farm management applied on top. Rain-fed fields only.", next: "Irrigated fields still use the agronomic method." },
  { module: "decision", name: "Intelligence Centre", what: "Weighted, explained combination of all the modules above (IASDS)." },
];

function EnginesPanel({ data, error, loading }: { data: Result | null; error: string | null; loading: boolean }) {
  const trained = new Map<string, Result>((data?.trained_models ?? []).map((m: Result) => [m.module, m]));
  const rules = new Map<string, string>((data?.rule_based_methods ?? []).map((m: Result) => [m.module, m.version]));
  return (
    <Panel title="Analysis engines" className="lg:col-span-2">
      <p className="mb-4 text-ink-soft">What each module runs on right now. Agronomic methods are documented, published calculations; trained models are used only where real training data exists and the model passed review.</p>
      <ErrorNotice error={error} />
      {loading && !data && <Loading />}
      {data && (
        <ul className="grid gap-3 md:grid-cols-2">
          {ENGINES.map((e) => {
            const m = trained.get(e.module);
            const model = m?.available;
            const version = model ? m.version : rules.get(e.module);
            return (
              <li key={e.module} className="rounded-panel border border-line p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-bold">{e.name}</p>
                  <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${model ? "bg-leaf-deep text-white" : "bg-water-pale text-water"}`}>
                    {model ? "Trained model" : "Agronomic method"}
                  </span>
                </div>
                <p className="mt-1 text-[0.95rem] text-ink-soft">{model && e.trained ? e.trained : e.what}</p>
                {version && <p className="mt-2 text-sm"><code>{version}</code></p>}
                {model && m.metrics && (
                  <p className="mt-2 text-sm">
                    Test set: {m.metrics.accuracy != null && <>accuracy <span className="num font-bold">{(m.metrics.accuracy * 100).toFixed(1)}%</span></>}
                    {m.metrics.macro_f1 != null && <>, macro F1 <span className="num font-bold">{m.metrics.macro_f1.toFixed(3)}</span></>}
                    {m.metrics.mae != null && <>mean error <span className="num font-bold">{m.metrics.mae.toFixed(2)} t/ha</span></>}
                    {m.metrics.r2 != null && <>, R² <span className="num font-bold">{m.metrics.r2.toFixed(2)}</span></>}
                  </p>
                )}
                {!model && m && m.reason && m.reason !== "No trained model has been deployed for this module." && (
                  <p className="mt-2 text-sm text-caution">Model present but not loaded: {m.reason}</p>
                )}
                {model && e.next && <p className="mt-2 text-sm text-ink-soft">{e.next}</p>}
              </li>
            );
          })}
        </ul>
      )}
    </Panel>
  );
}

export default function Admin() {
  const { user } = useAuth();
  const models = useApi<Result>("/admin/models");
  const health = useApi<Result>("/admin/health");
  const crops = useApi<Result[]>("/crops?include_disabled=true");
  const manageCatalogue = can(user?.role, "catalogue.manage");

  async function toggle(key: string, enabled: boolean) {
    await api(`/crops/${key}`, { method: "PUT", json: { enabled } });
    crops.reload();
  }
  return (
    <>
      <PageHeader title="Administration" intro="Users and roles, the security log, model status, service health and the crop catalogue." />
      <div className="grid gap-6 lg:grid-cols-2">
        <UsersPanel />
        <AuditPanel />
        <EnginesPanel data={models.data} error={models.error} loading={models.loading} />
        <Panel title="Service health (7 days)" className="lg:col-span-2">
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
                {manageCatalogue && <Button variant="secondary" onClick={() => toggle(c.key, !c.enabled)}>{c.enabled ? "Disable" : "Enable"}</Button>}
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </>
  );
}
