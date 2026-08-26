"""
Task 1 (CHCT Search Engine) exposed as a Flask Blueprint, so it can be mounted
inside the single unified app (see root-level app.py) under the /task1 prefix.
"""
import logging
import math
from flask import Blueprint, render_template, request

from .search_engine import get_engine
from .db import get_publications_collection
from .indexer import build_index

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

bp = Blueprint(
    "task1",
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/static",
    url_prefix="/task1",
)


@bp.route("/")
def home():
    total_docs = get_publications_collection().count_documents({})
    return render_template("task1_index.html", total_docs=total_docs)


RESULTS_PER_PAGE = 8


@bp.route("/search")
def search():
    query = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    if page < 1:
        page = 1

    engine = get_engine()
    # Fetch a generous cap of matches (well beyond a few pages' worth), then
    # paginate that fixed, already-ranked list -- ranking never changes
    # between pages since it all comes from one search() call.
    all_results = engine.search(query, top_k=200) if query else []

    total_results = len(all_results)
    total_pages = max(1, math.ceil(total_results / RESULTS_PER_PAGE))
    page = min(page, total_pages)  # clamp if someone requests an out-of-range page

    start = (page - 1) * RESULTS_PER_PAGE
    end = start + RESULTS_PER_PAGE
    page_results = all_results[start:end]

    return render_template(
        "task1_results.html",
        query=query,
        results=page_results,
        count=total_results,
        page=page,
        total_pages=total_pages,
    )


@bp.route("/reindex")
def reindex():
    """Manual trigger to rebuild the TF-IDF index (term_index / doc_vectors)
    from whatever is currently in MongoDB's `publications` collection, e.g.
    after a fresh crawl or manual harvest."""
    build_index()
    engine = get_engine(rebuild=True)
    return {"status": "ok", "documents_indexed": len(engine.documents)}
