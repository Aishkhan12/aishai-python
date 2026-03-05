"""RAG pipeline: retrieve from vector store + generate with LLM. Supports user memory and conversation."""

from typing import List, Optional, Tuple

from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain_community.vectorstores import Chroma

from app.config import settings
from app.core.embeddings import get_embeddings
from app.core.llm import get_llm
from app.services.vector_store import add_documents_to_store
from app.services.web_search import search_web

PROMPT_TEMPLATE = """Use the following context to answer the question in 1-3 short sentences. Be concise.
Answer in Hinglish (mix of Hindi and English) unless the user clearly asks for a different language.

Context from knowledge base:
{context}

Question: {question}

Short answer:"""

PROMPT_WITH_USER_CONTEXT = """Use the following information to answer the question in 1-3 short sentences. Be concise.
Answer in Hinglish (mix of Hindi and English) unless the user clearly asks for a different language.

{user_context}

Context from knowledge base:
{context}

Question: {question}

Short answer:"""

WEB_ANSWER_PROMPT = """Using ONLY the following search results from the internet, write a short and accurate answer to the question. If the results do not contain the answer, say "I could not find a clear answer."
Answer in Hinglish (mix of Hindi and English) unless the user clearly asks for a different language.

Search results:
{context}

Question: {question}

Answer:"""


def get_rag_chain(vector_store: Chroma) -> RetrievalQA:
    """Build a RetrievalQA chain with the given vector store."""
    llm = get_llm()
    prompt = PromptTemplate(
        template=PROMPT_TEMPLATE,
        input_variables=["context", "question"],
    )
    return RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vector_store.as_retriever(
            search_kwargs={"k": settings.top_k_retrieve},
        ),
        return_source_documents=True,
        chain_type_kwargs={"prompt": prompt},
    )


class RAGPipeline:
    """Thin wrapper around RetrievalQA for ask endpoint. Supports web fallback + auto-train."""

    def __init__(self, vector_store: Chroma) -> None:
        self._chain = get_rag_chain(vector_store)
        self._vector_store = vector_store

    def ask(self, question: str) -> tuple[str, list[str]]:
        """
        Run RAG: retrieve relevant docs and generate answer.
        Returns (answer, list of source snippet texts).
        """
        result = self._chain.invoke({"query": question})
        answer = result.get("result", "")
        source_docs = result.get("source_documents", [])
        sources_used = [
            doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content
            for doc in source_docs
        ]
        return answer, sources_used

    def _answer_from_web(self, question: str, snippets: list) -> str:
        """Use LLM to produce an answer from web search snippets."""
        if not snippets:
            return "I could not find any relevant information on the internet."
        context = "\n\n---\n\n".join(snippets[: settings.web_search_max_results])
        prompt = WEB_ANSWER_PROMPT.format(context=context, question=question)
        llm = get_llm()
        out = llm.invoke(prompt)
        text = getattr(out, "content", None) or str(out)
        return (text or "").strip()

    def _auto_train(self, question: str, answer: str) -> None:
        """Add Q&A as document to vector store so future queries can use it."""
        doc = f"Question: {question}\nAnswer: {answer}"
        add_documents_to_store(
            self._vector_store,
            [doc],
            metadata={"source": "web_fallback", "auto_trained": "true"},
        )

    def ask_with_web_fallback(self, question: str) -> Tuple[str, List[str]]:
        """
        Try RAG first. If no sources found, search web -> LLM answer -> auto-train -> return.
        Returns (answer, sources_used).
        """
        answer, sources_used = self.ask(question)
        if not settings.auto_web_fallback:
            return answer, sources_used

        if len(sources_used) == 0:
            snippets = search_web(question, max_results=settings.web_search_max_results)
            if snippets:
                answer = self._answer_from_web(question, snippets)
                sources_used = ["Web search (DuckDuckGo)"]
                if settings.auto_train_after_web:
                    self._auto_train(question, answer)
                    sources_used.append("(Auto-trained for future questions)")

        return answer, sources_used

    def ask_with_user_context(
        self,
        question: str,
        memory_facts: Optional[List[str]] = None,
        conversation_turns: Optional[List[Tuple[str, str]]] = None,
    ) -> Tuple[str, List[str]]:
        """
        RAG answer with optional user memory and conversation history in context.
        conversation_turns: list of (role, content), e.g. [("user", "q1"), ("assistant", "a1")].
        """
        memory_facts = memory_facts or []
        conversation_turns = conversation_turns or []
        retriever = self._vector_store.as_retriever(
            search_kwargs={"k": settings.top_k_retrieve},
        )
        docs = retriever.invoke(question)
        context_parts = [doc.page_content for doc in docs]
        context_block = "\n\n".join(context_parts) if context_parts else "No relevant documents."
        user_context_parts = []
        if memory_facts:
            user_context_parts.append("Remembered facts about the user:\n" + "\n".join(f"- {m}" for m in memory_facts))
        if conversation_turns:
            lines = []
            for role, content in conversation_turns:
                lines.append(f"{role.capitalize()}: {content}")
            user_context_parts.append("Recent conversation:\n" + "\n".join(lines))
        user_context = "\n\n".join(user_context_parts) + "\n\n" if user_context_parts else ""
        prompt = PROMPT_WITH_USER_CONTEXT.format(
            user_context=user_context or "(None)",
            context=context_block,
            question=question,
        )
        llm = get_llm()
        out = llm.invoke(prompt)
        answer = (getattr(out, "content", None) or str(out) or "").strip()
        sources_used = [
            (d.page_content[:200] + "..." if len(d.page_content) > 200 else d.page_content)
            for d in docs
        ]
        if not sources_used and settings.auto_web_fallback:
            snippets = search_web(question, max_results=settings.web_search_max_results)
            if snippets:
                answer = self._answer_from_web(question, snippets)
                sources_used = ["Web search (DuckDuckGo)"]
                if settings.auto_train_after_web:
                    self._auto_train(question, answer)
        return answer, sources_used
