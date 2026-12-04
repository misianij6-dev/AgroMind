import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "../services/api";

afterEach(() => vi.restoreAllMocks());

describe("api client", () => {
  it("turns validation errors into readable messages", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({
      detail: [{ loc: ["body", "area_hectares"], msg: "Input should be greater than 0" }],
    }), { status: 422, headers: { "content-type": "application/json" } }));
    await expect(api("/farms")).rejects.toThrow("area hectares: Input should be greater than 0");
  });
  it("reports network failures plainly", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
    const err = (await api("/farms").catch((e: unknown) => e)) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect(err.message).toMatch(/Can't reach the AgroMind server/);
  });
  it("sends the bearer token", async () => {
    localStorage.setItem("agromind.token", "abc");
    const spy = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("[]", { headers: { "content-type": "application/json" } }));
    await api("/farms");
    expect(new Headers(spy.mock.calls[0][1]?.headers).get("Authorization")).toBe("Bearer abc");
    localStorage.clear();
  });
});
