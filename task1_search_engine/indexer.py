"""
Manual (from-scratch) TF-IDF vector-space model -- the classic IR formulas
implemented directly, rather than relying on scikit-learn's TfidfVectorizer
as a black box:

    tf(t, d)     = count of t in d / total terms in d
    idf(t)       = ln( N / (1 + df(t)) ) + 1
    weight(t, d) = tf(t, d) * idf(t)

Each document vector is then L2-normalised, so that cosine similarity
between a (also-normalised) query vector and a document vector reduces to a
plain dot product over their shared terms:

    score(q, d) = sum over shared terms t of  q[t] * d[t]

Two MongoDB collections back this index, built from whatever is currently in
the `publications` collection (populated by crawler.py):

    term_index   -> { term, idf }                   (the inverted index / vocabulary)
    doc_vectors  -> { pub_url, title, vector, indexed_at }

Tokenisation/stemming reuses preprocessing.tokenize_and_stem so that
documents and queries are always processed identically.
"""
import math
import logging
from collections import Counter
from datetime import datetime, timezone

from .db import get_db, get_publications_collection
from .preprocessing import tokenize_and_stem

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("indexer")


def get_term_index_collection():
    return get_db()["term_index"]


def get_doc_vectors_collection():
    coll = get_db()["doc_vectors"]
    coll.create_index("pub_url", unique=True)
    return coll


def _document_text(pub: dict) -> str:
    author_names = " ".join(a["name"] for a in pub.get("authors", []))
    return " ".join(filter(None, [
        pub.get("title", ""), pub.get("abstract", ""), pub.get("pub_type", ""), author_names
    ]))


def build_index() -> int:
    """
    (Re)builds term_index and doc_vectors from everything currently in the
    `publications` collection. Safe to call repeatedly (e.g. after every
    crawl / manual harvest) -- it fully replaces both collections each time,
    since every document's IDF weights depend on the whole corpus and must
    stay mutually consistent.

    Returns the number of publications indexed.
    """
    pubs = list(get_publications_collection().find({}))
    N = len(pubs)
    if N == 0:
        logger.warning("No publications found in MongoDB -- run the crawler "
                        "or manual harvest step first.")
        return 0

    doc_tokens = {}
    df = Counter()
    for pub in pubs:
        tokens = tokenize_and_stem(_document_text(pub))
        doc_tokens[pub["pub_url"]] = tokens
        for term in set(tokens):
            df[term] += 1

    idf = {term: math.log(N / (1 + freq)) + 1 for term, freq in df.items()}

    term_index = get_term_index_collection()
    term_index.delete_many({})
    if idf:
        term_index.insert_many([{"term": t, "idf": v} for t, v in idf.items()])

    doc_vectors = get_doc_vectors_collection()
    doc_vectors.delete_many({})
    rows = []
    for pub in pubs:
        tokens = doc_tokens[pub["pub_url"]]
        total_terms = len(tokens) or 1
        tf = Counter(tokens)

        vector = {t: (c / total_terms) * idf.get(t, 0) for t, c in tf.items()}
        norm = math.sqrt(sum(w * w for w in vector.values())) or 1.0
        vector = {t: w / norm for t, w in vector.items()}

        rows.append({
            "pub_url": pub["pub_url"],
            "title": pub.get("title", ""),
            "vector": vector,
            "indexed_at": datetime.now(timezone.utc),
        })
    if rows:
        doc_vectors.insert_many(rows)

    logger.info("Indexed %d publications. Vocabulary size: %d terms.", N, len(idf))
    return N


def build_query_vector(query: str) -> dict:
    """Same tf * idf weighting as documents, using the corpus's existing IDF
    table -- terms never seen in the corpus simply contribute nothing."""
    tokens = tokenize_and_stem(query)
    if not tokens:
        return {}
    total_terms = len(tokens)
    tf = Counter(tokens)

    term_index = get_term_index_collection()
    idf_docs = term_index.find({"term": {"$in": list(tf.keys())}})
    idf_map = {d["term"]: d["idf"] for d in idf_docs}

    vector = {t: (c / total_terms) * idf_map[t] for t, c in tf.items() if t in idf_map}
    norm = math.sqrt(sum(w * w for w in vector.values())) or 1.0
    return {t: w / norm for t, w in vector.items()}


def cosine_similarity(vec1: dict, vec2: dict) -> float:
    common_terms = set(vec1.keys()) & set(vec2.keys())
    return sum(vec1[t] * vec2[t] for t in common_terms)
