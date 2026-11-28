# Design system

Polished with the **tasteskill 2.5** frontend skill (`design-taste-frontend`, installed in `.agents/skills`, kept out
of git). Its choices are *dealt* by its scripts, not picked by taste; each deal is recorded in
`apps/web/.taste-skill/history.json` and `layout-history.json`.

## The deal

| | Choice | Why it fits |
| --- | --- | --- |
| Kind | software (AI) | PaperTrail sells its own app |
| Palette | `swap-pastels`: cool putty ground `#c3d7e5`, deep teal accent `#0f5257`, ink `#141414` | Calm, paper-and-ink feel for a document tool; replaces the old violet (the skill bans violet) |
| Dark grade | the palette's inverse tokens (`#141414` ground, putty accent) | Software may offer a dark grade, chosen by a click |
| Type | Geist + Geist Mono, display weight 500, tracking −3.5% / −4.5% | Precise, technical, plain; replaces Fraunces + Inter (Inter is on the skill's banned list) |
| Radius | soft (20 / 12 / 8, buttons 10) | Default for software |
| Buttons | solid: one filled teal primary, one outlined secondary, a quiet text button for tools | One button family |
| Nav / footer / close | mega nav, column footer, word close inside `footer.closing` | Dealt |
| Mark | initial: “P” on an ink rounded square (also the favicon) | Dealt; replaces the Halloween ghost |
| Hero | triptych: headline · collage of product pieces (3 sets, 2.8 s, pause button) · one large button | Dealt; the collage shows real PaperTrail UI, not a mood picture |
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

Not run: the skill's `gate.mjs` and `consistency.mjs`, which assume a static page built from the kit's
`starter.html`. The landing is a React route, so those checks would mostly measure the kit's own markup
conventions rather than the page.
