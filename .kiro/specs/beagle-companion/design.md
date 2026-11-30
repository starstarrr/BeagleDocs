# Design: beagle companion

Frontend only, in `apps/web/src`. No new dependencies.

## Data flow

```mermaid
flowchart LR
  AP[AgentPanel] -- publish turn events, input focus --> BUS[(companion/agentBus.ts<br/>useSyncExternalStore)]
  PLAN[usePlan conflicts] --> COMP
  BUS --> COMP[Companion.tsx]
  BUS --> AV[BeagleAvatar]
  TIMERS[activity + found timers] --> COMP
  COMP -- resolveState() --> STATE{{CompanionState}}
  STATE --> MAN[manifest.ts: pose + motion + glyph]
  COMP -- click --> EVT[onToggle prop from Layout]
  COMP -- Ask how to fix --> ASK[window 'pt:ask' (existing)]
```

The companion and the agent panel are siblings under `Layout`, so they share state through a tiny module store
(`agentBus`) instead of props or a new context. The store holds only what the companion needs:

```ts
interface AgentActivity {
  working: boolean;          // a turn is streaming
  typing: boolean;           // the agent input has focus and text
  lastOutcome: "verified" | "unsure" | "error" | null;
  outcomeAt: number;         // ms timestamp of the last answer or error
}
```

`AgentPanel` calls `agentBus.set({...})` on turn start, on `answer` / `verify` / `error` / `done`, and on input
focus/blur/change. Nothing else writes to it.

## Modules

| File | Purpose |
| --- | --- |
| `companion/state.ts` | Pure functions: `resolveState(signals)`, `traceStatus(turn)`, `isDrag(dx, dy)`, `nearestCorner(x, width)`, `PetDetector`. Fully unit-tested. |
| `companion/agentBus.ts` | `get()`, `set(partial)`, `subscribe(fn)`, `useAgentActivity()` via `useSyncExternalStore`. |
| `companion/manifest.ts` | `Record<CompanionState, Pose>`: `{ src, frames?, fps?, motion, glyph? }`. The only file to edit when new art arrives. |
| `companion/prefs.ts` | `companionEnabled()` / `setCompanionEnabled()` (localStorage `pt-companion`), `storedCorner()` / `storeCorner()` (`pt-companion-corner`); a `pt:companion` window event so Settings and Layout stay in sync. |
| `components/Companion.tsx` | The desk pet: fixed button, pointer drag, petting, bubble, state → pose. Loaded with `React.lazy` after first paint. |
| `components/BeagleAvatar.tsx` | 32 px round avatar for answers and the panel header; takes a `mood`. |
| `components/AgentPanel.tsx` | Collapsed trace with a status line; avatar on answers; publishes to `agentBus`. |
| `components/Layout.tsx` | Mounts the companion lazily with an `onToggle` callback (simpler than a window event, since Layout owns `agentOpen`), beagle in the panel header, passes plan conflicts and `besidePanel`. |
| `pages/Settings.tsx` | "Show the beagle companion" switch. |
| `index.css` | `@layer components`: `.companion`, pose motions, glyphs, bubble. Global reduced-motion rule already stops animation. |
| `lib/zh.ts` | Chinese for every new string. |

## State resolution

```ts
type CompanionState = "idle" | "hover" | "listening" | "sniffing" | "found" | "alert" | "sleeping";
interface Signals {
  working: boolean; typing: boolean; hovering: boolean;
  highConflict: boolean; error: boolean;          // error = lastOutcome === "error" within 4 s
  foundRecently: boolean;                          // answer within 4 s
  idleMs: number;                                  // since last pointer/key/agent activity
}
// error > sniffing > found > highConflict (undismissed) > listening > hover > sleeping (idleMs >= 120_000) > idle
```

`Companion` re-evaluates on bus changes, hover changes, and a 1 s interval only while a timed state (`found`,
error, approaching sleep) can change, so it is idle when nothing happens.

## Trace status line (`traceStatus`)

| Turn | Text | Tone |
| --- | --- | --- |
| not done, no steps | "Thinking…" | working |
| not done, last step running | "{tool label}…" | working |
| done, n > 0 steps | "Worked through {n} step(s) · {s}s" | done |
| done, 0 steps | "Answered directly" | done |
| any step error or `turn.error` | same text as above | warn |

