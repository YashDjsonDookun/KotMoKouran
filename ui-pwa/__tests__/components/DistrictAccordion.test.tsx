import { render, screen, fireEvent } from "@testing-library/react";
import { DistrictAccordion } from "@/components/DistrictAccordion";

const mockOutages = [
  {
    event_id: "e1",
    district: "Moka",
    locality: "Dagotiere",
    street_text_raw: "Providence",
    street_normalized: "Providence",
    outage_type: "planned",
    status: "active",
    start_time: null,
    end_time_expected: null,
    display_time: "",
    first_seen_at: null,
    last_seen_at: null,
  },
];

describe("DistrictAccordion", () => {
  it("shows district name and count", () => {
    render(<DistrictAccordion district="Moka" outages={mockOutages} />);
    expect(screen.getByText("Moka")).toBeInTheDocument();
    expect(screen.getByText("1 total")).toBeInTheDocument();
  });

  it("shows active count badge", () => {
    render(<DistrictAccordion district="Moka" outages={mockOutages} />);
    expect(screen.getByText("1 active")).toBeInTheDocument();
  });

  it("toggles content on click", () => {
    render(<DistrictAccordion district="Moka" outages={mockOutages} />);
    expect(screen.queryByText("Dagotiere")).not.toBeInTheDocument();

    fireEvent.click(screen.getByText("Moka"));
    expect(screen.getByText("Dagotiere")).toBeInTheDocument();
  });

  it("starts open when defaultOpen", () => {
    render(<DistrictAccordion district="Moka" outages={mockOutages} defaultOpen />);
    expect(screen.getByText("Dagotiere")).toBeInTheDocument();
  });

  it("shows empty message for no outages", () => {
    render(<DistrictAccordion district="Savanne" outages={[]} defaultOpen />);
    expect(screen.getByText("No outages in this district")).toBeInTheDocument();
  });
});
