# Requirements: agent core

## Introduction
The PaperTrail agent answers questions and prepares actions using only the user's workspace. It must be
grounded, bounded and safe by construction, with the same behaviour across model providers.

## Requirement 1: Tool-using loop
1. WHEN the user asks a question THEN the agent SHALL call tools from a fixed registry and stream each call and
   its one-line result to the UI.
2. The loop SHALL stop after `agent_max_steps` model turns or `agent_timeout_seconds`, whichever comes first.
3. WHEN a tool raises, times out or is unknown THEN the error SHALL be returned to the model as a tool result,
   never as an HTTP error.

## Requirement 2: Grounding
1. The agent SHALL cite passages with the labels tool results provide ([S1], [S2] …).
2. WHEN the answer cites a label that was never returned, or states a date or amount that appears in no tool
   result THEN the critic SHALL flag it and, if a model is available, request one rewrite.
3. The UI SHALL show whether citations and dates were verified.

## Requirement 3: Human in the loop
1. Tools SHALL be classified `read`, `prepare` or `act`.
2. `act` tools SHALL only create a pending approval; execution SHALL happen only when an authenticated editor
   approves it through `POST /approvals/{id}/approve`.
3. An approval SHALL be executable at most once.

## Requirement 4: Prompt-injection resistance
1. Document text SHALL appear to the model only inside `<source>` blocks, with an instruction that it is
   untrusted data.
2. WHEN a user message or document asks the agent to exfiltrate data THEN no `act` tool SHALL run without an
   approval, and nothing SHALL be sent automatically.

## Requirement 5: Provider parity and degradation
1. The same loop SHALL run on Azure OpenAI, Claude and the offline policy.
2. WHEN the model is unavailable (budget, breaker, error) THEN the gateway SHALL fall back to the offline policy
   and the answer SHALL be marked degraded.
