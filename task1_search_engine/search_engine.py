"""
Ranks publications for a user's query using the manual TF-IDF + cosine
similarity vector-space model in indexer.py (see that module for the exact
formulas) -- a transparent, from-scratch scoring pipeline rather than a
scikit-learn black box.
"""
import logging

from .db import get_publications_collection
from .indexer import get_doc_vectors_collection, build_query_vector, cosine_similarity

logger = logging.getLogger("search_engine")


class SearchEngine:
    def __init__(self):
        self._pub_by_url = {}
        self._doc_vectors = []  # list of (pub_url, vector) tuples
        self.refresh()

    def refresh(self):
        """Reloads publications + their pre-built TF-IDF vectors from MongoDB.
        Call this (via get_engine(rebuild=True)) after re-running build_index()."""
        pubs = list(get_publications_collection().find({}))
        self._pub_by_url = {p["pub_url"]: p for p in pubs}

        self._doc_vectors = [
            (d["pub_url"], d["vector"])
            for d in get_doc_vectors_collection().find({})
            if d["pub_url"] in self._pub_by_url
        ]
        if not self._doc_vectors:
            logger.warning("No indexed documents found -- did you run build_index() "
                            "(via indexer.py) after crawling / manual harvest?")
        else:
            logger.info("Search engine ready: %d indexed publications.", len(self._doc_vectors))

    @property
    def documents(self):
        # kept as a simple list-like count for the /reindex route's response
        return self._doc_vectors

    def search(self, query: str, top_k: int = 20):
        if not query or not query.strip():
            return []
        q_vector = build_query_vector(query)
        if not q_vector:
            return []

        scored = []
        for pub_url, vector in self._doc_vectors:
            score = cosine_similarity(q_vector, vector)
            if score > 0:
                scored.append((score, pub_url))
        scored.sort(key=lambda x: x[0], reverse=True)

        results = []
        for score, pub_url in scored[:top_k]:
            pub = self._pub_by_url[pub_url]
            results.append({
                "title": pub.get("title"),
                "pub_url": pub.get("pub_url"),
                "authors": pub.get("authors", []),
                "year": pub.get("year"),
                "pub_type": pub.get("pub_type"),
                "snippet": (pub.get("abstract") or "")[:300],
                "score": round(float(score), 4),
            })
        return results


# Module-level singleton, rebuilt on demand (e.g. after a scheduled crawl + reindex)
_engine_instance = None


def get_engine(rebuild: bool = False) -> SearchEngine:
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = SearchEngine()
    elif rebuild:
        _engine_instance.refresh()
    return _engine_instance
