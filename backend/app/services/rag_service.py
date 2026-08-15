"""Conversational RAG pipeline.

Built with plain LangChain Expression Language (LCEL) runnables rather than
the old `langchain.chains.create_history_aware_retriever` /
`create_retrieval_chain` helpers — those lived in the `langchain.chains`
module, which no longer ships in modern LangChain (1.x). LCEL is the
current, actively-maintained way to compose this kind of pipeline and gives
us full control over what gets sent to the LLM.

Pipeline:
  1. Condense step: if there's prior chat history, ask the LLM to rewrite the
     latest user message into a standalone search query. Skipped when there's
     no history yet (saves a call on the first turn).
  2. Retrieve: run the standalone query against the session's vector store.
  3. Generate: answer strictly from the retrieved context + chat history.
"""

import logging

from langchain_core.documents import Document
from langchain_core.messages import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.vectorstores import VectorStore

from app.core.config import get_settings
from app.services.llm_service import get_llm

logger = logging.getLogger(__name__)

_CONDENSE_SYSTEM_PROMPT = (
    "Given a chat history and the latest user message, rewrite the latest "
    "message into a standalone search query that captures the user's intent "
    "without needing the chat history to understand it. "
    "Do NOT answer the question. Return ONLY the rewritten query, nothing else."
)

_ANSWER_SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions strictly using the "
    "provided website context below. If the answer isn't contained in the "
    "context, say you don't have enough information from this website to "
    "answer — do not make things up.\n\n"
    "Context:\n{context}"
)


def _condense_question(llm, chat_history: list[BaseMessage], user_input: str) -> str:
    if not chat_history:
        return user_input

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", _CONDENSE_SYSTEM_PROMPT),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ]
    )
    chain = prompt | llm | StrOutputParser()
    return chain.invoke({"chat_history": chat_history, "input": user_input}).strip()


def _format_docs(docs: list[Document]) -> str:
    return "\n\n".join(doc.page_content for doc in docs)


def generate_answer(
    vector_store: VectorStore,
    chat_history: list[BaseMessage],
    user_input: str,
) -> tuple[str, list[Document]]:
    """Run the full condense -> retrieve -> generate pipeline for one turn.

    Returns:
        (answer_text, source_documents)
    """
    settings = get_settings()
    llm = get_llm()

    standalone_query = _condense_question(llm, chat_history, user_input)
    logger.debug("Standalone query: %s", standalone_query)

    retriever = vector_store.as_retriever(
        search_kwargs={"k": settings.MAX_RETRIEVED_CHUNKS}
    )
    source_docs = retriever.invoke(standalone_query)

    answer_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", _ANSWER_SYSTEM_PROMPT),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ]
    )
    answer_chain = answer_prompt | llm | StrOutputParser()
    answer = answer_chain.invoke(
        {
            "context": _format_docs(source_docs),
            "chat_history": chat_history,
            "input": user_input,
        }
    )
    return answer, source_docs
