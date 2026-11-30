import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { agentBus } from "../companion/agentBus";
import { TurnView } from "../components/AgentPanel";
import Companion from "../components/Companion";

function setup() {
  const onToggle = vi.fn();
  render(<Companion conflicts={[]} onToggle={onToggle} besidePanel={false} />);
  return { onToggle, beagle: screen.getByRole("button", { name: /BeagleDocs agent/ }) };
}

describe("Companion", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    localStorage.clear();
    sessionStorage.clear();
    agentBus.reset();
  });
  afterEach(() => vi.useRealTimers());

  it("opens the agent on click", () => {
    const { onToggle, beagle } = setup();
    fireEvent.click(beagle, { detail: 1 });
    act(() => vi.advanceTimersByTime(250));
    expect(onToggle).toHaveBeenCalledTimes(1);
  });

  it("opens the agent at once from the keyboard", () => {
    const { onToggle, beagle } = setup();
    fireEvent.click(beagle, { detail: 0 });
    expect(onToggle).toHaveBeenCalledTimes(1);
  });

  it("does not treat a drag as a click", () => {
    const { onToggle, beagle } = setup();
    fireEvent.pointerDown(beagle, { button: 0, clientX: 10, clientY: 10, pointerId: 1 });
    fireEvent.pointerMove(beagle, { clientX: 60, clientY: 12, pointerId: 1 });
    fireEvent.pointerUp(beagle, { clientX: 60, clientY: 12, pointerId: 1 });
    fireEvent.click(beagle, { detail: 1 });
    act(() => vi.advanceTimersByTime(250));
    expect(onToggle).not.toHaveBeenCalled();
    expect(localStorage.getItem("pt-companion-corner")).toBe("left");
  });

  it("is petted by a double-click, which does not open the agent", () => {
    const { onToggle, beagle } = setup();
    fireEvent.click(beagle, { detail: 1 });
    fireEvent.click(beagle, { detail: 2 });
    fireEvent.doubleClick(beagle);
    act(() => vi.advanceTimersByTime(250));
    expect(onToggle).not.toHaveBeenCalled();
    expect(screen.getByRole("status").textContent).toMatch(/Woof|sniffing|Ears|nose/);
    expect(beagle.getAttribute("data-state")).toBe("found");
  });

  it("sniffs while the agent works and says so in its name", () => {
    const { beagle } = setup();
    act(() => agentBus.set({ working: true }));
    expect(beagle.getAttribute("data-state")).toBe("sniffing");
    expect(beagle.getAttribute("aria-label")).toBe("BeagleDocs agent, working");
  });

  it("shows one bubble for a high-severity conflict and closes on Escape", () => {
    const conflict = { kind: "infeasible" as const, message: "This chain is 10 day(s) short.", obligation_ids: [], day: null, severity: "high" };
    render(<Companion conflicts={[conflict]} onToggle={vi.fn()} besidePanel={false} />);
    act(() => vi.advanceTimersByTime(1600));
    expect(screen.getByRole("status").textContent).toContain("I found deadlines that can't all be met.");
    expect(screen.getByRole("status").textContent!.length).toBeLessThan(120);
    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByRole("status")).toBeNull();
    expect(sessionStorage.getItem("pt-companion-bubble")).toBe("1");
    // A dismissed conflict no longer holds the beagle in alert.
    expect(screen.getByRole("button", { name: /BeagleDocs agent/ }).getAttribute("data-state")).toBe("idle");
  });
});

describe("Collapsed trace", () => {
  const turn = {
    question: "What is due?",
    steps: [{ tool: "search_documents", summary: "3 passages", ms: 12 }, { tool: "analyze_conflicts", summary: "1 conflict", ms: 4 }],
    answer: "Two things are due.",
    citations: [],
    done: true,
    ms: 2400,
  };

  it("starts collapsed with a one-line summary and expands on click", () => {
    render(<MemoryRouter><TurnView turn={turn} wsId="w1" /></MemoryRouter>);
    const toggle = screen.getByRole("button", { name: /Worked through 2 step\(s\) · 2.4s/ });
    const list = document.getElementById(toggle.getAttribute("aria-controls")!)!;
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
    expect(list.hidden).toBe(true);
    expect(screen.getByText("Two things are due.")).toBeTruthy();
    fireEvent.click(toggle);
    expect(toggle.getAttribute("aria-expanded")).toBe("true");
    expect(list.hidden).toBe(false);
    expect(list.textContent).toContain("Checking for conflicts");
  });

  it("shows only the current step while working", () => {
    render(<MemoryRouter><TurnView turn={{ ...turn, answer: undefined, done: false }} wsId="w1" /></MemoryRouter>);
    expect(screen.getByRole("button", { name: /Checking for conflicts…/ }).getAttribute("aria-expanded")).toBe("false");
  });
});
