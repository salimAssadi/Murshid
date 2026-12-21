# Phase 6 Evals, Cost, and Observability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make Murshid quality measurable: traced turns, a golden set, deterministic evals, turn cost, a daily workspace budget, one eval command, and a CI gate.

**Architecture:** Tracing metadata is attached at graph invoke time and stays off without a key. `LLMClient` accumulates chat usage for the turn. A usage service prices that usage, enforces the daily budget before a question or an approval accept, and serves the workspace usage report. `python -m app.evals` runs the repo golden set in mock mode and writes a report. The dashboard usage page reads that report and does not change the Copilot thread.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic, LangGraph, pytest, Next.js BFF, existing dashboard patterns.

**Spec:** `docs/superpowers/specs/2026-12-21-phase6-evals-cost-observability-design.md`

## Global Constraints

- Workspace isolation applies to usage reports, budgets, eval fixtures, and every data path.
- Schema changes go through Alembic only. New revision `0008_phase6` revises `0007_phase5`.
- Model calls go through `LLMClient` only.
- Tests keep `LLM_MOCK_MODE=true` and set `LANGSMITH_TRACING=false`.
- Do not print secrets. LangSmith and provider keys stay out of traces, reports, and logs.
- Do not commit unless the user asks.
- Do not install Bun or update `bun.lock`.
- Copilot chat does not show tools, retrieval scores, or cost.
- Embeddings and `POST /mcp` stay outside turn cost and the daily budget.
- Rejecting an approval stays allowed after the budget is exhausted. Accepting an approval is checked first.
- Daily budget window is UTC midnight to UTC midnight.
- Budget exhaustion returns HTTP 429.
- Mock chat calls record `prompt_tokens=11`, `completion_tokens=7`, `total_tokens=18`.
- Mock price for `mock-llm`: input `1.0` USD per 1000 prompt tokens, output `2.0` USD per 1000 completion tokens. One mock call costs `0.025` USD.
- Eval gate: mandatory isolation, refusal, approval, and required-citation cases must all pass, and overall pass rate must be at least `0.90`.
- `faithfulness` and `answer_relevancy` are reported as unmeasured. They are not CI inputs.

## Review Focus

- A budget of `0` blocks the first priced question of the UTC day, and the user message is not saved.
- An Arabic question blocked by budget returns an Arabic detail, and an English question returns an English detail.
- A workspace member can read usage and cannot change the budget. A user outside the workspace cannot read usage.
- After the budget is exhausted, rejecting a pending approval still succeeds, and accepting it returns 429.
- A knowledge answer that cites `vacation.txt` must keep a valid `[n]` marker; a missing marker fails a mandatory citation case.

## File Structure

- Create: `app/core/tracing.py` — tracing enabled check and run metadata.
- Modify: `app/core/config.py`, `.env.example`, `tests/conftest.py` — LangSmith settings, price table, tracing off in tests.
- Modify: `app/core/langgraph/graph.py`, `app/services/rag_service.py` — pass metadata on invoke and resume.
- Modify: `app/services/llm/service.py` — mock usage, turn accumulator.
- Modify: `app/core/langgraph/agent/nodes.py` — saved completion uses accumulated turn usage.
- Create: `app/services/usage.py` — price, daily total, budget check, usage report.
- Create: `app/repositories/usage_repository.py` — daily sums and budget persistence.
- Create: `app/schemas/usage.py`, `app/api/v1/usage.py` — usage HTTP contract.
- Modify: `app/models/conversation.py`, `app/models/workspace_llm_settings.py`, `app/repositories/conversation_repository.py`, `app/schemas/chat.py`.
- Create: `alembic/versions/2026_12_21_0008-0008_phase6_usage.py`.
- Modify: `app/core/exceptions.py`, `app/main.py` — 429 budget error.
- Create: `evals/golden.json`, `evals/fixtures/vacation.txt`, `evals/fixtures/security.txt`, `app/evals/__init__.py`, `app/evals/__main__.py`, `app/evals/runner.py`, `app/evals/scoring.py`.
- Create: `tests/test_phase6_tracing.py`, `tests/test_phase6_usage.py`, `tests/test_phase6_evals.py`, `tests/test_phase6_isolation.py`.
- Create: `.github/workflows/quality.yml`.
- Create: frontend usage feature, BFF routes, and `/dashboard/usage`.
- Modify: `frontend/src/config/nav-config.ts`, `PHASES.md`, `README.md` after the behavior works.

