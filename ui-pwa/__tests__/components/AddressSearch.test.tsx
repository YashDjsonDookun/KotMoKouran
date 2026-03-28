import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AddressSearch } from "@/components/AddressSearch";

describe("AddressSearch", () => {
  it("renders input and button", () => {
    render(<AddressSearch onSearch={() => {}} />);
    expect(screen.getByPlaceholderText("Street, locality, or address…")).toBeInTheDocument();
    expect(screen.getByRole("button")).toBeInTheDocument();
  });

  it("calls onSearch with query on submit", async () => {
    const onSearch = jest.fn();
    render(<AddressSearch onSearch={onSearch} />);

    const input = screen.getByPlaceholderText("Street, locality, or address…");
    await userEvent.type(input, "Dagotiere, Moka");
    fireEvent.submit(input.closest("form")!);

    expect(onSearch).toHaveBeenCalledWith("Dagotiere, Moka");
  });

  it("does not call onSearch with empty query", async () => {
    const onSearch = jest.fn();
    render(<AddressSearch onSearch={onSearch} />);

    fireEvent.submit(screen.getByRole("button").closest("form")!);
    expect(onSearch).not.toHaveBeenCalled();
  });

  it("shows custom placeholder", () => {
    render(<AddressSearch onSearch={() => {}} placeholder="Type here..." />);
    expect(screen.getByPlaceholderText("Type here...")).toBeInTheDocument();
  });

  it("disables button when loading", () => {
    render(<AddressSearch onSearch={() => {}} isLoading={true} />);
    expect(screen.getByRole("button")).toBeDisabled();
  });
});
