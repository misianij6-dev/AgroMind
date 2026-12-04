export const fmtDate = (s?: string | null) =>
  s ? new Date(s).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) : "—";

export const fmtDateTime = (s?: string | null) =>
  s ? new Date(s).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "—";

export const fmtNum = (n?: number | null, digits = 1) =>
  n === null || n === undefined || Number.isNaN(n) ? "—" : n.toLocaleString(undefined, { maximumFractionDigits: digits });

export const MODULE_LABEL: Record<string, string> = {
  disease: "Crop disease", planting: "Planting advisor", yield: "Yield predictor", irrigation: "Irrigation advisor",
  suitability: "Suitability", soil: "Soil analysis", decision: "Intelligence Centre",
};

export const SOURCE_LABEL: Record<string, string> = {
  user_entered: "Entered by you",
  laboratory: "Lab measured",
  external_estimate: "Map estimate",
  observed: "Observed",
  forecast: "Forecast",
};

export const STAGE_LABEL: Record<string, string> = {
  planned: "Planned", initial: "Establishing", development: "Growing", mid: "Mid-season (flowering)",
  late: "Maturing", harvested: "Harvested",
};
