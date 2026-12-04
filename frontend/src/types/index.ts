export type Role = "farmer" | "staff" | "admin";
export type CropKey = "maize" | "beans" | "tomatoes" | "potatoes";
export type SourceType = "user_entered" | "laboratory" | "external_estimate" | "observed" | "forecast";

export interface User {
  id: string;
  name: string;
  email: string;
  role: Role;
  phone?: string | null;
  user_type?: string | null;
  county?: string | null;
  created_at: string;
}

export interface Farm {
  id: string;
  user_id: string;
  farm_name: string;
  latitude: number;
  longitude: number;
  area_hectares: number;
  county?: string | null;
  irrigation_method: "none" | "surface" | "sprinkler" | "drip";
  notes?: string | null;
  archived: boolean;
  created_at: string;
  updated_at?: string | null;
  crop_count: number;
  latest_soil_at?: string | null;
}

export interface SoilRecord {
  id: string;
  farm_id: string;
  ph?: number | null;
  nitrogen_g_per_kg?: number | null;
  phosphorus_mg_per_kg?: number | null;
  potassium_mg_per_kg?: number | null;
  organic_carbon_g_per_kg?: number | null;
  sand_percent?: number | null;
  clay_percent?: number | null;
  texture?: string | null;
  source_type: SourceType;
  source_name?: string | null;
  recorded_at: string;
  created_at: string;
}

export type GrowthStage = "planned" | "initial" | "development" | "mid" | "late" | "harvested";

export interface FarmCrop {
  id: string;
  farm_id: string;
  crop_key: CropKey | `custom:${string}`;
  crop_name: string;
  /** false: a crop the farmer typed in; recorded, but no agronomic advice is available for it */
  supported?: boolean;
  planting_date?: string | null;
  growth_stage: GrowthStage;
  area_hectares?: number | null;
  irrigated: boolean;
  active: boolean;
  created_at: string;
  farm_name?: string;
}

export interface DataSourceRef {
  source: string;
  retrieved_at: string;
  data_type: SourceType;
  period?: string;
}

export interface PredictionItem {
  id: string;
  farm_id?: string | null;
  farm_name?: string | null;
  crop_key?: CropKey | null;
  module: string;
  status: string;
  summary: string;
  model_version?: string | null;
  created_at: string;
}

// Results are rich, loosely-typed objects returned by each module.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Result = Record<string, any>;

export const CROPS: { key: CropKey; name: string }[] = [
  { key: "maize", name: "Maize" },
  { key: "beans", name: "Beans" },
  { key: "tomatoes", name: "Tomatoes" },
  { key: "potatoes", name: "Potatoes" },
];

export const TEXTURES = [
  "sand", "loamy sand", "sandy loam", "loam", "silt loam", "silt", "sandy clay loam",
  "clay loam", "silty clay loam", "sandy clay", "silty clay", "clay",
];

export const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
  "October", "November", "December"];

export interface AdminUser extends User {
  active: boolean;
  last_login_at?: string | null;
  farm_count: number;
}

export interface AuditEvent {
  id: string;
  action: string;
  actor_email?: string | null;
  target_email?: string | null;
  details: Record<string, unknown>;
  ip?: string | null;
  created_at: string;
}
