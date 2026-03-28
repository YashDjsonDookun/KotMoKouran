import {
  formatTimeAgo,
  formatTimeRemainingUntil,
  parseOutageIso,
} from "../outageTimes";

describe("formatTimeRemainingUntil", () => {
  it("returns null when target is in the past", () => {
    const now = new Date("2026-03-28T14:00:00Z").getTime();
    expect(formatTimeRemainingUntil("2026-03-28T12:00:00Z", now)).toBeNull();
  });

  it("returns in Xm when within an hour", () => {
    const now = new Date("2026-03-28T14:00:00Z").getTime();
    const s = formatTimeRemainingUntil("2026-03-28T14:45:00Z", now);
    expect(s).toMatch(/^in /);
    expect(s).toContain("45");
  });
});

describe("formatTimeAgo", () => {
  it("returns null when target is in the future", () => {
    const now = new Date("2026-03-28T12:00:00Z").getTime();
    expect(formatTimeAgo("2026-03-28T14:00:00Z", now)).toBeNull();
  });

  it("returns ago phrase for past instants", () => {
    const now = new Date("2026-03-28T14:00:00Z").getTime();
    const s = formatTimeAgo("2026-03-28T13:00:00Z", now);
    expect(s).toMatch(/ago$/);
  });
});

describe("parseOutageIso", () => {
  it("parses Z suffix", () => {
    const d = parseOutageIso("2026-01-01T00:00:00Z");
    expect(d).not.toBeNull();
  });
});
