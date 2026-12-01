import clsx from "clsx";
import { MessageCircleQuestion, X } from "lucide-react";
import { useEffect, useRef, useState, type CSSProperties, type MouseEvent, type PointerEvent } from "react";
import { agentBus, useAgentActivity } from "../companion/agentBus";
import { PET_LINES, POSE_SOURCES, POSES, STATE_LABEL, type Pose } from "../companion/manifest";
import { storeCorner, storedCorner } from "../companion/prefs";
import { FOUND_MS, isDrag, nearestCorner, PetDetector, resolveState, type Corner } from "../companion/state";
import { t } from "../lib/i18n";
import type { Conflict } from "../lib/types";

/** The interactive beagle (spec beagle-companion, Req 3). Layout decides whether it is mounted at all. */
export default function Companion({ conflicts, onToggle, besidePanel }: {
  conflicts: Conflict[];
  onToggle: () => void;
  /** The agent panel is open beside the page (xl screens): sit left of it. */
  besidePanel: boolean;
}) {
  const activity = useAgentActivity();
  const [corner, setCorner] = useState<Corner>(storedCorner);
  const [hovering, setHovering] = useState(false);
  const [drag, setDrag] = useState<{ dx: number; dy: number } | null>(null);
  const [petUntil, setPetUntil] = useState(0);
  const [petLine, setPetLine] = useState<string | null>(null);
  const [now, setNow] = useState(() => Date.now());
  const [idleMs, setIdleMs] = useState(0);
  const lastActive = useRef(0);
  const press = useRef<{ x: number; y: number; dragging: boolean } | null>(null);
  const suppressClick = useRef(false);
  const clickTimer = useRef<number | undefined>(undefined);
  const pets = useRef(new PetDetector());
  const button = useRef<HTMLButtonElement>(null);

  // Warm the cache for every pose (≈40 KB total) so state changes swap instantly.
  useEffect(() => {
    POSE_SOURCES.forEach((src) => { const img = new Image(); img.decoding = "async"; img.src = src; });
  }, []);

  // Activity anywhere on the page keeps the beagle awake (Req 3.2 "sleeping").
  useEffect(() => {
    const awake = () => { lastActive.current = Date.now(); };
    awake();
    window.addEventListener("pointermove", awake, { passive: true });
    window.addEventListener("keydown", awake);
    const tick = window.setInterval(() => {
      const n = Date.now();
      setNow(n);
      setIdleMs(n - Math.max(lastActive.current, agentBus.get().activeAt));
    }, 1000);
    return () => {
      window.removeEventListener("pointermove", awake);
      window.removeEventListener("keydown", awake);
      window.clearInterval(tick);
      window.clearTimeout(clickTimer.current);
    };
  }, []);

  // Req 3.7: one bubble per page load for the first high-severity conflict, unless dismissed this session.
  const high = conflicts.find((c) => c.severity === "high");
  const [bubbleOpen, setBubbleOpen] = useState(false);
  const [dismissed, setDismissed] = useState(sessionFlag);
  useEffect(() => {
    if (!high || dismissed) return;
    const id = window.setTimeout(() => setBubbleOpen(true), 1500);
    return () => window.clearTimeout(id);
  }, [high, dismissed]);
  function closeBubble() {
    setBubbleOpen(false);
    setDismissed(true);
    try { sessionStorage.setItem(BUBBLE_KEY, "1"); } catch { /* private mode */ }
  }
  useEffect(() => {
    if (!bubbleOpen) return;
    const onKey = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") closeBubble(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [bubbleOpen]);

  const since = now - Math.max(activity.outcomeAt, 0);
  const state = resolveState({
    working: activity.working,
    typing: activity.typing,
    hovering,
    highConflict: !!high && !dismissed,
    error: activity.lastOutcome === "error" && since < FOUND_MS,
    foundRecently: now < petUntil || ((activity.lastOutcome === "verified" || activity.lastOutcome === "unsure") && since < FOUND_MS),
    idleMs,
  });
  const pose: Pose = POSES[state];

  function pet() {
    const until = Date.now() + 3000;
    setPetUntil(until);
    setNow(Date.now());
    setPetLine(PET_LINES[Math.floor(Math.random() * PET_LINES.length)] ?? PET_LINES[0]!);
    window.setTimeout(() => setPetLine(null), 3000);
  }

  function onPointerDown(e: PointerEvent<HTMLButtonElement>) {
    if (e.button !== 0) return;
    press.current = { x: e.clientX, y: e.clientY, dragging: false };
    e.currentTarget.setPointerCapture?.(e.pointerId);
  }

  function onPointerMove(e: PointerEvent<HTMLButtonElement>) {
    const p = press.current;
    if (p) {
      const dx = e.clientX - p.x;
      const dy = e.clientY - p.y;
      if (p.dragging || isDrag(dx, dy)) {
        p.dragging = true;
        setDrag({ dx, dy });
      }
      return;
    }
    if (pets.current.move(e.clientX, e.timeStamp)) pet();
  }

  function onPointerUp(e: PointerEvent<HTMLButtonElement>) {
    const p = press.current;
    press.current = null;
    if (!p?.dragging) return;
    suppressClick.current = true;
    const rect = e.currentTarget.getBoundingClientRect();
    const next = nearestCorner(rect.left + rect.width / 2, window.innerWidth);
    setCorner(next);
    storeCorner(next);
    setDrag(null);
  }

  function onClick(e: MouseEvent<HTMLButtonElement>) {
    if (suppressClick.current) {
      suppressClick.current = false;
      return;
    }
    // Keyboard activation (detail 0) toggles at once; a mouse click waits briefly so a double-click can pet instead.
    if (e.detail === 0) {
      onToggle();
      return;
    }
    window.clearTimeout(clickTimer.current);
    clickTimer.current = window.setTimeout(onToggle, 220);
  }

  function onDoubleClick() {
    window.clearTimeout(clickTimer.current);
    pet();
  }

  const mirrored = corner === "right";
  const style: CSSProperties = {
    ...(corner === "right" ? { right: besidePanel ? 440 : 0 } : { left: 0 }),
    ...(drag ? { transform: `translate(${drag.dx}px, ${drag.dy}px)`, transition: "none" } : {}),
  };
  // Req 5.2: short and calm; the full conflict sentence is on its card, and "Ask how to fix" sends it to the agent.
  const bubbleText = petLine ? t(petLine) : bubbleOpen && high ? t("I found deadlines that can't all be met.") : null;

  return (
    <div className={clsx("companion", `companion-${corner}`, drag && "is-dragging")} style={style}>
      {bubbleText && (
        <div className={clsx("companion-bubble", mirrored ? "right-2" : "left-2")} role="status">
          <p>{bubbleText}</p>
          {!petLine && high && (
            <div className="mt-2 flex items-center gap-2">
              <button type="button" className="btn btn-outline py-1 text-xs" onClick={() => {
                closeBubble();
                window.dispatchEvent(new Event("pt:open-agent"));
                window.setTimeout(() => window.dispatchEvent(new CustomEvent("pt:ask", { detail: `${t("How can I fix this conflict?")} ${high.message}` })), 50);
              }}>
                <MessageCircleQuestion size={12} aria-hidden /> {t("Ask how to fix")}
              </button>
              <button type="button" className="btn btn-ghost ml-auto px-1.5 py-1" onClick={closeBubble} aria-label={t("Dismiss")}>
                <X size={14} aria-hidden />
              </button>
            </div>
          )}
        </div>
      )}
      <button
        ref={button}
        type="button"
        className="companion-button"
        aria-label={t("BeagleDocs agent, {state}", { state: t(STATE_LABEL[state]) })}
        data-state={state}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={() => { press.current = null; setDrag(null); }}
        onPointerEnter={() => setHovering(true)}
        onPointerLeave={() => { setHovering(false); pets.current.reset(); }}
        onClick={onClick}
        onDoubleClick={onDoubleClick}
      >
        <span className={clsx("companion-art", `companion-motion-${pose.motion}`, mirrored && "is-mirrored")} aria-hidden>
          {pose.frames && pose.frames > 1 ? (
            <span className="companion-frames" style={{
              backgroundImage: `url(${pose.src})`,
              backgroundSize: `${pose.frames * 100}% 100%`,
              animation: `companion-frames ${pose.frames / (pose.fps ?? 12)}s steps(${pose.frames}, jump-none) infinite`,
            }} />
          ) : (
            <img src={pose.src} width={96} height={96} alt="" draggable={false} />
          )}
        </span>
        {pose.glyph && <span className={clsx("companion-glyph", `glyph-${pose.glyph}`, mirrored ? "left-1" : "right-1")} aria-hidden />}
      </button>
    </div>
  );
}

const BUBBLE_KEY = "pt-companion-bubble";

function sessionFlag(): boolean {
  try {
    return sessionStorage.getItem(BUBBLE_KEY) === "1";
  } catch {
    return false;
  }
}
