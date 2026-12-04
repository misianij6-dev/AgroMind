export const API_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(/\/$/, "") + "/api/v1";
const TOKEN_KEY = "agromind.token";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

type Detail = string | { loc?: (string | number)[]; msg: string }[] | undefined;

function readable(detail: Detail, status: number): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    return detail
      .map((d) => {
        const field = d.loc?.filter((x) => x !== "body").join(" › ");
        const msg = d.msg.replace(/^Value error, /, "");
        return field ? `${field.replace(/_/g, " ")}: ${msg}` : msg;
      })
      .join(". ");
  }
  if (status === 0) return "Can't reach the AgroMind server. Check your connection and try again.";
  return `The server returned an error (${status}).`;
}

let onUnauthorized: (() => void) | null = null;
export const setUnauthorizedHandler = (fn: () => void) => (onUnauthorized = fn);

export async function api<T>(path: string, options: RequestInit & { json?: unknown } = {}): Promise<T> {
  const headers = new Headers(options.headers);
  const token = tokenStore.get();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let body = options.body;
  if (options.json !== undefined) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(options.json);
  }
  let res: Response;
  try {
    res = await fetch(API_URL + path, { ...options, headers, body });
  } catch {
    throw new ApiError(0, readable(undefined, 0));
  }
  if (res.status === 401 && token) onUnauthorized?.();
  if (!res.ok) {
    let detail: Detail;
    try {
      detail = (await res.json()).detail;
    } catch {
      /* not JSON */
    }
    throw new ApiError(res.status, readable(detail, res.status));
  }
  if (res.status === 204) return undefined as T;
  const type = res.headers.get("content-type") ?? "";
  return (type.includes("application/json") ? res.json() : res.text()) as Promise<T>;
}

export async function downloadReport(farmId: string, farmName: string) {
  const html = await api<string>(`/reports/${farmId}?format=html`);
  const url = URL.createObjectURL(new Blob([html], { type: "text/html" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = `agromind-report-${farmName.replace(/[^\w-]+/g, "-")}.html`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
