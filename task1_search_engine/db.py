"""MongoDB connection helper for the search engine."""
from pymongo import MongoClient, ASCENDING
from pymongo.collection import Collection

from .config import MONGO_URI, DB_NAME, PUBLICATIONS_COLLECTION

_client = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    return _client


def get_db():
    return get_client()[DB_NAME]


def get_publications_collection() -> Collection:
    coll = get_db()[PUBLICATIONS_COLLECTION]
    # Unique index on the publication URL so re-crawling upserts instead of duplicating
    coll.create_index([("pub_url", ASCENDING)], unique=True)
    return coll
