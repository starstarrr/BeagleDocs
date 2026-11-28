import { render, screen } from "@testing-library/react";
import { Markdown } from "../components/Markdown";
import { daysBetween, relative } from "../lib/format";

describe("Markdown", () => {
  it("renders bullets, bold and citation chips without raw HTML", () => {
    render(<Markdown text={"**Focus**\n- Pay tuition [S1]\n- <img src=x onerror=alert(1)>"} />);
    expect(screen.getByText("Focus").tagName).toBe("P");
    expect(screen.getByText("S1").tagName).toBe("SUP");
    expect(document.querySelector("img")).toBeNull();
    expect(screen.getByText("<img src=x onerror=alert(1)>")).toBeInTheDocument();
  });
});

describe("date helpers", () => {
  it("counts days across months and describes them", () => {
    expect(daysBetween("2026-11-28", "2026-12-14")).toBe(16);
    expect(relative("2026-11-28", "2026-11-29")).toBe("tomorrow");
    expect(relative("2026-11-28", "2026-11-25")).toBe("3 days ago");
  });
});
