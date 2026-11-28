# Demo video script (target 2:45)

**0:00–0:15 · Hook.** Haunted theme on the landing page.
"Every student has a deadline buried in a PDF they skimmed once. PaperTrail finds those deadlines, connects
them across documents and warns you before one becomes impossible."

**0:15–0:35 · One click.** Click *Try the live demo*. Documents page: seven files reading at once (scholarship
guide, a professor's email, co-op offer, study-permit notice, tuition statement, syllabus, a forwarded copy).
"No sign-up. Each file is parsed, chunked, embedded and searched by a C++ engine we wrote for this."

**0:35–1:05 · The hero moment.** Today page, red conflict card:
"The scholarship is due in 16 days. That looks fine, until PaperTrail connects it to Dr. Chen's email, a
*different* document, where she says she needs three weeks to write the reference letter. Critical-path analysis
says this chain is 10 days short. Today, not the night before." Click the document chip: the evidence viewer
highlights the exact sentence.

**1:05–1:45 · The agent.** Open *Ask PaperTrail* → "What do I need to do in the next two weeks?" Show the trace:
planning with the dependency graph, checking conflicts, searching documents. Answer with [S1] citations and the
"Citations and dates verified" badge. Then "Draft an email asking Dr. Chen…" → approval card → Approve → it opens
in the mail app. "Anything that leaves PaperTrail waits for me."

**1:45–2:05 · Timeline + graph.** Timeline bars from latest start to due date, critical path outlined; context
graph showing the scholarship program linking two documents.

**2:05–2:35 · How it's built (Frankenstein).** Quick cuts: `.kiro/specs` + hooks firing on save; Kiro CLI
implementing the temporal engine from its spec; C++ ptcore + Hypothesis parity tests (the FMA bug); Azure
Container Apps + Key Vault + managed identity; eval report (hybrid Recall@3 0.93 vs 0.87 for either retriever alone).

**2:35–2:45 · Close.** "PaperTrail: never get haunted by your paperwork." Show the URL.

Recording tips: 1440x900 window, Haunted theme, browser zoom 110%, hide bookmarks, record narration separately.
