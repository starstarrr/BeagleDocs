# Design system

Polished with the **tasteskill 2.5** frontend skill (`design-taste-frontend`, installed in `.agents/skills`, kept out
of git). Its choices are *dealt* by its scripts, not picked by taste; each deal is recorded in
`apps/web/.taste-skill/history.json` and `layout-history.json`.

## The deal

| | Choice | Why it fits |
| --- | --- | --- |
| Kind | software (AI) | BeagleDocs sells its own app |
| Palette | `swap-pastels`: cool putty ground `#c3d7e5`, deep teal accent `#0f5257`, ink `#141414` | Calm, paper-and-ink feel for a document tool; replaces the old violet (the skill bans violet) |
| Dark grade | the palette's inverse tokens (`#141414` ground, putty accent) | Software may offer a dark grade, chosen by a click |
| Type | Geist + Geist Mono, display weight 500, tracking −3.5% / −4.5% | Precise, technical, plain; replaces Fraunces + Inter (Inter is on the skill's banned list) |
| Radius | soft (20 / 12 / 8, buttons 10) | Default for software |
| Buttons | solid: one filled teal primary, one outlined secondary, a quiet text button for tools | One button family |
| Nav / footer / close | mega nav, column footer, word close inside `footer.closing` | Dealt |
| Mark | the hound: a honey-tan basset puppy on a slate ground (`docs/brand/mark-1536.png`; header 28px, favicon, touch icon) | The client's own mark, made with the `ip-as-logo` skill (GPT-Image-2, candidate A6 of six); replaces the dealt initial “P”. A beagle sniffs out the deadline buried in a document, and the name says so; the long round ears stay readable at 32px |
| Hero | triptych: headline · collage of product pieces (3 sets, 2.8 s, pause button) · one large button | Dealt; the collage shows real BeagleDocs UI, not a mood picture |
| Moment | word-highlight: one statement turns to ink word by word as it crosses the screen; “today.” turns teal | Dealt; ported from the kit's 35-line `moment.js` into a React hook with the same scrub rule |

## Rules applied across the app

- Interface 90–95% neutral; teal only for the primary action, links, focus and small state marks.
- Nothing under 13px (`--text-xs` raised to 13px); reading text 16px; labels 13px/500 in sentence case (no
  all-caps, no tracking).
- One card recipe (one step off the ground, 1px hairline, no shadow at rest); linked cards lift 2px on hover;
  buttons step up 1px on hover and press down with scale .985; reduced motion stops everything.
- Fixed, opaque header with a hairline: no blur, no transparency (the old sidebar blur and fog are gone).
- Landing copy follows the skill's copy rules: the h1 names the category and buyer (“Deadline tracker for
  students”), one hard fact on the first screen (files up to 20 MB), headings name things, buttons are a verb plus
  an object, one main action worded the same everywhere (“Try the live demo”).

## Checks (run locally with the skill's scripts)

| Check | Result |
| --- | --- |
| `copy-lint.mjs` on the landing copy draft | 0 FAIL, 0 WARN |
| `layout/check.mjs` on the built landing at 1440x900, 1024x768, 820x1180, 768x1024, 390x844 | no findings at any size |
| `perf.mjs` on the built landing | every row PASS except “broken requests” to `/api`, expected because the static harness has no backend (in production the API serves the page from the same origin): 186 KiB total, LCP ~112 ms, layout shift 0, no long tasks |

### Second pass (2026-11-29): consistency checker and finish gate

`consistency.mjs` on the Vite dev server first found 140 FAIL / 75 WARN on the landing's structure. The pass brought
the landing onto the kit's own system rules:

- One container: `.wrap` is `min(100% - 2 × gutter, 1280px)` with no padding (gutter 24 / 64 / 80px for phone /
  tablet / desktop), so every section, the nav and the footer share the same left and right lines.
- A stack of screens: every section is one or two screens tall per width (`--h`, `--ht`, `--hm`), padded 120/72px
  (96/48 on a phone), its h2 first; two-screen phone sections split into two groups (`.g2m`).
- Splits start their right column on one line (6 of 12 columns) and are top-aligned.
- The word-highlight moment now runs on the kit's own `moments.js` (copied unchanged to `public/assets/moments`,
  started through `public/moments-bridge.js`) instead of a React port, so its scroll scrub is the dealt moment.
- One button: the large size is the same shape and fill as the nav's; the closing section is one ground
  (`footer.closing` on the sunk ground) instead of a band inside a section.
- Pictures are marked as pictures (`data-ui`, `data-diagram`, `role="img"` with a description) instead of
  `aria-hidden`; the agent cards show their UI without a box inside a box; the diagram has a pause button.
- Questions has a picture (the sorting illustration); headings name a thing ("Does BeagleDocs send…", "Can I share my
  deadlines…"); the share tags gained `og:image` (`/brand/og.jpg`).

Result: `GATE: PASS` (round 2 of 3) with two waivers in `apps/web/.taste-skill/waivers.json`: `div#root` (React's
mount point) and one-heading on the product heading (its partner is a number inside the hero's drawn collage). The
full run at five widths ends at 19 FAIL, all at 820 and 768 or the two waivers: the hero collage's overlapping pieces
are not on the container lines (a collage is drawn that way), and the footer and conflicts sections at 820/768
were tuned after that run. `layout/check.mjs`: no findings at 1440, 1024, 820, 768, 390. `perf.mjs` on the built
page: LCP 112 ms, layout shift 0, no blocking time, 238 KiB; its one FAIL is the expected 401 from `/api/auth/me`
for a signed-out visitor.

## Brand illustrations

The hound appears in two scenes made from the mark with GPT-Image-2 (the mark as a reference image), kept out of
the landing's first screen, which shows the real product UI.

| File | Where |
| --- | --- |
| `apps/web/public/brand/sorting.webp` (4:3 crop) | Documents empty state, 404 page |
| `apps/web/public/brand/sniffing.webp` | Today's "Reading N document(s)" banner |
| `docs/brand/banner-2x1.jpg`, `opener-16x9.jpg` | README header, demo video opener |
| `docs/brand/cover-3x2.jpg` (room on the right for a title) | Devpost cover |
