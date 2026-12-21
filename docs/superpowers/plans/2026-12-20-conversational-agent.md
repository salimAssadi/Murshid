# Conversational Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every chat turn enters one tool-calling agent, and workspace documents are reached only through `search_docs`.

**Architecture:** LangGraph keeps the bounded loop, step limit, and HITL interrupt. The keyword router and the direct RAG branch leave the product path. `LLMClient.complete_with_tools` is the only model gateway. Mock mode uses a deterministic tool-calling double behind `mock_mode`.

**Tech Stack:** FastAPI, LangGraph, LangChain `bind_tools`, existing Knowledge Plane, Next.js Copilot.

**Spec:** `docs/superpowers/specs/2026-12-20-conversational-agent-design.md`

## Global Constraints

- No product-path route decision from keyword lists in the user message.
- `LLMClient` remains the only model gateway.
- Workspace membership is re-checked inside every tool.
- Tests keep `LLM_MOCK_MODE=true`.
- Live refusal uses `rag_min_dense_score = 0.25`. Mock keeps the zero lexical-overlap refusal.
- New assistant messages store `route="agent"`.
- Do not commit unless the user asks.

## Review Focus

- Arabic capability questions must answer without document refusal.
- A document question must call `search_docs` and return citations plus a retrieval trace.
- An out-of-knowledge question must refuse after search and must not invent facts.
- A refused `search_docs` may be retried once, then the turn ends with the refusal message if no other legitimate answer exists.
- Ticket approval, workspace isolation, Store recall, and the step limit must keep working.

---

### Task 1: Failing contract tests

**Files:**
- Modify: `tests/test_phase5_agent.py`
- Modify: `tests/test_knowledge_plane.py`
- Modify: `tests/test_rag.py`

**Interfaces:**
- Consumes: current ask API
- Produces: failing assertions for `route == "agent"`, `search_docs` in `tool_trace`, and Arabic capability answers

- [ ] Replace keyword-router unit tests with agent contract tests.
- [ ] Run `pytest tests/test_phase5_agent.py tests/test_knowledge_plane.py tests/test_rag.py -q` and confirm the new assertions fail.

### Task 2: Tool contracts and model gateway

**Files:**
- Modify: `app/core/langgraph/tools/__init__.py`
- Modify: `app/core/langgraph/tools/registry.py`
- Modify: `app/services/llm/service.py`
- Create: `app/services/llm/mock_tools.py`
- Modify: `app/core/prompts/agent.py`
- Modify: `app/core/config.py`

**Interfaces:**
- Produces: `TOOL_SPECS`, `LLMClient.complete_with_tools(...)`, `rag_min_dense_score`

- [ ] Add tool name, description, and JSON schema for every tool.
- [ ] Add live `bind_tools` calling and a mock double that returns either one tool call or a final answer.
- [ ] Reject unknown tools and empty required arguments in `execute_tool`.

### Task 3: Agent loop replaces the router

**Files:**
- Modify: `app/core/langgraph/agent/graph.py`
- Modify: `app/core/langgraph/agent/nodes.py`
- Modify: `app/core/langgraph/agent/state.py`
- Modify: `app/core/langgraph/graph.py`
- Delete product use of: `app/core/langgraph/router.py`
- Modify: `app/services/rag_service.py`

**Interfaces:**
- Consumes: `complete_with_tools`, `execute_tool`
- Produces: graph `START → agent → tools → agent`, assistant `route="agent"`

- [ ] Remove greet/knowledge/task branching from the compiled graph.
- [ ] Copy citations and retrieval trace from the last `search_docs` observation.
- [ ] After a refused search, allow one retry, then force the refusal message if the turn has no other legitimate answer.

### Task 4: Retrieval usable by the tool

**Files:**
- Modify: `app/services/knowledge_plane.py`
- Modify: `app/repositories/chunk_repository.py`
- Modify: `app/services/llm/service.py`

**Interfaces:**
- Consumes: conversation messages for rewrite
- Produces: Arabic-capable tokenization; live dense refusal rule; mock overlap refusal unchanged

- [ ] Accept Arabic letters in sparse search, overlap, and mock embeddings.
- [ ] Apply the live dense-score refusal rule only when `mock_mode` is false.

### Task 5: Copilot and docs

**Files:**
- Modify: `frontend/src/features/copilot/components/copilot-page.tsx`
- Modify: `README.md`
- Modify: `PHASES.md`

- [ ] Show the `Agent` badge and keep old badges for historical messages.
- [ ] Run the full pytest suite.
- [ ] Verify Copilot in the browser for greeting, capability question, and a document question if the local servers are up.
