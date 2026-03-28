import { render, screen, act } from "@testing-library/react";
import { OfflineBanner } from "@/components/OfflineBanner";

describe("OfflineBanner", () => {
  const originalOnLine = navigator.onLine;

  afterEach(() => {
    Object.defineProperty(navigator, "onLine", {
      value: originalOnLine,
      writable: true,
    });
  });

  it("does not render when online", () => {
    Object.defineProperty(navigator, "onLine", { value: true, writable: true });
    const { container } = render(<OfflineBanner />);
    expect(container.firstChild).toBeNull();
  });

  it("renders when offline", () => {
    Object.defineProperty(navigator, "onLine", { value: false, writable: true });
    render(<OfflineBanner />);
    expect(screen.getByText(/offline/i)).toBeInTheDocument();
  });

  it("shows banner when going offline", () => {
    Object.defineProperty(navigator, "onLine", { value: true, writable: true });
    render(<OfflineBanner />);

    act(() => {
      Object.defineProperty(navigator, "onLine", { value: false, writable: true });
      window.dispatchEvent(new Event("offline"));
    });

    expect(screen.getByText(/offline/i)).toBeInTheDocument();
  });
});
