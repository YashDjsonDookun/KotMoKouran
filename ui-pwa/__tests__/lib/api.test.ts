import { fetchActiveOutages, fetchHealth } from "@/lib/api";

describe("API client", () => {
  beforeEach(() => {
    global.fetch = jest.fn();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  it("fetchActiveOutages calls correct endpoint", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      text: async () => JSON.stringify([{ event_id: "e1", district: "Moka" }]),
    });

    const result = await fetchActiveOutages();
    expect(result).toHaveLength(1);
    expect(global.fetch).toHaveBeenCalledWith(
      expect.stringContaining("/outages/active"),
      expect.any(Object)
    );
  });

  it("throws on API error", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: false,
      status: 500,
      statusText: "Internal Server Error",
    });

    await expect(fetchHealth()).rejects.toThrow("API error 500");
  });

  it("fetchHealth returns status object", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      text: async () =>
        JSON.stringify({ status: "ok", timestamp: "2026-03-28T12:00:00Z" }),
    });

    const result = await fetchHealth();
    expect(result.status).toBe("ok");
  });
});