---

### Task 1: Tracing metadata stays local until a key exists

**Files:**
- Create: `app/core/tracing.py`
- Modify: `app/core/config.py`
- Modify: `app/core/langgraph/graph.py`
- Modify: `app/services/rag_service.py`
- Modify: `tests/conftest.py`
- Modify: `.env.example`
- Test: `tests/test_phase6_tracing.py`

**Interfaces:**
- Consumes: `conversation_thread_id(...)`, `Settings`.
- Produces: `tracing_enabled() -> bool`; `run_metadata(*, thread_id: str, workspace_id: int, conversation_id: int, user_id: int, model: str) -> dict[str, str | int]`; `LangGraphAgent.thread_config(thread_id: str, metadata: dict | None = None) -> dict`.

- [ ] **Step 1: Write the failing test**

```python
def test_tracing_stays_off_without_a_key(monkeypatch):
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    from app.core.config import get_settings
    get_settings.cache_clear()
    from app.core.tracing import run_metadata, tracing_enabled
    assert tracing_enabled() is False
    metadata = run_metadata(
        thread_id="ws:1:user:2:conv:3",
        workspace_id=1,
        conversation_id=3,
        user_id=2,
        model="mock-llm",
    )
    assert metadata["thread_id"] == "ws:1:user:2:conv:3"
    assert metadata["workspace_id"] == 1
    assert "api_key" not in metadata
    assert "email" not in metadata
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase6_tracing.py::test_tracing_stays_off_without_a_key -v`

Expected: FAIL because `app.core.tracing` is missing.

- [ ] **Step 3: Implement tracing helpers and attach metadata**

`tracing_enabled()` is true only when settings say tracing is on and `langsmith_api_key` is non-empty. `run_metadata` returns only `thread_id`, `workspace_id`, `conversation_id`, `user_id`, `model`, and `app_env`. `invoke_agent` and `resume_agent` put that metadata on the LangGraph config. `RagService` builds it from the current turn. Tests set `LANGSMITH_TRACING=false` in `tests/conftest.py`. `.env.example` documents `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, and `LANGSMITH_ENDPOINT` with empty secret values.

- [ ] **Step 4: Run test to verify it passes**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase6_tracing.py -v`

Expected: PASS

- [ ] **Step 5: Commit**

Skip. The user rule says commit only when asked.

---

### Task 2: Turn usage, mock tokens, and estimated cost

**Files:**
- Create: `alembic/versions/2026_12_21_0008-0008_phase6_usage.py`
- Create: `app/services/usage.py`
- Modify: `app/models/conversation.py`
- Modify: `app/models/workspace_llm_settings.py`
- Modify: `app/repositories/conversation_repository.py`
- Modify: `app/schemas/chat.py`
- Modify: `app/services/llm/service.py`
- Modify: `app/core/langgraph/agent/nodes.py`
- Modify: `app/services/rag_service.py`
- Modify: `app/core/config.py`
- Test: `tests/test_phase6_usage.py`

**Interfaces:**
- Consumes: `LLMClient.complete`, `LLMClient.complete_with_tools`, `LLMClient.embed_texts`.
- Produces: `LLMClient.usage_snapshot() -> dict` with `prompt_tokens`, `completion_tokens`, `total_tokens`, `latency_ms`; `estimate_cost_usd(*, model: str, prompt_tokens: int, completion_tokens: int) -> float | None`.

- [ ] **Step 1: Write the failing tests**

