from pymongo import MongoClient

from .config import (
    MONGO_URI,
    DB_NAME,
    DOCUMENTS_COLLECTION,
)

_client = None


def get_client():
    """
    Create and return a MongoDB client.
    """

    global _client

    if _client is None:
        _client = MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=5000,
        )

    return _client


def get_db():
    """
    Return the Task 2 MongoDB database.
    """

    return get_client()[DB_NAME]


def get_documents_collection():
    """
    Return the documents collection.
    """

    return get_db()[DOCUMENTS_COLLECTION]


def test_connection():
    """
    Test MongoDB connection.
    """

    try:
        client = get_client()
        client.admin.command("ping")

        print("MongoDB connection successful.")
        print(f"Database: {DB_NAME}")

        return True

    except Exception as error:
        print("MongoDB connection failed.")
        print(error)

        return False


if __name__ == "__main__":
    test_connection()