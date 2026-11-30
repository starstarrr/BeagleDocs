# Requirements: beagle companion

## Introduction

The agent today is a side panel with a robot icon and a step-by-step trace that is always open. This feature gives
the agent the BeagleDocs beagle as its face and body:

- a small **interactive beagle** that lives in the corner of every workspace page, like a desk pet. It reacts to
  what the agent is doing, can be clicked, dragged and petted, and opens the agent;
- the **beagle as the avatar** on every agent answer;
- a **collapsed work trace**: while the agent works the user sees one short status line, and the steps only appear
  when the user clicks the arrow, as in Claude's interface. Otherwise the user reads the result.

Frontend only (`apps/web`). No API, database or model changes.

## Requirement 1: Collapsed work trace

**User story:** As a student asking a question, I want to see the answer, not the machinery, so the panel stays
calm; but I want to check the steps when I doubt an answer.

1. WHEN a turn starts THEN the trace SHALL be collapsed and SHALL show one status line: a beagle state icon, the
   label of the step in progress (e.g. "Checking for conflicts…") and a chevron.
2. WHILE the agent is working THEN the status line SHALL update to the latest step and SHALL NOT list earlier steps.
3. WHEN the turn is done THEN the status line SHALL read "Worked through {n} step(s) · {s}s" (or "Answered
   directly" when there were no steps) and the trace SHALL stay collapsed.
4. WHEN the user clicks the status line or presses Enter or Space on it THEN the step list SHALL expand with the
   current content (tool label, summary, duration, "needs approval" tag); clicking again SHALL collapse it.
5. The status line SHALL be a `button` with `aria-expanded` and `aria-controls` pointing at the step list.
6. Expanding one turn SHALL NOT expand any other turn, and the choice SHALL survive new events in the same turn.
7. WHEN a step fails or the turn ends in an error THEN the status line SHALL show a warning tone and the error text
   SHALL stay visible below it without expanding the trace.
8. The answer, citations, verification badge and approval cards SHALL render exactly as today.

## Requirement 2: Beagle avatar on answers

**User story:** As a user, I want answers to come from the beagle, so the agent feels like one consistent
character.

1. Every agent answer SHALL show the beagle avatar to its left (32 px, round), and the user's question SHALL keep
   its current right-aligned bubble without an avatar.
2. The avatar SHALL reflect the turn: "sniffing" while working, "happy" when the answer is verified, "unsure" when
   verification found issues or the answer came from offline mode, "alert" on error.
3. The panel header SHALL show the beagle mark instead of the robot icon. The "Ask the agent" header button SHALL
   keep its text and approval count.
4. The avatar image SHALL have empty `alt` and be `aria-hidden`; the state SHALL also be available as text (the
   status line or the verification badge), never as the image only.

## Requirement 3: Interactive companion (desk pet)

**User story:** As a student, I want a small beagle on screen that I can play with and that tells me when it has
found something, so the agent is easy to reach and pleasant to use.

1. On every workspace page the system SHALL render the companion in the bottom-right corner, at most 96 × 96 px on
   desktop and 64 × 64 px below 768 px wide, above page content and below dialogs.
2. The companion SHALL have these states, each with its own pose and motion: `idle`, `hover` (looks at the
   pointer side), `listening` (the user is typing in the agent), `sniffing` (the agent is working), `found`
   (an answer arrived), `alert` (there is at least one high-severity conflict or an error), `sleeping` (no
   pointer, key or agent activity for 2 minutes).
3. State SHALL be derived from existing app data only: agent turn events, the input focus, the workspace plan's
   conflicts, and activity timers. Priority when several apply: `alert` for an agent error > `sniffing` > `found` >
   `alert` for an undismissed high-severity conflict > `listening` > `hover` > `sleeping` > `idle`. `found` and the
   error alert SHALL end after 4 s. A conflict the user has dismissed (Req 3.7) SHALL NOT keep the companion in
   `alert`, so a long-lived conflict never hides the other states.
4. WHEN the user clicks the companion or presses Enter or Space on it THEN the agent panel SHALL open (or close if
   open), and the companion SHALL play a short reaction.
5. WHEN the user drags the companion THEN it SHALL follow the pointer, and on release snap to the nearer bottom
   corner (left or right), peeking in from that corner (the art is mirrored on the right). It SHALL stay in its
   corner after resize and remember the corner per browser (`localStorage`). A drag (pointer moved more than 6 px)
   SHALL NOT also count as a click.
6. WHEN the user pets the companion (three hover strokes within 1.5 s, or a double-click) THEN it SHALL play a
   happy reaction and show a short bubble from a fixed set of friendly lines. Petting SHALL NOT open the panel.
7. WHEN the workspace has at least one high-severity conflict and the user has not dismissed it in this session
   THEN the companion SHALL show one speech bubble with that conflict's headline and an "Ask how to fix" button
   that sends the existing fix question to the agent. The bubble SHALL appear at most once per page load and
   SHALL close on its × button or Escape.
8. The companion SHALL NOT cover the agent input: WHILE the agent panel is open on screens narrower than 1280 px
   THEN the companion SHALL be hidden, and on wider screens it SHALL sit left of the panel.
9. Settings SHALL have a "Show the beagle companion" switch (on by default) stored per browser. WHEN it is off THEN
   no companion is rendered and the avatar and collapsed trace still apply.
10. The companion SHALL be a `button` with an accessible name ("BeagleDocs agent, {state}"), a visible focus ring,
    and SHALL be reachable by keyboard after the main content.

## Requirement 4: Assets and motion

**User story:** As the owner, I want the beagle to look like the brand mark and to be easy to upgrade from simple
motion to hand-made animation without code changes.

1. Each state SHALL be described in one manifest (`apps/web/src/companion/manifest.ts`): image source, optional
   frame count and frame rate, and a CSS motion name.
2. The first version SHALL use still poses (WebP with alpha) plus CSS motion (breathing, bob, tilt, hop, wag
   wiggle). A later version MAY replace a pose with a frame sequence or animated WebP by editing only the
   manifest and adding files under `apps/web/public/companion/`.
3. All poses SHALL match the existing beagle mark (same character, palette and line weight).
4. WHEN `prefers-reduced-motion: reduce` is set THEN the companion SHALL show still poses only, with no motion,
   frame playback or drag inertia; state changes SHALL still swap the pose.
5. Companion assets SHALL total at most 400 KB, SHALL load lazily after the first paint, and SHALL NOT block the
   Today page. No new runtime animation library.

## Requirement 5: Copy and language

1. Every new interface string SHALL exist in English and Simplified Chinese through `t()`; the existing i18n
   completeness test SHALL pass.
2. Companion bubbles SHALL be short (at most 80 characters in English), calm and specific, and SHALL work in both
   light and dark themes.

## Non-functional

- `npm run lint`, `npm run typecheck`, `npm test` and `npm run build` pass in `apps/web`.
- Vitest covers: the state priority function, the trace status-line text for running / done / error, the drag
  versus click distinction, and that petting never opens the panel.
- No layout shift on the Today page caused by the companion (CLS unchanged); 60 fps on a mid-range laptop.
- Nothing about documents is sent anywhere new; the companion reads data the page already has.