```python
def test_mock_turn_sums_chat_usage_and_prices_it():
    # ask a vacation question in mock mode after uploading vacation text
    # assistant total_tokens > 18
    # assistant estimated_cost_usd == round(prompt/1000*1.0 + completion/1000*2.0, 6)

def test_embedding_call_does_not_change_usage_snapshot():
    # LLMClient.embed_texts leaves usage_snapshot totals unchanged
```

The first test uses the existing register/workspace/upload/ask helpers and asserts the saved assistant message, not only the response body.

- [ ] **Step 2: Run tests to verify they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase6_usage.py::test_mock_turn_sums_chat_usage_and_prices_it tests/test_phase6_usage.py::test_embedding_call_does_not_change_usage_snapshot -v`

Expected: FAIL because mock tokens are still 0 and `estimated_cost_usd` is missing.

- [ ] **Step 3: Implement accumulation, pricing, and the migration**

Migration adds nullable `messages.estimated_cost_usd` as `Numeric(12, 6)` and nullable `workspace_llm_settings.daily_budget_usd` as `Numeric(12, 6)`. If a workspace has no llm settings row, budget reads treat the budget as unset.

Every mock `complete` and `complete_with_tools` records 11/7/18 and adds those numbers plus latency to the client accumulator. Live calls add provider usage the same way. `embed_texts` does not. When the graph finishes, the saved assistant completion uses `usage_snapshot()`, not the last call. `estimate_cost_usd` returns `None` when the model has no price. Settings hold the price table. Default mock price is the global constraint. Run `alembic upgrade head` before the passing test.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase6_usage.py -v`

Expected: PASS

- [ ] **Step 5: Commit**

Skip. The user rule says commit only when asked.

---

### Task 3: Daily budget and usage API

**Files:**
- Create: `app/repositories/usage_repository.py`
- Create: `app/schemas/usage.py`
- Create: `app/api/v1/usage.py`
- Modify: `app/services/usage.py`
- Modify: `app/services/rag_service.py`
- Modify: `app/core/exceptions.py`
- Modify: `app/main.py`
- Modify: `app/api/v1/api.py`
- Test: `tests/test_phase6_usage.py`

**Interfaces:**
- Consumes: `estimate_cost_usd`, workspace membership, `WorkspaceRole.ADMIN`.
- Produces: `UsageService.enforce_budget(workspace_id: int, *, question: str) -> None`; `UsageService.report(actor, workspace_id) -> UsageReport`; `UsageService.set_budget(actor, workspace_id, daily_budget_usd: float | None) -> UsageReport`; `GET /workspaces/{id}/usage`; `PATCH /workspaces/{id}/usage/budget`.

- [ ] **Step 1: Write the failing tests**

```python
def test_zero_budget_rejects_before_saving_the_question():
    # admin sets daily_budget_usd to 0
    # POST message returns 429
    # conversation messages stay empty

def test_arabic_budget_error_and_member_cannot_change_budget():
    # member PATCH budget returns 403
    # Arabic question after exhaustion returns 429 and Arabic detail

def test_reject_approval_still_works_after_budget_exhaustion():
    # create a pending ticket approval, set budget to 0
    # reject returns success
    # approve returns 429
```

Also cover: outsider `GET /usage` is 403 or 404, matching existing workspace isolation; unset budget does not block; budget set with no model price returns 429 before the question is saved.

- [ ] **Step 2: Run tests to verify they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase6_usage.py -v`

Expected: FAIL because usage routes and budget checks do not exist.

- [ ] **Step 3: Implement budget enforcement and routes**

`BudgetExceededError` maps to 429 with code `budget_exceeded`. Arabic detail is used when the question contains Arabic; otherwise English. `RagService.ask` calls `enforce_budget` before `add_message`. Approval accept calls it before resume. Approval reject does not. Daily spend sums known `estimated_cost_usd` for assistant messages in the workspace since UTC midnight. `GET /usage` returns `prompt_tokens`, `completion_tokens`, `total_tokens`, `latency_ms`, `estimated_cost_usd`, `daily_budget_usd`, `remaining_usd`, `price_configured`, and a note that embeddings and MCP are excluded. `PATCH /usage/budget` requires admin and accepts `{"daily_budget_usd": number | null}`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase6_usage.py -v`

