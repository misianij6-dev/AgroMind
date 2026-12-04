import type { Role } from "../types";

/** Mirrors backend/app/core/rbac.py. The server enforces these; the UI only hides what a role can't use. */
const PERMISSIONS: Record<string, Role[]> = {
  "admin.view": ["staff", "admin"],
  "users.manage": ["admin"],
  "catalogue.manage": ["admin"],
};

export const ROLE_LABEL: Record<Role, string> = { farmer: "Farmer", staff: "Support staff", admin: "Administrator" };

export function can(role: Role | undefined, permission: keyof typeof PERMISSIONS | string): boolean {
  return !!role && (PERMISSIONS[permission] ?? []).includes(role);
}
