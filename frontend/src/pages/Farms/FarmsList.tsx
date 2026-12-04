import { Link } from "react-router-dom";
import { EmptyState, ErrorNotice, LinkButton, Loading, PageHeader } from "../../components/common/ui";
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
        <EmptyState title="No farms yet" action={<LinkButton to="/farms/new">Add your first farm</LinkButton>}>
          Add a farm with its location and size to start getting planting, water and yield advice.
        </EmptyState>
      )}
      {data && data.length > 0 && (
        <ul className="divide-y divide-line overflow-hidden rounded-panel border border-line bg-panel">
          {data.map((f) => (
            <li key={f.id}>
              <Link to={`/farms/${f.id}`} className="grid gap-1 px-4 py-4 hover:bg-leaf-pale sm:grid-cols-[1fr_auto_auto_auto] sm:items-center sm:gap-8">
                <span>
                  <span className="block text-lg font-bold">{f.farm_name}</span>
                  <span className="text-sm text-ink-soft">{f.county ? `${f.county}, ` : ""}{f.latitude.toFixed(3)}, {f.longitude.toFixed(3)}</span>
                </span>
                <span><span className="num text-lg font-bold">{f.area_hectares}</span> <span className="text-ink-soft">ha</span></span>
                <span className="text-sm">{f.crop_count} crop{f.crop_count === 1 ? "" : "s"}</span>
                <span className="text-sm text-ink-soft">{f.latest_soil_at ? `Soil tested ${fmtDate(f.latest_soil_at)}` : "No soil record"}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
