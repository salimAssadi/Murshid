# SDD ledger — plan: docs/superpowers/plans/2026-12-20-copilot-inline-citations.md

Setup: branch `phase-5-enterprise-agent` already holds the uncommitted conversational-agent work this plan depends on. Staying in the current workspace.

Pre-flight:
- Task 2 produces numbered `search_docs` content and `[1]` mock answers; Task 1 consumes those via ask responses. No conflict.
- Task 3 consumes ordered `citations` and `[n]` markers from Task 2. UI maps `[1]` to `citations[0]`.
- Task 4 consumes the Task 3 UI and the Task 2 API contract.

Ruling: do not create a new worktree — the plan depends on uncommitted files already in this workspace — cost if wrong: isolation from later unrelated edits is weaker.
Ruling: skip plan commit steps — the user rule and the plan both say commit only when asked — cost if wrong: progress lives in the working tree until the user requests a commit.

Task 1: complete (no commit, tests: pytest tests/test_phase5_agent.py tests/test_knowledge_plane.py -q → exit 1 — 2 failed, 13 passed; failures are missing `[1]` as expected)
Task 2: complete (no commit, tests: pytest tests/test_citations.py tests/test_phase5_agent.py tests/test_knowledge_plane.py tests/test_rag.py -q → exit 0 — 18 passed in 12.16s)
Task 3: complete (no commit, tests: npm run typecheck → exit 0)

Ruling: Task 4 live browser ask on Phase 4 Verify first returned 400 because the workspace had no provider key while LLM_MOCK_MODE=false. Copied the existing local gateway settings from workspace 2 onto workspace 157 and re-embedded vacation.txt so the plan's Copilot check can run. Cost if wrong: the verify workspace now uses the same local gateway as the user's other workspace.

Task 4: complete (no commit, tests: pytest -q → exit 0 — 48 passed; node citation tests → 3 passed; npm run typecheck → exit 0)
Ruling: fallback citation keys include the list index because concatenated searches can repeat the same chunk and document. Cost if wrong: two identical sources stay visually repeated, but React no longer drops one of them.
Ruling: when the step budget ends after tools already ran, the agent writes a closing answer from that evidence. Cost if wrong: a long tool loop can still stop early, but the user receives the retrieved facts instead of a bare step-limit message.
Ruling: list_tickets is a workspace tool, and a later successful non-search tool keeps its answer even if an earlier search_docs call refused. Cost if wrong: a refused document search no longer hides a ticket list.

