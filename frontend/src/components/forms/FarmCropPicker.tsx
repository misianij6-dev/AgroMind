import { useEffect } from "react";
import { useApi } from "../../hooks/useApi";
import { CROPS, type CropKey, type Farm } from "../../types";
import { LinkButton, Notice, Select } from "../common/ui";

/** Shared farm + crop selector for every analysis module. Remembers the last farm used. */
export function FarmCropPicker({ farmId, crop, onFarm, onCrop, cropOptional }: {
  farmId: string; crop: CropKey | ""; onFarm: (id: string, farm?: Farm) => void; onCrop?: (c: CropKey) => void; cropOptional?: boolean;
}) {
  const { data: farms, loading } = useApi<Farm[]>("/farms");
  useEffect(() => {
    if (!farms?.length || farmId) return;
    const last = localStorage.getItem("agromind.lastFarm");
    const f = farms.find((x) => x.id === last) ?? farms[0];
    onFarm(f.id, f);
  }, [farms, farmId, onFarm]);

  if (!loading && farms && farms.length === 0) {
    return (
      <Notice title="Add a farm first">
        <p>Analyses use your farm's location for weather and soil data.</p>
        <div className="mt-2"><LinkButton to="/farms/new">Add a farm</LinkButton></div>
      </Notice>
    );
  }
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Select label="Farm" value={farmId} disabled={loading} onChange={(e) => {
        localStorage.setItem("agromind.lastFarm", e.target.value);
        onFarm(e.target.value, farms?.find((f) => f.id === e.target.value));
      }}>
        {loading && <option>Loading farms…</option>}
        {farms?.map((f) => <option key={f.id} value={f.id}>{f.farm_name} ({f.area_hectares} ha)</option>)}
      </Select>
      {onCrop && (
        <Select label="Crop" value={crop} onChange={(e) => onCrop(e.target.value as CropKey)} required={!cropOptional}>
          {cropOptional && <option value="">Choose a crop</option>}
          {CROPS.map((c) => <option key={c.key} value={c.key}>{c.name}</option>)}
        </Select>
      )}
    </div>
  );
}
