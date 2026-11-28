from app.services.embeddings import chunk_text, cosine_similarity


def test_chunking_and_similarity_are_deterministic() -> None:
    chunks = chunk_text("First section\n\nSecond section", max_chars=20)
    assert chunks == ["First section", "Second section"]
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert cosine_similarity([1.0], [1.0, 0.0]) == 0.0


def test_chunking_preserves_long_paragraphs_without_empty_chunks() -> None:
    chunks = chunk_text("A" * 30, max_chars=10)
    assert chunks == ["A" * 30]