import { useMemo, useState } from "react";
import { Button, EmptyState, ErrorNotice, Field, Loading, PageHeader, Panel, Select } from "../../components/common/ui";
import { useApi } from "../../hooks/useApi";
import { api, downloadReport } from "../../services/api";
import { CROPS, type Farm, type PredictionItem, type Result } from "../../types";
import { fmtDateTime, MODULE_LABEL } from "../../utils/format";

const PAGE = 20;

export default function Reports() {
  const farms = useApi<Farm[]>("/farms?include_archived=true");
  const [filters, setFilters] = useState({ farm_id: "", crop: "", module: "", date_from: "", date_to: "" });
  const [page, setPage] = useState(0);
  const [open, setOpen] = useState<Result | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const qs = useMemo(() => {
    const p = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => v && p.set(k, v));
    p.set("limit", String(PAGE));
    p.set("skip", String(page * PAGE));
    return p.toString();
  }, [filters, page]);
  const { data, error, loading, reload } = useApi<{ total: number; items: PredictionItem[] }>(`/predictions/history?${qs}`);
  const set = (k: keyof typeof filters) => (e: { target: { value: string } }) => { setPage(0); setFilters({ ...filters, [k]: e.target.value }); };

  async function show(id: string) {
    try { setOpen(await api<Result>(`/predictions/${id}`)); } catch (e) { setErr((e as Error).message); }
  }
  async function report(f: Farm) {
    setBusy(f.id);
    try { await downloadReport(f.id, f.farm_name); } catch (e) { setErr((e as Error).message); } finally { setBusy(null); }
  }

  return (
    <>
      <PageHeader title="Reports & history" intro="Every analysis is saved with the date, inputs and the model or method version used." />
      <ErrorNotice error={err} />
      <Panel title="Farm reports" className="mb-6">
        <p className="mb-3 text-ink-soft">A printable summary of a farm: crops, latest soil record, the latest result from each module and recent integrated analyses. Open it in your browser and print or save as PDF.</p>
        <div className="flex flex-wrap gap-2">
          {farms.data?.filter((f) => !f.archived).map((f) => (
            <Button key={f.id} variant="secondary" busy={busy === f.id} onClick={() => report(f)}>Download {f.farm_name} report</Button>
          ))}
          {farms.data?.length === 0 && <p className="text-ink-soft">Add a farm to generate reports.</p>}
        </div>
      </Panel>

      <Panel title="History">
        <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Select label="Farm" value={filters.farm_id} onChange={set("farm_id")}>
            <option value="">All farms</option>
            {farms.data?.map((f) => <option key={f.id} value={f.id}>{f.farm_name}</option>)}
          </Select>
          <Select label="Crop" value={filters.crop} onChange={set("crop")}>
            <option value="">All crops</option>
            {CROPS.map((c) => <option key={c.key} value={c.key}>{c.name}</option>)}
          </Select>
          <Select label="Module" value={filters.module} onChange={set("module")}>
            <option value="">All modules</option>
            {Object.entries(MODULE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </Select>
          <Field label="From" type="date" value={filters.date_from} onChange={set("date_from")} />
          <Field label="To" type="date" value={filters.date_to} onChange={set("date_to")} />
        </div>
        <ErrorNotice error={error} onRetry={reload} />
        {loading && <Loading label="Loading history" />}
        {data && data.items.length === 0 && <EmptyState icon="reports" title="No results match">Change the filters, or run an analysis from one of the advisors.</EmptyState>}
        {data && data.items.length > 0 && (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[640px] text-left">
                <caption className="sr-only">Prediction history, newest first</caption>
                <thead className="border-b border-line text-sm text-ink-soft">
                  <tr><th className="py-2 pr-3">When</th><th className="pr-3">Module</th><th className="pr-3">Farm</th><th className="pr-3">Crop</th><th className="pr-3">Result</th><th className="pr-3">Version</th><th><span className="sr-only">Details</span></th></tr>
                </thead>
                <tbody>
                  {data.items.map((p) => (
                    <tr key={p.id} className="border-b border-line/60 align-top last:border-0">
                      <td className="py-2 pr-3 whitespace-nowrap">{fmtDateTime(p.created_at)}</td>
                      <td className="pr-3">{MODULE_LABEL[p.module] ?? p.module}</td>
                      <td className="pr-3">{p.farm_name ?? "—"}</td>
                      <td className="pr-3">{p.crop_key ?? "—"}</td>
                      <td className="pr-3">{p.summary}</td>
                      <td className="pr-3 text-sm text-ink-soft">{p.model_version}</td>
                      <td><button className="min-h-11 font-bold text-leaf-deep underline underline-offset-2" onClick={() => show(p.id)}>View</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="mt-4 flex items-center justify-between">
              <p className="text-sm text-ink-soft">{page * PAGE + 1}–{Math.min(data.total, (page + 1) * PAGE)} of {data.total}</p>
              <div className="flex gap-2">
                <Button variant="secondary" disabled={page === 0} onClick={() => setPage(page - 1)}>Newer</Button>
                <Button variant="secondary" disabled={(page + 1) * PAGE >= data.total} onClick={() => setPage(page + 1)}>Older</Button>
              </div>
            </div>
          </>
        )}
      </Panel>

      {open && (
        <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center" role="dialog" aria-modal="true" aria-labelledby="pd-h"
          onKeyDown={(e) => e.key === "Escape" && setOpen(null)}>
          <button className="absolute inset-0 bg-ink/40" aria-label="Close details" onClick={() => setOpen(null)} />
          <div className="relative max-h-[85dvh] w-full max-w-2xl overflow-y-auto rounded-t-panel bg-panel p-5 sm:rounded-panel">
            <div className="mb-3 flex items-start justify-between gap-3">
              <div>
                <h2 id="pd-h">{MODULE_LABEL[open.module]}: {open.summary}</h2>
                <p className="text-sm text-ink-soft">{fmtDateTime(open.created_at)}, {open.model_version}</p>
              </div>
              <Button variant="quiet" onClick={() => setOpen(null)} autoFocus>Close</Button>
            </div>
            <h3 className="mb-1">Inputs</h3>
            <pre className="mb-4 overflow-x-auto rounded-ctl bg-ground p-3 text-sm">{JSON.stringify(open.inputs, null, 2)}</pre>
            {open.result?.explanation && <><h3 className="mb-1">Explanation</h3><ul className="mb-4 list-disc pl-5">{(Array.isArray(open.result.explanation) ? open.result.explanation : [open.result.explanation]).map((e: string) => <li key={e}>{e}</li>)}</ul></>}
            {open.result?.factors && Array.isArray(open.result.factors) && typeof open.result.factors[0] === "string" && <><h3 className="mb-1">Factors</h3><ul className="mb-4 list-disc pl-5">{open.result.factors.map((e: string) => <li key={e}>{e}</li>)}</ul></>}
            {open.result?.warnings?.length > 0 && <><h3 className="mb-1">Warnings</h3><ul className="list-disc pl-5">{open.result.warnings.map((e: string) => <li key={e}>{e}</li>)}</ul></>}
          </div>
        </div>
      )}
    </>
  );
}