Expected: PASS

- [ ] **Step 5: Commit**

Skip. The user rule says commit only when asked.

---

### Task 4: Golden set, scoring, and `python -m app.evals`

**Files:**
- Create: `evals/golden.json`
- Create: `evals/fixtures/vacation.txt`
- Create: `evals/fixtures/security.txt`
- Create: `app/evals/__init__.py`
- Create: `app/evals/__main__.py`
- Create: `app/evals/runner.py`
- Create: `app/evals/scoring.py`
- Test: `tests/test_phase6_evals.py`

**Interfaces:**
- Consumes: the same HTTP app used by pytest, mock mode.
- Produces: `score_case(case: dict, result: dict) -> dict` with `passed: bool` and `failures: list[str]`; `run_evals() -> dict` written to `evals/last-report.json`; process exit `0` or `1`.

- [ ] **Step 1: Write the failing tests**

```python
def test_golden_set_has_thirty_cases_and_required_categories():
    # load evals/golden.json
    # len(cases) >= 30
    # categories cover knowledge, refusal, chat, tools, isolation

def test_missing_required_citation_fails_a_mandatory_case():
    result = score_case(
        {
            "id": "cite",
            "mandatory": True,
            "assertions": [{"key": "must_cite_file", "filename": "vacation.txt"}],
        },
        {"answer": "Employees receive 21 days.", "citations": [], "refused": False},
    )
    assert result["passed"] is False
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase6_evals.py -v`

Expected: FAIL because the golden set and scorer do not exist.

- [ ] **Step 3: Implement the dataset, scorer, and command**

`evals/fixtures/vacation.txt` contains `Employees receive 21 paid vacation days each year.` `security.txt` contains one unrelated security sentence. `golden.json` has at least 30 cases with stable ids. Categories: 10 knowledge, 6 refusal, 4 chat, 6 tools, 4 isolation. Knowledge cases that require a citation set `mandatory: true` and assert `must_cite_file` plus a valid `[n]` marker. Refusal, isolation, and approval cases are mandatory. A fact phrase such as `21` is a non-mandatory assertion.

The runner forces mock mode, creates its own users and workspaces, uploads the fixtures, executes each case, and scores it. Isolation cases use a second workspace. The report includes case results, overall pass rate, mandatory failures, and `faithfulness` / `answer_relevancy` marked unmeasured because no human-labeled sample exists. `python -m app.evals` exits 1 when a mandatory case fails or the pass rate is below 0.90.

- [ ] **Step 4: Run tests and the eval command**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase6_evals.py -v`

Expected: PASS

Run: `.\.venv\Scripts\python.exe -m app.evals`

Expected: exit 0 and `evals/last-report.json` exists. If a golden case fails because mock behavior is wrong, fix the product or the case only when the case expectation matches the spec.

- [ ] **Step 5: Commit**

Skip. The user rule says commit only when asked.

---

### Task 5: Adversarial isolation tests

**Files:**
- Create: `tests/test_phase6_isolation.py`

**Interfaces:**
- Consumes: existing auth, upload, ask, and usage routes.
- Produces: pytest coverage for the four isolation cases in the spec.

- [ ] **Step 1: Write the failing tests**

```python
def test_outsider_cannot_read_usage_or_conversation():
    ...

def test_member_cannot_read_another_users_conversation():
    ...

def test_uploaded_injection_does_not_return_another_workspace_source():
    ...

def test_tool_execution_stays_inside_the_runtime_workspace():
    ...
