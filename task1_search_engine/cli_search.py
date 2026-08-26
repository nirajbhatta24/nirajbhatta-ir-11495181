"""
Plain command-line search interface, as an alternative/supplement to the web
UI (app.py / routes.py) -- useful for quickly testing the index from a
terminal without starting Flask.

Run (from the project root):
    python -m task1_search_engine.cli_search
"""
from .search_engine import get_engine


def run_search_interface():
    engine = get_engine()
    print("CHCT Publication Search (command line)")
    print(f"{len(engine.documents)} publications indexed.")
    print("Type 'exit' to quit.\n")

    while True:
        query = input("Search query: ").strip()
        if query.lower() == "exit":
            break
        results = engine.search(query, top_k=10)
        if not results:
            print("No results found.\n")
            continue
        for rank, r in enumerate(results, start=1):
            authors = ", ".join(a["name"] for a in r["authors"])
            print(f"{rank}. [{r['score']:.4f}] {r['title']} ({r.get('year', 'n/a')})")
            print(f"   Authors: {authors}")
            print(f"   {r['pub_url']}\n")


if __name__ == "__main__":
    run_search_interface()