The status line is a `button` (`aria-expanded`, `aria-controls`) holding the avatar, the text and a chevron that
rotates. `showTrace` defaults to `false` per `TurnView`, so it never resets on new events.

## Companion behaviour

- **Placement.** `position: fixed; bottom: 0`, `left: 0` or `right: 0` from the stored corner. On `xl` with the
  panel open it sits at `right: 440px`; below `xl` with the panel open it is not rendered. `z-index` 15 (above
  sticky header 9/10, below the panel's mobile overlay 20 and dialogs).
- **Art.** Each pose is a square WebP with alpha, cropped so the beagle emerges from the lower-left. On the right
  corner the image is mirrored (`scale-x: -1`), so the cropped edges always touch the screen edges and the beagle
  peeks in. Size 96 px (64 px below 768 px).
- **Drag.** Pointer capture on `pointerdown`; translate with the pointer; `isDrag(dx, dy)` (> 6 px) marks it a drag
  so `click` is suppressed; on `pointerup` snap to `nearestCorner(x, innerWidth)` with a 200 ms transition and
  store it.
- **Petting.** `PetDetector` counts horizontal direction changes of `pointermove` over the art while not dragging;
  three changes within 1.5 s, or a `dblclick`, fire `pet` → `found`-like happy reaction plus a random line from a
  fixed list. A `dblclick` cancels the pending single-click toggle (single click is delayed 220 ms).
- **Keyboard.** Enter / Space toggle the panel; it is a normal `button` after `main` in DOM order.
- **Bubble.** When `plan.conflicts` has a `severity === "high"` item and `sessionStorage['pt-companion-bubble']` is
  unset, show one bubble (role `status`) with a short line ("I found deadlines that can't all be met."), an "Ask
  how to fix" button that sends the conflict's full, server-localized message (dispatches the existing `pt:open-agent` + `pt:ask` with the same question Today uses), and
  ×. Escape closes it. Closing sets the session flag. Pet lines reuse the bubble for 3 s without the button.
- **Glyphs.** Small CSS/SVG marks near the head carry state without new art: sniff puffs (sniffing), a sparkle
  (found), a round "!" (alert), "z z" (sleeping). They are decorative (`aria-hidden`); the state is in the
  button's accessible name.

## Assets (option B)

- v1 ships one cut-out pose from the existing mark (`docs/brand/mark-1536.png`, solid background keyed out to
  alpha, 192 px WebP, 8 KB). Every state reuses it with its own motion and glyph. (`brand/sniffing.webp` was not
  used: it has a background and a paper fragment that would float once keyed out.)
- Dedicated poses (listening ears up, happy, alert, sleeping, hover head turn) are generated with the same image
  pipeline as the mark, cut out to alpha, exported at 192 × 192 WebP into `public/companion/`, and wired by editing
  `manifest.ts` only. Budget: ≤ 40 KB each, ≤ 400 KB total.

## Motions (CSS keyframes)

| Name | Used by | Motion |
| --- | --- | --- |
| `breathe` | idle | scaleY 1 → 1.025, 3.2 s |
| `tilt` | hover, listening | rotate −4° toward the pointer side (listening: up 2 px, ears glyph none) |
| `sniff` | sniffing | quick 3 px forward-back nudges, 0.6 s |
| `hop` | found, pet | translateY −10 px, once, 420 ms, ease-out |
| `wiggle` | alert | rotate ±3°, 0.5 s × 3, then still |
| `doze` | sleeping | slow breathe 5 s, 2° droop |

All motions transform the art only (no layout), so the companion causes no layout shift.

## Testing

- `src/test/companion.test.ts`: `resolveState` priority table; `traceStatus` for running / done / no steps /
  error; `isDrag` threshold; `nearestCorner`; `PetDetector` (three changes in 1.5 s fires, slow strokes do not).
- `src/test/companion-ui.test.tsx`: clicking the companion dispatches `pt:toggle-agent`; a drag does not; a
  double-click pets and does not toggle; the trace starts collapsed and expands on click.
- The existing i18n test covers the new strings.
