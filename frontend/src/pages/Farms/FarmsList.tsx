import { Link } from "react-router-dom";
import { EmptyState, ErrorNotice, LinkButton, Loading, PageHeader } from "../../components/common/ui";
import { Icon } from "../../components/layout/icons";
import { useApi } from "../../hooks/useApi";
import type { Farm } from "../../types";
import { fmtDate } from "../../utils/format";

export default function FarmsList() {
  const { data, error, loading, reload } = useApi<Farm[]>("/farms");
  return (
    <>
      <PageHeader title="My farms" intro="Each farm's location drives its weather and soil data." action={<LinkButton to="/farms/new">Add a farm</LinkButton>} />
      <ErrorNotice error={error} onRetry={reload} />
      {loading && <Loading label="Loading farms" />}
      {data && data.length === 0 && (
        <EmptyState icon="farms" title="No farms yet" action={<LinkButton to="/farms/new">Add your first farm</LinkButton>}>
          Add a farm with its location and size to start getting planting, water and yield advice.
        </EmptyState>
      )}
      {data && data.length > 0 && (
        <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {data.map((f) => (
            <li key={f.id}>
              <Link to={`/farms/${f.id}`} className="tool-tile group flex h-full flex-col rounded-panel border border-line bg-panel p-5 shadow-[0_1px_2px_rgba(23,48,31,0.04),0_6px_18px_-10px_rgba(23,48,31,0.12)] hover:border-leaf/50">
                <span className="flex items-start gap-3">
                  <span aria-hidden className="page-icon flex size-10 shrink-0 items-center justify-center rounded-ctl"><Icon name="farms" className="size-5" /></span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-lg font-bold group-hover:text-leaf-deep">{f.farm_name}</span>
                    <span className="block truncate text-sm text-ink-soft">{f.county ? `${f.county} · ` : ""}<span className="num">{f.latitude.toFixed(3)}, {f.longitude.toFixed(3)}</span></span>
                  </span>
                  <span aria-hidden className="tool-arrow text-leaf">→</span>
                </span>
                <span className="mt-5 grid grid-cols-2 gap-3 border-t border-line pt-4">
                  <span><span className="num block text-2xl font-bold">{f.area_hectares}</span><span className="text-sm text-ink-soft">hectares</span></span>
                  <span><span className="num block text-2xl font-bold">{f.crop_count}</span><span className="text-sm text-ink-soft">crop{f.crop_count === 1 ? "" : "s"}</span></span>
                </span>
                <span className={`mt-4 inline-flex self-start rounded-full px-2.5 py-0.5 text-xs font-bold ${f.latest_soil_at ? "bg-leaf-pale text-leaf-deep" : "bg-caution-pale text-caution"}`}>
                  {f.latest_soil_at ? `Soil tested ${fmtDate(f.latest_soil_at)}` : "No soil test yet"}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
