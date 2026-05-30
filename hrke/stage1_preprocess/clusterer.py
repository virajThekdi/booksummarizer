from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
from sklearn.metrics import pairwise_distances_argmin_min
import numpy as np

from hrke.config import EMBEDDING_MODEL, CLUSTER_MIN_SAMPLES

_model = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


def cluster_chunks(chunks: list[dict]) -> list[dict]:
    if not chunks:
        return chunks

    texts = [c["text"] for c in chunks]
    model = _get_model()
    embeddings = model.encode(texts, show_progress_bar=False)

    n_clusters = max(CLUSTER_MIN_SAMPLES, min(len(chunks) // 3, 200))

    if len(chunks) <= n_clusters:
        return chunks

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
    labels = kmeans.fit_predict(embeddings)
    closest, _ = pairwise_distances_argmin_min(kmeans.cluster_centers_, embeddings)

    clustered = []
    seen_clusters = set()
    for idx in closest:
        label = labels[idx]
        if label in seen_clusters:
            continue
        seen_clusters.add(label)
        clustered.append(chunks[idx])

    return clustered
