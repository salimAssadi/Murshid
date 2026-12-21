"""Agent Runtime: thread memory, isolation, and retrieval query shaping."""

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver

from app.core.langgraph.context import RagRuntimeContext
from app.core.langgraph.rag import build_rag_graph
from app.core.langgraph.threads import conversation_thread_id
from app.services.knowledge_plane import KnowledgeResult, RankedEvidence, rewrite_query
from app.services.llm.service import LLMClient


class _FakeKnowledge:
    def retrieve(self, *, workspace_id, question, messages, top_k, llm):
        evidence = [
            RankedEvidence(
                chunk_id=11,
                document_id=7,
                filename="vacation.txt",
                page_number=1,
                snippet="Employees receive 21 paid vacation days each year.",
                content=(
                    "Murshid vacation policy. Employees receive 21 paid vacation days "
                    "each year. Requests must be approved by a manager."
                ),
                dense_score=0.9,
                sparse_score=0.4,
                rrf_score=0.03,
                rerank_score=0.8,
                lexical_overlap=0.6,
            )
        ]
        rewritten = rewrite_query(question, messages, llm)
        return KnowledgeResult(
            original_query=question,
            rewritten_query=rewritten,
            decision="generate",
            refused=False,
            evidence=evidence,
            candidates=[
                {
                    "chunk_id": 11,
                    "document_id": 7,
                    "filename": "vacation.txt",
                    "page_number": 1,
                    "snippet": evidence[0].snippet,
                    "dense_score": 0.9,
                    "sparse_score": 0.4,
                    "rrf_score": 0.03,
                    "rerank_score": 0.8,
                    "lexical_overlap": 0.6,
                }
            ],
        )


def _runtime() -> RagRuntimeContext:
    return RagRuntimeContext(
        workspace_id=1,
        user_id=2,
        conversation_id=3,
        top_k=5,
        llm=LLMClient(),
        chunks=None,  # type: ignore[arg-type]
        knowledge=_FakeKnowledge(),  # type: ignore[arg-type]
    )


def test_conversation_thread_id_is_tenant_scoped() -> None:
    thread_id = conversation_thread_id(workspace_id=9, user_id=4, conversation_id=12)
    assert thread_id == "ws:9:user:4:conv:12"
    assert len(thread_id) < 255


def test_retrieval_query_uses_previous_user_turn() -> None:
    query = rewrite_query(
        "Who must approve them?",
        [
            HumanMessage(content="How many vacation days do employees get?"),
            HumanMessage(content="Who must approve them?"),
        ],
        LLMClient(),
    )
    assert "How many vacation days" in query
    assert "Who must approve them?" in query


def test_standalone_follow_up_does_not_inherit_previous_query() -> None:
    query = rewrite_query(
        "What is the CEO personal phone number?",
        [
            HumanMessage(content="How many vacation days do employees get?"),
            HumanMessage(content="What is the CEO personal phone number?"),
        ],
        LLMClient(),
    )
    assert query == "What is the CEO personal phone number?"


def test_checkpointer_keeps_memory_inside_one_thread() -> None:
    graph = build_rag_graph(checkpointer=InMemorySaver())
    context = _runtime()
    thread_a = {"configurable": {"thread_id": "ws:1:user:2:conv:3"}}
    thread_b = {"configurable": {"thread_id": "ws:1:user:2:conv:99"}}

    graph.invoke(
        {
            "question": "How many vacation days do employees get?",
            "messages": [HumanMessage(content="How many vacation days do employees get?")],
        },
        thread_a,
        context=context,
    )
    graph.invoke(
        {
            "question": "Who must approve them?",
            "messages": [HumanMessage(content="Who must approve them?")],
        },
        thread_a,
        context=context,
    )

    state_a = graph.get_state(thread_a).values
    messages_a = state_a["messages"]
    assert len(messages_a) == 4
    assert "How many vacation days" in str(messages_a[0].content)
    assert "Who must approve them?" in str(messages_a[2].content)
    assert "vacation" in state_a["retrieval_query"]

    graph.invoke(
        {
            "question": "How many vacation days do employees get?",
            "messages": [HumanMessage(content="How many vacation days do employees get?")],
        },
        thread_b,
        context=context,
    )
    messages_b = graph.get_state(thread_b).values["messages"]
    assert len(messages_b) == 2
