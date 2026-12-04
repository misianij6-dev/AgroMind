import { lazy, Suspense, useEffect, useState, type FormEvent } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Button, ErrorNotice, Field, Loading, PageHeader, Panel, Select } from "../../components/common/ui";
import { api } from "../../services/api";
import type { Farm } from "../../types";

const MapPicker = lazy(() => import("../../components/forms/MapPicker"));

export default function FarmForm() {
  const { farmId } = useParams();
  const editing = !!farmId;
  const nav = useNavigate();
  const [f, setF] = useState({ farm_name: "", latitude: "", longitude: "", area_hectares: "", county: "", irrigation_method: "none", notes: "" });
  const [loading, setLoading] = useState(editing);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [locating, setLocating] = useState(false);

  useEffect(() => {
    if (!farmId) return;
    api<Farm>(`/farms/${farmId}`)
      .then((x) => setF({ farm_name: x.farm_name, latitude: String(x.latitude), longitude: String(x.longitude),
        area_hectares: String(x.area_hectares), county: x.county ?? "", irrigation_method: x.irrigation_method, notes: x.notes ?? "" }))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [farmId]);

  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const lat = parseFloat(f.latitude);
  const lon = parseFloat(f.longitude);

  function useMyLocation() {
    if (!navigator.geolocation) return setError("This browser can't share its location. Pick the farm on the map instead.");
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (p) => { setF((s) => ({ ...s, latitude: p.coords.latitude.toFixed(5), longitude: p.coords.longitude.toFixed(5) })); setLocating(false); },
      () => { setError("Location permission was denied. Pick the farm on the map instead."); setLocating(false); },
      { enableHighAccuracy: true, timeout: 15000 },
    );
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const body = { farm_name: f.farm_name.trim(), latitude: lat, longitude: lon, area_hectares: parseFloat(f.area_hectares),
      county: f.county || null, irrigation_method: f.irrigation_method, notes: f.notes || null };
    try {
      const saved = await api<Farm>(editing ? `/farms/${farmId}` : "/farms", { method: editing ? "PUT" : "POST", json: body });
      localStorage.setItem("agromind.lastFarm", saved.id);
      nav(`/farms/${saved.id}`);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <Loading label="Loading farm" />;
  return (
    <>
      <PageHeader title={editing ? "Edit farm" : "Add a farm"} intro="The location is used to fetch rainfall, temperature and soil estimates for this farm." />
      <form onSubmit={submit} className="grid gap-6 lg:grid-cols-[1fr_1.1fr]">
        <Panel>
          <div className="space-y-4">
            <ErrorNotice error={error} />
            <Field label="Farm name" required minLength={2} value={f.farm_name} onChange={set("farm_name")} placeholder="e.g. Shamba la Juu" />
            <Field label="Farm area" unit="hectares" type="number" step="0.01" min="0.01" required value={f.area_hectares} onChange={set("area_hectares")}
              hint="1 acre ≈ 0.405 hectares." />
            <div className="grid grid-cols-2 gap-3">
              <Field label="Latitude" type="number" step="any" min="-90" max="90" required value={f.latitude} onChange={set("latitude")} />
              <Field label="Longitude" type="number" step="any" min="-180" max="180" required value={f.longitude} onChange={set("longitude")} />
            </div>
            <Field label="County" value={f.county} onChange={set("county")} hint="Optional" />
            <Select label="Irrigation" value={f.irrigation_method} onChange={set("irrigation_method")}>
              <option value="none">None (rain-fed)</option>
              <option value="surface">Furrow or basin (surface)</option>
              <option value="sprinkler">Sprinkler</option>
              <option value="drip">Drip</option>
            </Select>
            <Field label="Notes" value={f.notes} onChange={set("notes")} hint="Optional" />
            <div className="flex flex-wrap gap-3 pt-2">
              <Button type="submit" busy={busy}>{editing ? "Save changes" : "Save farm"}</Button>
              <Button type="button" variant="quiet" onClick={() => nav(-1)}>Cancel</Button>
            </div>
          </div>
        </Panel>
        <Panel title="Location" action={<Button type="button" variant="secondary" busy={locating} onClick={useMyLocation}>Use my location</Button>}>
          <p className="mb-3 text-ink-soft">Click the map to place your farm, or type the coordinates.</p>
          <Suspense fallback={<Loading label="Loading map" />}>
            <MapPicker lat={Number.isNaN(lat) ? undefined : lat} lon={Number.isNaN(lon) ? undefined : lon}
              onPick={(a, b) => setF((s) => ({ ...s, latitude: String(a), longitude: String(b) }))} />
          </Suspense>
        </Panel>
      </form>
    </>
  );
}
