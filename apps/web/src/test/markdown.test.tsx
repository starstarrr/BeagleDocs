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

describe("Markdown tables and lists", () => {
  it("renders a titled table with citation chips, and numbered lists and headings", () => {
    const text = [
      "**What you should do first**",
      "| Step | Due |",
      "|------|-----|",
      "| Send your **CV** to Dr Chen [S1] | Dec 2 |",
      "| Submit the application | Dec 15 [S5] |",
      "",
      "### Next",
      "1. Draft the email",
      "2. Wait for the letter",
    ].join("\n");
    render(<Markdown text={text} />);
    expect(screen.getByText("What you should do first").tagName).toBe("P");
    expect(screen.getAllByRole("columnheader").map((h) => h.textContent)).toEqual(["Step", "Due"]);
    expect(screen.getAllByRole("row")).toHaveLength(3);
    expect(screen.getByText("CV").tagName).toBe("STRONG");
    expect(screen.getByText("S5").tagName).toBe("SUP");
    expect(document.body.textContent).not.toContain("|---");
    expect(screen.getByText("Next").tagName).toBe("P");
    expect(screen.getAllByRole("listitem").map((l) => l.textContent)).toEqual(["Draft the email", "Wait for the letter"]);
  });

  it("keeps a lone pipe line as text", () => {
    render(<Markdown text={"| not a table |"} />);
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.getByText("| not a table |")).toBeInTheDocument();
  });
});

describe("date helpers", () => {
  it("counts days across months and describes them", () => {
    expect(daysBetween("2026-11-28", "2026-12-14")).toBe(16);
    expect(relative("2026-11-28", "2026-11-29")).toBe("tomorrow");
    expect(relative("2026-11-28", "2026-11-25")).toBe("3 days ago");
  });
});
