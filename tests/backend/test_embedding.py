from app.services.embedding_service import EmbeddingService


def test_embedding_service_fallback():
    svc = EmbeddingService()
    v1 = svc.embed("hello world")
    v2 = svc.embed("hello world")
    assert v1 == v2
    assert len(v1) == svc.dimension
    assert all(-1 <= x <= 1 for x in v1)

    many = svc.embed_many(["a", "b"])
    assert len(many) == 2
