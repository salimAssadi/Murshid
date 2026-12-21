# Copilot Inline Citations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Copilot answers show readable cited text, with inline source markers and hover previews, and without tool or retrieval internals.

**Architecture:** `search_docs` returns numbered evidence to the model. The agent answer keeps `[n]` markers that map to the ordered `citations` list. Invalid markers are stripped before the message is saved. The Copilot thread renders the answer and citation tooltips, and keeps tool traces on the API payload only.

**Tech Stack:** FastAPI, existing agent loop, pytest, Next.js Copilot, `react-markdown`, existing shadcn tooltip.

**Spec:** `docs/superpowers/specs/2026-12-20-copilot-inline-citations-design.md`

## Global Constraints

- `citations[0]` is marker `[1]`. Citation order stays the `search_docs` evidence order.
- `tool_trace` and `retrieval_trace` remain stored and returned by the API.
- The chat thread does not render tool steps, retrieval traces, source score cards, or the Agent badge.
- Refusal, pending approval, and step-limit badges stay visible.
- Tests keep `LLM_MOCK_MODE=true`.
- Do not commit unless the user asks.
- No database migration.

## Review Focus

- A successful vacation question must save an answer containing `[1]` and `citations[0].filename == "vacation.txt"`.
- A saved answer must not contain a marker whose number is greater than `len(citations)`.
- A capability question must still return `citations == []` and no document refusal.
- A refused document question must still return `citations == []`.
- An answer with citations and no `[n]` markers must still expose those sources in the UI fallback row.

---

### Task 1: Failing citation-marker contract tests

**Files:**
- Modify: `tests/test_phase5_agent.py`
- Modify: `tests/test_knowledge_plane.py`

**Interfaces:**
- Consumes: existing ask helpers in those test files
- Produces: failing assertions that later tasks must satisfy

- [ ] **Step 1: Add the marker assertions**

In `tests/test_phase5_agent.py::test_vacation_question_uses_search_docs` and `tests/test_knowledge_plane.py` successful vacation ask, add:

```python
assert "[1]" in body["message"]["content"]
assert body["citations"][0]["filename"] == "vacation.txt"
import re
markers = [int(value) for value in re.findall(r"\[(\d+)\]", body["message"]["content"])]
assert all(1 <= marker <= len(body["citations"]) for marker in markers)
```

Keep the existing capability and refusal assertions that `citations == []`.

- [ ] **Step 2: Run the tests and confirm they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase5_agent.py tests/test_knowledge_plane.py -q`

Expected: FAIL because the mock agent answer does not yet contain `[1]`.

---

### Task 2: Number sources for the model and keep valid markers

**Files:**
- Create: `app/core/langgraph/citations.py`
- Modify: `app/core/langgraph/tools/registry.py`
- Modify: `app/core/prompts/agent.py`
- Modify: `app/core/langgraph/agent/nodes.py`
- Modify: `app/services/llm/mock_tools.py`
- Test: `tests/test_phase5_agent.py`
- Test: `tests/test_knowledge_plane.py`

**Interfaces:**
- Consumes: citation dicts with `filename`, `page_number`, and `snippet`
- Produces:
  - `format_numbered_sources(citations: list[dict]) -> str`
  - `strip_invalid_citation_markers(answer: str, citation_count: int) -> str`

- [ ] **Step 1: Add `app/core/langgraph/citations.py`**

`format_numbered_sources` returns one block per citation, numbered from 1:

```text
[1] vacation.txt
Employees receive 21 paid vacation days each year.
```

If `page_number` is present, the header is `[n] filename · page {page_number}`.

`strip_invalid_citation_markers` removes `[n]` when `n < 1` or `n > citation_count`, and leaves valid markers unchanged.

- [ ] **Step 2: Make `search_docs` return numbered content**

In `search_docs`, after citations are built and the search was not refused, set `content` to `format_numbered_sources(citations)`. Keep refusal content as the current refusal message and `citations = []`.

- [ ] **Step 3: Update the agent prompt and saved answer**

Add to `AGENT_SYSTEM_PROMPT`: answer in the user's language, cite document claims with `[n]` markers that match the numbered `search_docs` sources, and do not mention tool names.

In `_answer_update`, when the turn is not refused, set the saved answer to `strip_invalid_citation_markers(decision content, len(citations))`. Keep the full ordered `citations` list.

- [ ] **Step 4: Make the mock answer cite `[1]`**

In `app/services/llm/mock_tools.py`, after a successful `search_docs` observation, return a short answer that includes a fact from the observation and ends with `[1]`. Do not paste the full numbered source dump as the user-facing answer. Keep the existing vacation fact so current content assertions still pass.

- [ ] **Step 5: Run the citation tests**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase5_agent.py tests/test_knowledge_plane.py tests/test_rag.py -q`

