import type { IconName } from "./icons";

export type NavEntry = { to: string; label: string; icon: IconName; group: string };

export const NAV: NavEntry[] = [
  { to: "/", label: "Dashboard", icon: "dashboard", group: "Overview" },
  { to: "/farms", label: "My farms", icon: "farms", group: "Overview" },
  { to: "/intelligence", label: "Intelligence Centre", icon: "intelligence", group: "Analyse" },
  { to: "/planting", label: "Planting advisor", icon: "planting", group: "Analyse" },
  { to: "/soil-weather", label: "Soil & weather", icon: "soil", group: "Analyse" },
  { to: "/irrigation", label: "Irrigation advisor", icon: "irrigation", group: "Analyse" },
  { to: "/yield", label: "Yield predictor", icon: "yield", group: "Analyse" },
  { to: "/disease", label: "Crop disease", icon: "disease", group: "Analyse" },
  { to: "/reports", label: "Reports & history", icon: "reports", group: "Records" },
  { to: "/settings", label: "Settings", icon: "settings", group: "Records" },
];
export const ADMIN: NavEntry = { to: "/admin", label: "Administration", icon: "admin", group: "Records" };

/** The navigation entry a path belongs to (e.g. /farms/123 -> My farms). */
export function navFor(pathname: string): NavEntry | undefined {
  return [...NAV, ADMIN].find((n) => (n.to === "/" ? pathname === "/" : pathname.startsWith(n.to)));
}
