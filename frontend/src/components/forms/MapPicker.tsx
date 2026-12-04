import "leaflet/dist/leaflet.css";
import L from "leaflet";
import { MapContainer, Marker, ScaleControl, TileLayer, useMap, useMapEvents } from "react-leaflet";
import { useEffect, useMemo, useState } from "react";

type Base = "map" | "satellite";

/** Esri tile services: no API key needed. Attribution is required by each provider and shown on the map. */
const TILES = {
  map: {
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
    attribution: "Map &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors",
    maxZoom: 19,
  },
  satellite: {
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attribution: "Imagery &copy; Esri, Maxar, Earthstar Geographics",
    maxZoom: 18,
  },
  labels: {
    url: "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
  },
} as const;

const pin = L.divIcon({
  className: "farm-pin",
  html: `<svg viewBox="0 0 32 42" width="32" height="42" aria-hidden="true">
    <path d="M16 41s13-12.6 13-24A13 13 0 0 0 3 17c0 11.4 13 24 13 24Z" fill="#1f4d2c" stroke="#fff" stroke-width="2"/>
    <circle cx="16" cy="16.5" r="5.5" fill="#e2a817"/></svg>`,
  iconSize: [32, 42],
  iconAnchor: [16, 41],
});

function ClickHandler({ onPick }: { onPick: (lat: number, lon: number) => void }) {
  useMapEvents({ click: (e) => onPick(+e.latlng.lat.toFixed(5), +e.latlng.lng.toFixed(5)) });
  return null;
}

/** Follows the point; zooms in on first placement so the farm can be positioned precisely. */
function Recenter({ lat, lon }: { lat: number; lon: number }) {
  const map = useMap();
  useEffect(() => {
    map.setView([lat, lon], Math.max(map.getZoom(), 14), { animate: true });
  }, [lat, lon, map]);
  return null;
}

/** Click (or drag the pin) to place the farm. Coordinates can also be typed in the form (FR-009). */
export default function MapPicker({ lat, lon, onPick, readOnly }: { lat?: number; lon?: number; onPick?: (lat: number, lon: number) => void; readOnly?: boolean }) {
  const has = lat !== undefined && lon !== undefined && !Number.isNaN(lat) && !Number.isNaN(lon);
  const [base, setBase] = useState<Base>(has ? "satellite" : "map");
  const editable = !readOnly && !!onPick;
  const dragHandlers = useMemo(() => ({
    dragend: (e: L.LeafletEvent) => {
      const p = (e.target as L.Marker).getLatLng();
      onPick?.(+p.lat.toFixed(5), +p.lng.toFixed(5));
    },
  }), [onPick]);

  return (
    <div className="farm-map relative overflow-hidden rounded-panel border border-line">
      <MapContainer center={has ? [lat, lon] : [0.2, 37.9]} zoom={has ? 14 : 6} scrollWheelZoom={!readOnly}
        className="h-80 w-full sm:h-96" aria-label="Map of farm location">
        <TileLayer key={base} {...TILES[base]} />
        {base === "satellite" && <TileLayer url={TILES.labels.url} maxZoom={18} />}
        <ScaleControl position="bottomleft" imperial={false} />
        {has && <Marker position={[lat, lon]} icon={pin} draggable={editable} eventHandlers={dragHandlers} keyboard={false} />}
        {has && <Recenter lat={lat} lon={lon} />}
        {editable && <ClickHandler onPick={onPick} />}
      </MapContainer>

      <div role="group" aria-label="Map style" className="absolute top-3 right-3 z-[1000] flex rounded-ctl bg-panel p-1 shadow-md">
        {(["map", "satellite"] as const).map((b) => (
          <button key={b} type="button" aria-pressed={base === b} onClick={() => setBase(b)}
            className={`min-h-9 rounded-[4px] px-3 text-sm font-bold capitalize transition-colors ${base === b ? "bg-leaf text-white" : "text-ink hover:bg-leaf-pale"}`}>
            {b}
          </button>
        ))}
      </div>

      {editable && has && (
        <p className="num pointer-events-none absolute bottom-7 left-1/2 z-[1000] -translate-x-1/2 rounded-full bg-ink/80 px-3 py-1 text-xs text-white">
          {lat.toFixed(5)}, {lon.toFixed(5)}
        </p>
      )}
      {editable && !has && (
        <p className="pointer-events-none absolute bottom-7 left-1/2 z-[1000] -translate-x-1/2 rounded-full bg-ink/80 px-3 py-1 text-xs whitespace-nowrap text-white">
          Click the map to drop a pin on your farm
        </p>
      )}
    </div>
  );
}
