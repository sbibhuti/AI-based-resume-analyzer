import math

import httpx

from app.config import settings


class EmbeddingError(RuntimeError):
    pass


def chunk_text(text: str, max_chars: int = 1200) -> list[str]:
    paragraphs = [part.strip() for part in text.splitlines() if part.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if current and len(current) + len(paragraph) + 1 > max_chars:
            chunks.append(current)
            current = ""
        current = f"{current}\n{paragraph}".strip()
    if current:
        chunks.append(current)
    return chunks or [text[:max_chars]]


async def embed_texts(texts: list[str]) -> list[list[float]] | None:
    if not settings.openai_api_key or not texts:
        return None
    headers = {"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"}
    try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                response = await client.post(f"{settings.openai_base_url.rstrip('/')}/embeddings", headers=headers, json={"model": settings.embedding_model, "input": texts})
            response.raise_for_status()
            items = response.json()["data"]
            embeddings = [item["embedding"] for item in sorted(items, key=lambda item: item["index"])]
            if any(len(embedding) != settings.embedding_dimensions for embedding in embeddings):
                raise EmbeddingError("Embedding dimensions do not match the configured database vector size.")
            return embeddings
    except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
        raise EmbeddingError("Embedding generation failed.") from exc


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        return 0.0
    numerator = sum(a * b for a, b in zip(left, right))
    denominator = math.sqrt(sum(a * a for a in left) * sum(b * b for b in right))
    return numerator / denominator if denominator else 0.0