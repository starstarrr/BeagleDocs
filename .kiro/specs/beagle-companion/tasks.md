# Tasks: beagle companion

- [x] 1. `companion/state.ts`: `resolveState`, `traceStatus`, `isDrag`, `nearestCorner`, `PetDetector` + unit tests _(Req 1.1–1.3, 1.7, 3.2, 3.3, 3.5, 3.6)_
- [x] 2. `companion/agentBus.ts` and `companion/prefs.ts` _(Req 3.3, 3.5, 3.9)_
- [x] 3. Assets: cut out the mark pose to alpha WebP in `public/companion/`; `companion/manifest.ts` _(Req 4.1–4.3, 4.5)_
- [x] 4. `BeagleAvatar` + collapsed trace in `AgentPanel` (status line button, avatar on answers, beagle in panel header); publish to `agentBus` _(Req 1, 2)_
- [x] 5. `Companion.tsx`: states, click / keyboard toggle, drag + corner snap, petting, conflict bubble; mount lazily in `Layout` with panel-aware placement _(Req 3)_
- [x] 6. CSS motions, glyphs, bubble; reduced motion check _(Req 4.4)_
- [x] 7. Settings switch "Show the beagle companion" _(Req 3.9)_
- [x] 8. Chinese strings in `lib/zh.ts` _(Req 5)_
- [x] 9. UI tests (toggle, drag is not a click, petting does not toggle, trace collapsed by default) _(Non-functional)_
- [x] 10. `npm run lint && npm run typecheck && npm test -- --run && npm run build` in `apps/web`; check in the browser at desktop and phone width, light and dark
- [x] 11. Dedicated poses for listening, hover, found, alert, sleeping; swap in through `manifest.ts` _(Req 4.2, 4.3)_

## Notes from implementation

- Browser check (1440 px and 390 px, demo workspace): the beagle peeks in beside the open panel; the bubble
  appears for the 10-days-short chain; the trace stays collapsed and the answer shows a green "verified" dot;
  below 1280 px it hides while the panel is open; no console errors. Dark theme not yet checked by eye.
- Changed after the browser check:
  - Req 3.3: a standing conflict kept the beagle in `alert` all session and hid every other state. Priority is now
    error > sniffing > found > undismissed conflict > listening > hover > sleeping, and a dismissed conflict
    stops the alert.
  - Req 5.2: the bubble first showed the full conflict sentence (about 250 characters). It now says
    "I found deadlines that can't all be met." and "Ask how to fix" sends the full sentence to the agent.
  - `--elev` is not a token; the bubble uses `--bg-elev`.
- The companion is a 5.6 KB lazy chunk.
- Task 11: five poses made as gpt-image-2 edits of `docs/brand/mark-1536.png` through Oil Motion (one call each,
  prompts in `brand-candidates/companion/*.txt`), cut out with `brand-candidates/companion/cut_poses.py` using one
  shared lower-left crop so the dog never jumps between states. Six 192 px WebP poses, 39 KB total (budget
  400 KB), preloaded after mount. `sniffing` reuses the idle face with the sniff motion. A manifest test fails if
  a state points at a missing file or a pose file is shipped unused.
- Checked headless (`brand-candidates/companion/check.mjs`, Chrome DevTools protocol): all six poses load in light
  and dark, the conflict bubble and accessible name are right, no console errors. Dark theme confirmed by eye.
