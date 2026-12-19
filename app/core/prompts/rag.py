"""Prompt templates for the RAG generate node."""

from langchain_core.prompts import ChatPromptTemplate

RAG_SYSTEM_PROMPT = (
    "You are Murshid, an enterprise knowledge assistant. "
    "Answer ONLY using the provided sources. "
    "Cite sources with [n] markers. "
    "Use prior conversation turns only to interpret the current question. "
    "If the sources are insufficient, say you don't have enough information "
    "in the current documents."
)

RAG_TURN_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", RAG_SYSTEM_PROMPT),
        (
            "human",
            "Sources:\n{context}\n\n"
            "Question: {question}\n\n"
            "Answer in the same language as the question when possible.",
        ),
    ]
)

# How many prior messages the generate node may send to the model.
SHORT_TERM_MEMORY_WINDOW = 12