Expected: PASS. Successful document answers contain `[1]`. Capability and refusal answers still have empty citations. `tool_trace` still contains `search_docs`.

---

### Task 3: Render inline citations and hide operator details

**Files:**
- Modify: `frontend/package.json`
- Create: `frontend/src/features/copilot/lib/cited-answer.ts`
- Create: `frontend/src/features/copilot/components/citation-marker.tsx`
- Create: `frontend/src/features/copilot/components/assistant-answer.tsx`
- Modify: `frontend/src/features/copilot/components/copilot-page.tsx`
- Modify: `frontend/src/app/dashboard/copilot/page.tsx`

**Interfaces:**
- Consumes: `ChatMessage.content` and ordered `Citation[]`
- Produces:
  - `splitCitedAnswer(content: string, citationCount: number) -> Array<{ type: "text"; value: string } | { type: "citation"; index: number }>`
  - `AssistantAnswer` renders markdown text plus citation markers

- [ ] **Step 1: Install markdown rendering**

From `frontend/`: `npm install react-markdown`

- [ ] **Step 2: Add `splitCitedAnswer`**

Split on `\[(\d+)\]`. Emit a citation part only when `1 <= index <= citationCount`. Drop invalid markers from the rendered output.

- [ ] **Step 3: Add the marker tooltip**

`CitationMarker` receives `index` and `citation`. It renders a small button labeled `[index]`. Hover, focus, and tap open the existing tooltip with filename, page when present, and snippet. The accessible name includes the filename.

- [ ] **Step 4: Render the assistant answer**

`AssistantAnswer` renders markdown for text parts and `CitationMarker` for citation parts. If `citations.length > 0` and the content has no valid marker, render a fallback row of the same markers after the answer.

Set `dir="auto"` on the answer container.

- [ ] **Step 5: Simplify the chat thread**

In `copilot-page.tsx`:
- Replace the plain answer paragraph with `AssistantAnswer`.
- Remove the Agent badge, Tool steps block, Used sources cards, and Retrieval trace details.
- Keep refusal, step-limit, and pending-approval badges, plus Approve and Reject.
- While `askMutation.isPending`, append one assistant status line: `يعمل مرشد على ردك…`.
- Update the empty state and composer placeholder to invite a normal chat question.

In `frontend/src/app/dashboard/copilot/page.tsx`, set `pageDescription` to a chat description for the active workspace, without the old greet/documents/tasks wording.

- [ ] **Step 6: Typecheck the frontend**

Run from `frontend/`: `npm run typecheck`

Expected: exit code 0.

---

### Task 4: Verify the chat thread in the browser

**Files:**
- Modify: none unless verification finds a defect

**Interfaces:**
- Consumes: running API and Copilot page
- Produces: visual confirmation of the acceptance criteria

- [ ] **Step 1: Run the backend suite**

Run: `.\.venv\Scripts\python.exe -m pytest -q`

Expected: all tests pass.

- [ ] **Step 2: Ask a document question in Copilot**

Open `/dashboard/copilot`, ask a question whose answer exists in the workspace documents.

Expected:
- The answer is readable.
- A source marker appears in the answer or in the fallback row.
- Hovering the marker shows filename, page when present, and snippet.
- Tool steps, retrieval trace, and score cards are absent.
- Approval controls still appear if a ticket is waiting.

- [ ] **Step 3: Ask a capability question**

Expected: a direct answer with no source markers and no refusal badge.
