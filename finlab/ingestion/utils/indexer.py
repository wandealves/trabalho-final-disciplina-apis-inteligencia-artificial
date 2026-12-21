import os
import uuid

from fastembed import LateInteractionTextEmbedding, SparseTextEmbedding, TextEmbedding
from qdrant_client import QdrantClient, models

DENSE_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
SPARSE_MODEL = "Qdrant/bm25"
COLBERT_MODEL = "colbert-ir/colbertv2.0"
COLLECTION_NAME = "financial"


def index_chunks(chunks: list[dict]) -> int:
    """Grava trechos no formato {"text", "metadata"}.

    Substitui o que já existia para cada par (ticker, form_type), para que reindexar não duplique.
    """
    qdrant = QdrantClient(
        url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        api_key=os.getenv("QDRANT_API_KEY") or None,
    )
    dense_model = TextEmbedding(DENSE_MODEL)
    sparse_model = SparseTextEmbedding(SPARSE_MODEL)
    colbert_model = LateInteractionTextEmbedding(COLBERT_MODEL)

    points = []
    for number, chunk in enumerate(chunks, 1):
        text = chunk["text"]
        points.append(
            models.PointStruct(
                id=str(uuid.uuid4()),
                vector={
                    "dense": list(dense_model.passage_embed([text]))[0].tolist(),
                    "sparse": list(sparse_model.passage_embed([text]))[0].as_object(),
                    "colbert": list(colbert_model.passage_embed([text]))[0].tolist(),
                },
                payload={"text": text, "metadata": chunk["metadata"]},
            )
        )
        if number % 50 == 0:
            print(f"{number}/{len(chunks)} trechos processados")

    for ticker, form_type in {(c["metadata"]["ticker"], c["metadata"]["form_type"]) for c in chunks}:
        qdrant.delete(
            collection_name=COLLECTION_NAME,
            points_selector=models.Filter(
                must=[
                    models.FieldCondition(key="metadata.ticker", match=models.MatchValue(value=ticker)),
                    models.FieldCondition(key="metadata.form_type", match=models.MatchValue(value=form_type)),
                ]
            ),
            wait=True,
        )

    qdrant.upload_points(collection_name=COLLECTION_NAME, points=points, batch_size=5, wait=True)
    return len(points)
