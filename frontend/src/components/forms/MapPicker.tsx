import "leaflet/dist/leaflet.css";
import { CircleMarker, MapContainer, TileLayer, useMap, useMapEvents } from "react-leaflet";
import { useEffect } from "react";

function ClickHandler({ onPick }: { onPick: (lat: number, lon: number) => void }) {
  useMapEvents({ click: (e) => onPick(+e.latlng.lat.toFixed(5), +e.latlng.lng.toFixed(5)) });
  return null;
}

function Recenter({ lat, lon }: { lat: number; lon: number }) {
  const map = useMap();
  useEffect(() => {
    map.panTo([lat, lon]);
  }, [lat, lon, map]);
  return null;
}

/** Click to place the farm. Coordinates can also be typed in the form (FR-009). */
export default function MapPicker({ lat, lon, onPick, readOnly }: { lat?: number; lon?: number; onPick?: (lat: number, lon: number) => void; readOnly?: boolean }) {
  const has = lat !== undefined && lon !== undefined && !Number.isNaN(lat) && !Number.isNaN(lon);
  return (
    <MapContainer center={has ? [lat, lon] : [-0.4, 37.5]} zoom={has ? 11 : 6} scrollWheelZoom={!readOnly}
      className="h-72 w-full rounded-panel border border-line" aria-label="Map of farm location">
      <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      {has && <CircleMarker center={[lat, lon]} radius={9} pathOptions={{ color: "#1f4d2c", fillColor: "#e2a817", fillOpacity: 0.95, weight: 3 }} />}
      {has && <Recenter lat={lat} lon={lon} />}
      {!readOnly && onPick && <ClickHandler onPick={onPick} />}
    </MapContainer>
  );
}
