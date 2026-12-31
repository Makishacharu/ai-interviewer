from pathlib import Path
from threading import Lock

import chromadb
import httpx
from chromadb.config import Settings as ChromaSettings

from backend.app.core.config import settings
from backend.app.services.evaluation_knowledge import DOCUMENTS, KnowledgeDocument


COLLECTION_NAME = "interview_knowledge_v1"
_client = None
_collection = None
_collection_lock = Lock()


class VectorStoreError(Exception):
    pass


def _embedding(text: str) -> list[float]:
    try:
        response = httpx.post(
            f"{settings.ollama_base_url.rstrip('/')}/api/embeddings",
            json={"model": settings.ollama_embedding_model, "prompt": text},
            timeout=60,
        )
        response.raise_for_status()
        body = response.json()
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            raise VectorStoreError(
                f"Ollama embedding model '{settings.ollama_embedding_model}' is missing. "
                f"Install it with: ollama pull {settings.ollama_embedding_model}"
            ) from error
        raise VectorStoreError(
            f"Ollama could not create an embedding: {error}"
        ) from error
    except httpx.HTTPError as error:
        raise VectorStoreError(
            f"Could not reach local Ollama at {settings.ollama_base_url}: {error}"
        ) from error
    except ValueError as error:
        raise VectorStoreError("Ollama returned unreadable embedding data.") from error

    vector = body.get("embedding") if isinstance(body, dict) else None
    if not isinstance(vector, list) or not vector or not all(
        isinstance(value, (int, float)) for value in vector
    ):
        raise VectorStoreError("Ollama returned an invalid embedding vector.")
    return [float(value) for value in vector]


def _get_collection():
    global _client, _collection
    with _collection_lock:
        if _collection is not None:
            return _collection

        path = Path(settings.vector_db_path)
        client = chromadb.PersistentClient(
            path=str(path),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        collection = client.get_or_create_collection(name=COLLECTION_NAME)
        if collection.count() == 0:
            documents = [
                f"Applicable roles: {', '.join(sorted(document.roles))}. "
                f"{document.content}"
                for document in DOCUMENTS
            ]
            collection.add(
                ids=[f"rubric-{index}" for index in range(len(DOCUMENTS))],
                documents=[document.content for document in DOCUMENTS],
                embeddings=[_embedding(text) for text in documents],
                metadatas=[
                    {
                        "source": document.source,
                        "roles": " | ".join(sorted(document.roles)),
                    }
                    for document in DOCUMENTS
                ],
            )
        _client = client
        _collection = collection
        return collection


def retrieve_evaluation_context(
    role: str, question: str, answer: str, limit: int = 3
) -> list[KnowledgeDocument]:
    collection = _get_collection()
    document_count = collection.count()
    if document_count == 0:
        raise VectorStoreError("The local interview knowledge collection is empty.")

    query_vector = _embedding(
        f"Role: {role}\nQuestion: {question}\nCandidate answer: {answer}"
    )
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=document_count,
        include=["documents", "metadatas"],
    )
    documents = results.get("documents") or [[]]
    metadatas = results.get("metadatas") or [[]]
    if not documents[0] or not metadatas[0]:
        raise VectorStoreError("The local interview knowledge search returned no results.")

    retrieved = []
    for content, metadata in zip(documents[0], metadatas[0]):
        if not isinstance(metadata, dict) or not isinstance(content, str):
            continue
        source = metadata.get("source")
        roles = metadata.get("roles", "")
        if isinstance(source, str) and isinstance(roles, str):
            role_set = frozenset(part.strip() for part in roles.split("|"))
            if role not in role_set:
                continue
            retrieved.append(
                KnowledgeDocument(
                    source=source,
                    roles=role_set,
                    content=content,
                )
            )
            if len(retrieved) >= limit:
                break
    if not retrieved:
        raise VectorStoreError("The local interview knowledge search returned invalid results.")
    return retrieved
