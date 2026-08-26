from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")

db = client["coventry_search_engine"]

publications_collection = db["publications"]
authors_collection = db["authors"]
raw_pages_collection = db["raw_pages"]

def test_connection():
    try:
        client.admin.command("ping")
        print("MongoDB connection successful")
    except Exception as e:
        print("MongoDB connection failed:", e)


if __name__ == "__main__":
    test_connection()