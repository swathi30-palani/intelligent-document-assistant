"""Answer generation with Google Gemini (Phase 5)."""

from __future__ import annotations

from config import get_gemini_config


class GenerationError(RuntimeError):
    """Raised when grounded answer generation fails."""


def generate_grounded_answer(
    question: str,
    context_chunks: list[dict],
    conversation_history: list[dict] | None = None,
) -> str:
    """Generate a citation-oriented answer strictly from retrieved context."""
    question = (question or "").strip()
    if not question:
        raise ValueError("Question cannot be empty.")
    if not context_chunks:
        raise GenerationError("No document context is available for answering.")

    cfg = get_gemini_config()
    if not cfg.is_configured:
        raise GenerationError("Gemini is not configured. Set GEMINI_API_KEY in your .env file.")

    context_parts = []
    for index, chunk in enumerate(context_chunks, start=1):
        context_parts.append(
            f"[Source {index}] Document: {chunk.get('document_name', 'Unknown')}; "
            f"Page: {chunk.get('page_number', 'N/A')}; Chunk: {chunk.get('chunk_id', 'N/A')}\n"
            f"{chunk.get('text', '')}"
        )

    history_parts = []
    for message in (conversation_history or [])[-6:]:
        role = str(message.get("role", ""))
        content = str(message.get("content", ""))
        if role in ("user", "assistant") and content:
            history_parts.append(f"{role.upper()}: {content}")

    prompt = "\n\n".join(
        [
            "Answer the user's question using only the DOCUMENT CONTEXT below. "
            "Do not invent facts. If the context is insufficient, clearly say that "
            "the answer is unavailable by stating exactly: "
            "\"I couldn't find this information in your selected documents.\" "
            "Cite relevant "
            "sources using [Source N], document name and page number.",
            "CONVERSATION HISTORY:\n" + ("\n".join(history_parts) if history_parts else "None"),
            "DOCUMENT CONTEXT:\n" + "\n\n".join(context_parts),
            f"QUESTION:\n{question}",
        ]
    )

    try:
        from google import genai

        client = genai.Client(api_key=cfg.api_key)
        response = client.models.generate_content(
            model=cfg.model,
            contents=prompt,
        )
        answer = getattr(response, "text", None)
        if not answer or not answer.strip():
            raise GenerationError("Gemini returned an empty answer.")
        return answer.strip()
    except GenerationError:
        raise
    except Exception as exc:
        message = str(exc)
        lowered = message.lower()
        if "429" in message or "resource" in lowered and "exhaust" in lowered:
            raise GenerationError("Gemini rate limit exceeded. Please retry later.") from exc
        raise GenerationError(f"Gemini answer generation failed: {message}") from exc


__all__ = ["GenerationError", "generate_grounded_answer"]
