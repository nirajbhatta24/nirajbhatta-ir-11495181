"""
Load Task 2 documents into MongoDB.

The coursework categories are:

1. Economics
2. Entertainment
3. Politics

Each .txt file contains one document per line.

Run from project root:

python -m task2_clustering.build_dataset
"""

from datetime import datetime, timezone

from .config import (
    DATA_DIR,
    CATEGORIES,
)

from .db import get_documents_collection

from .preprocessing import clean_text


def load_txt_files():

    collection = get_documents_collection()

    total_loaded = 0

    print("=" * 60)
    print("TASK 2 - BUILDING DOCUMENT DATASET")
    print("=" * 60)

    for category in CATEGORIES:

        file_path = DATA_DIR / f"{category}.txt"

        if not file_path.exists():

            print(
                f"WARNING: {file_path} does not exist."
            )

            continue

        # Read file
        raw_lines = file_path.read_text(
            encoding="utf-8"
        ).splitlines()

        # Clean documents
        documents = []

        for line in raw_lines:

            cleaned = clean_text(line)

            if cleaned:
                documents.append(cleaned)

        print()
        print(
            f"Loading {category}: "
            f"{len(documents)} documents"
        )

        for index, text in enumerate(documents):

            document = {

                "text": text,

                "category": category,

                "source": "sample_dataset",

                "source_file": file_path.name,

                "source_url": None,

                "document_number": index,

                "fetched_at": datetime.now(
                    timezone.utc
                ),
            }

            # Upsert prevents duplicates
            collection.update_one(

                {
                    "source": "sample_dataset",
                    "category": category,
                    "text": text,
                },

                {
                    "$set": document
                },

                upsert=True,
            )

            total_loaded += 1

    print()
    print("=" * 60)

    print(
        f"Documents processed this run: "
        f"{total_loaded}"
    )

    grand_total = collection.count_documents({})

    print(
        f"Total documents currently in MongoDB: "
        f"{grand_total}"
    )

    print("=" * 60)

    print()

    print("Documents per category:")

    for category in CATEGORIES:

        count = collection.count_documents(
            {"category": category}
        )

        print(
            f"{category.title()}: {count}"
        )


if __name__ == "__main__":
    load_txt_files()