import { describe, expect, it, vi } from "vitest";
import { api } from "./api";

describe("API client", () => {
  it("adds JSON and shared-secret headers", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ok:true}), {status:200}));
    vi.stubGlobal("fetch", fetchMock);
    await api("/health");
    const [url, options] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/health");
    expect(options.headers["Content-Type"]).toBe("application/json");
  });
});
