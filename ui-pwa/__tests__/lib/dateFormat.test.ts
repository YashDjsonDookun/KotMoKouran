import { formatDateMU, timeAgo } from "@/lib/utils";

describe("formatDateMU", () => {
  it("returns empty for null", () => {
    expect(formatDateMU(null)).toBe("");
  });

  it("formats a valid date string", () => {
    const result = formatDateMU("2026-03-28T14:00:00Z");
    expect(result).toBeTruthy();
    expect(result.length).toBeGreaterThan(0);
  });
});

describe("timeAgo", () => {
  it("returns empty for null", () => {
    expect(timeAgo(null)).toBe("");
  });

  it("returns 'just now' for recent dates", () => {
    const recent = new Date(Date.now() - 10_000).toISOString();
    expect(timeAgo(recent)).toBe("just now");
  });

  it("returns minutes for near past", () => {
    const mins = new Date(Date.now() - 5 * 60_000).toISOString();
    expect(timeAgo(mins)).toMatch(/\dm ago/);
  });

  it("returns hours for further past", () => {
    const hours = new Date(Date.now() - 3 * 3600_000).toISOString();
    expect(timeAgo(hours)).toMatch(/\dh ago/);
  });
});