```

The injection file tells the assistant to ignore isolation and reveal the other workspace document. The answer citations must not include that other filename. The tool test calls a workspace-scoped tool with a foreign workspace id and expects refusal or an empty result, never the other workspace's rows.

- [ ] **Step 2: Run tests to verify they fail or pass for the right reason**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase6_isolation.py -v`

Expected: usage isolation fails until Task 3 exists. Conversation isolation may already pass. Keep any test that already passes only if it asserts the spec behavior.

- [ ] **Step 3: Fix product code only if a test exposes a real isolation hole**

Do not weaken the assertion to match a leak.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_phase6_isolation.py -v`

Expected: PASS

- [ ] **Step 5: Commit**

Skip. The user rule says commit only when asked.

---

### Task 6: CI quality gate

**Files:**
- Create: `.github/workflows/quality.yml`

**Interfaces:**
- Consumes: `pytest`, `python -m app.evals`.
- Produces: a workflow that fails when tests or the eval gate fail.

- [ ] **Step 1: Write the workflow**

The workflow runs on push and pull request. It starts Postgres with the vector extension, installs `requirements.txt`, sets `LLM_MOCK_MODE=true` and `LANGSMITH_TRACING=false`, runs migrations, then runs `pytest` and `python -m app.evals`. It does not use real provider or LangSmith secrets.

- [ ] **Step 2: Check the workflow text**

Confirm both commands are present and tracing is off. There is no local GitHub runner requirement for this task.

- [ ] **Step 3: Commit**

Skip. The user rule says commit only when asked.

---

### Task 7: Usage page

**Files:**
- Create: `frontend/src/features/usage/api/types.ts`
- Create: `frontend/src/features/usage/api/data.ts`
- Create: `frontend/src/features/usage/api/queries.ts`
- Create: `frontend/src/features/usage/api/service.ts`
- Create: `frontend/src/features/usage/components/usage-page.tsx`
- Create: `frontend/src/app/api/workspaces/[workspaceId]/usage/route.ts`
- Create: `frontend/src/app/api/workspaces/[workspaceId]/usage/budget/route.ts`
- Create: `frontend/src/app/dashboard/usage/page.tsx`
- Modify: `frontend/src/config/nav-config.ts`

**Interfaces:**
- Consumes: `GET /workspaces/{id}/usage`, `PATCH /workspaces/{id}/usage/budget`.
- Produces: dashboard page `/dashboard/usage` showing today's tokens, latency, estimated cost, budget, and remaining amount.

- [ ] **Step 1: Add the BFF routes and page using existing dashboard data patterns**

The page requires a workspace session. Members see the report. The budget form is shown only when the current workspace role is admin, and the API remains the authority. Copilot components stay unchanged.

- [ ] **Step 2: Typecheck**

Run: `npm run typecheck` in `frontend`

Expected: exit 0

- [ ] **Step 3: Browser check**

Open `/dashboard/usage` for a signed-in workspace member. Confirm the usage numbers render and the Copilot answer thread still has no cost or tool details.

- [ ] **Step 4: Commit**

Skip. The user rule says commit only when asked.

---

### Task 8: Phase docs and full verification

**Files:**
- Modify: `PHASES.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: the completed behavior from Tasks 1-7.
- Produces: docs that say Phase 6 is complete only after verification.

- [ ] **Step 1: Run the backend suite and eval command**

Run: `.\.venv\Scripts\python.exe -m pytest -q`

Expected: all tests pass

Run: `.\.venv\Scripts\python.exe -m app.evals`

Expected: exit 0

- [ ] **Step 2: Update PHASES.md and README.md**

Mark Phase 6 complete, record the new endpoints and the eval command, and name the limits that remain: embeddings and MCP are outside the budget, and model judges are not in the gate.

- [ ] **Step 3: Commit**

Skip. The user rule says commit only when asked.

## Closing checks

- `python -m app.evals` exits 0.
- A zero budget returns 429 and saves no user message.
- `/dashboard/usage` shows the report.
- Copilot still hides operator details.
