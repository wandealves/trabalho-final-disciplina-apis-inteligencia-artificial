import hashlib
import json
import os
import uuid
from collections import defaultdict

from fastembed import LateInteractionTextEmbedding, SparseTextEmbedding, TextEmbedding
from qdrant_client import QdrantClient, models

DENSE_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
SPARSE_MODEL = "Qdrant/bm25"
COLBERT_MODEL = "colbert-ir/colbertv2.0"
COLLECTION_NAME = "financial"


def _group_filter(ticker: str, form_type: str, signature: str | None = None) -> models.Filter:
    conditions = {"metadata.ticker": ticker, "metadata.form_type": form_type}
    if signature:
        conditions["signature"] = signature
    return models.Filter(
        must=[models.FieldCondition(key=key, match=models.MatchValue(value=value)) for key, value in conditions.items()]
    )


def index_chunks(chunks: list[dict]) -> int:
    """Grava trechos no formato {"text", "metadata"} e devolve quantos foram gravados.

    Substitui o que já existia para cada par (ticker, form_type), para que reindexar não duplique.
    Pares cujo conteúdo já está indexado por completo são pulados.
    """
    qdrant = QdrantClient(
        url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        api_key=os.getenv("QDRANT_API_KEY") or None,
    )

    groups = defaultdict(list)
    for chunk in chunks:
        groups[chunk["metadata"]["ticker"], chunk["metadata"]["form_type"]].append(chunk)

    pending = []
    for (ticker, form_type), group in groups.items():
        content = json.dumps([DENSE_MODEL, SPARSE_MODEL, COLBERT_MODEL, group], sort_keys=True)
        signature = hashlib.sha256(content.encode()).hexdigest()
        # As duas contagens: a gravação pode ter sido interrompida ou haver sobras de outra versão.
        counts = {
            qdrant.count(COLLECTION_NAME, count_filter=_group_filter(ticker, form_type, value)).count
            for value in (None, signature)
        }
        if counts == {len(group)}:
            print(f"{ticker} ({form_type}): sem mudanças, já indexado.")
        else:
            pending.append((ticker, form_type, signature, group))
    if not pending:
        return 0

    dense_model = TextEmbedding(DENSE_MODEL)
    sparse_model = SparseTextEmbedding(SPARSE_MODEL)
    colbert_model = LateInteractionTextEmbedding(COLBERT_MODEL)

    total = 0
    for ticker, form_type, signature, group in pending:
        points = []
        for number, chunk in enumerate(group, 1):
            text = chunk["text"]
            points.append(
                models.PointStruct(
                    id=str(uuid.uuid4()),
                    vector={
                        "dense": list(dense_model.passage_embed([text]))[0].tolist(),
                        "sparse": list(sparse_model.passage_embed([text]))[0].as_object(),
                        "colbert": list(colbert_model.passage_embed([text]))[0].tolist(),
                    },
                    payload={"text": text, "metadata": chunk["metadata"], "signature": signature},
                )
            )
            if number % 50 == 0:
                print(f"{ticker} ({form_type}): {number}/{len(group)} trechos processados")

        qdrant.delete(COLLECTION_NAME, points_selector=_group_filter(ticker, form_type), wait=True)
        qdrant.upload_points(collection_name=COLLECTION_NAME, points=points, batch_size=5, wait=True)
        print(f"{ticker} ({form_type}): {len(points)} trechos gravados.")
        total += len(points)
    return total
