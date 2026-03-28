import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { OutageCard } from "@/components/OutageCard";

const mockOutage = {
  event_id: "e1",
  district: "Moka",
  locality: "Dagotiere",
  street_text_raw: "Providence, Melrose",
  street_normalized: "Providence, Melrose",
  outage_type: "planned",
  status: "active",
  start_time: "2026-03-28T10:00:00.000Z",
  end_time_expected: "2026-03-28T12:00:00.000Z",
  display_time: "2026-03-28 14:00 - 16:00",
  first_seen_at: null,
  last_seen_at: null,
};

async function expandCard() {
  await act(async () => {
    await userEvent.click(screen.getByRole("button", { name: /more details/i }));
  });
}

describe("OutageCard", () => {
  it("renders district and locality", () => {
    render(<OutageCard outage={mockOutage} />);
    expect(screen.getByText("Moka")).toBeInTheDocument();
    expect(screen.getByText("Dagotiere")).toBeInTheDocument();
  });

  it("renders status badge", () => {
    render(<OutageCard outage={mockOutage} />);
    expect(screen.getByText("active")).toBeInTheDocument();
  });

  it("hides street text until expanded", async () => {
    render(<OutageCard outage={mockOutage} />);
    expect(screen.queryByText(/Streets \/ area:/)).not.toBeInTheDocument();
    await expandCard();
    expect(screen.getByText(/Providence, Melrose/)).toBeInTheDocument();
  });

  it("renders schedule and CEB wording after expand", async () => {
    render(<OutageCard outage={mockOutage} />);
    expect(screen.queryByText(/Schedule \(Mauritius time\)/)).not.toBeInTheDocument();
    await expandCard();
    expect(screen.getByText(/Schedule \(Mauritius time\)/)).toBeInTheDocument();
    expect(screen.getByText(/Power cut started/)).toBeInTheDocument();
    expect(screen.getByText(/Expected power back/)).toBeInTheDocument();
    expect(screen.getByText(/2026-03-28 14:00 - 16:00/)).toBeInTheDocument();
  });

  it("links to outage detail from header control", () => {
    render(<OutageCard outage={mockOutage} />);
    const link = screen.getByRole("link", { name: /Open full outage page/i });
    expect(link).toHaveAttribute("href", "/outage/e1");
  });

  it("does not link when linkToDetail is false", () => {
    render(<OutageCard outage={mockOutage} linkToDetail={false} />);
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });

  it("shows full details without toggle when linkToDetail is false", () => {
    render(<OutageCard outage={mockOutage} linkToDetail={false} />);
    expect(screen.getByText(/Schedule \(Mauritius time\)/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /more details/i })).not.toBeInTheDocument();
  });

  it("shows confidence when provided", () => {
    render(<OutageCard outage={mockOutage} showConfidence={0.85} />);
    expect(screen.getByText("85%")).toBeInTheDocument();
  });

  it("applies active styling for active outages", () => {
    const { container } = render(<OutageCard outage={mockOutage} />);
    const card = container.querySelector("article");
    expect(card?.className).toContain("red");
  });

  it("applies upcoming styling for upcoming outages", () => {
    const upcoming = { ...mockOutage, status: "upcoming" };
    const { container } = render(<OutageCard outage={upcoming} />);
    const card = container.querySelector("article");
    expect(card?.className).toContain("amber");
  });
});
