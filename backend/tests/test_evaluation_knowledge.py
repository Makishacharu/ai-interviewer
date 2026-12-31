from backend.app.core.config import settings
from backend.app.services import vector_store


class FakeEmbeddingResponse:
    def __init__(self, embedding):
        self.embedding = embedding

    def raise_for_status(self):
        pass

    def json(self):
        return {"embedding": self.embedding}


def fake_embedding(text):
    normalized = text.lower()
    return [
        float("python developer" in normalized or "python lists" in normalized),
        float(
            "frontend developer" in normalized
            or "keyboard" in normalized
            or "accessibility" in normalized
        ),
        float("answer" in normalized or "behavioral" in normalized or "outcome" in normalized),
        float("testing" in normalized or "api" in normalized or "validation" in normalized),
    ]


def test_chroma_retrieval_returns_relevant_role_notes(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "vector_db_path", tmp_path)
    monkeypatch.setattr(settings, "ollama_embedding_model", "test-embed")
    monkeypatch.setattr(vector_store, "_collection", None)
    monkeypatch.setattr(vector_store, "_client", None)
    monkeypatch.setattr(
        vector_store.httpx,
        "post",
        lambda url, json, timeout: FakeEmbeddingResponse(fake_embedding(json["prompt"])),
    )

    python_references = vector_store.retrieve_evaluation_context(
        "Python Developer",
        "How do Python lists and tuples differ?",
        "Lists are mutable and tuples are immutable.",
    )
    frontend_references = vector_store.retrieve_evaluation_context(
        "Frontend Developer",
        "How do you improve keyboard accessibility?",
        "Use semantic controls and visible focus styles.",
    )

    python_sources = [document.source for document in python_references]
    frontend_sources = [document.source for document in frontend_references]
    assert "Python: data structures and testing" in python_sources
    assert "Frontend: accessibility and rendering" not in python_sources
    assert "Frontend: accessibility and rendering" in frontend_sources
    assert "Python: data structures and testing" not in frontend_sources
