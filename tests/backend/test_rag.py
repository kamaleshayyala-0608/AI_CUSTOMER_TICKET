from app.services.rag_service import RAGService


def test_cosine_similarity():
    rag = RAGService.__new__(RAGService)
    assert rag._cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert rag._cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0
    assert rag._cosine_similarity([], []) == 0.0


def test_chunk_text():
    rag = RAGService.__new__(RAGService)
    chunks = rag._chunk_text("one two three four five six seven eight nine ten", 20)
    assert len(chunks) >= 1
    assert all(len(c) > 0 for c in chunks)
