"""
Optional: fetch REAL, citable documents from BBC News RSS feeds to add on top
of the bundled sample dataset.

BBC News provides RSS feeds specifically for syndication/reuse of headlines
and summaries (see https://www.bbc.co.uk/news/10628494 - "BBC News feeds").
This script only takes the `title` + `description` fields of each RSS item
(never scrapes/reproduces full article bodies) and stores the original
article URL alongside every document for proper citation/attribution.

Citation: All documents fetched by this script are © BBC and sourced from
https://www.bbc.co.uk/news via the official public RSS feeds below. Used here
strictly for non-commercial educational coursework purposes.

Run:
    python fetch_bbc_rss.py
"""
import feedparser
from datetime import datetime, timezone

from .db import get_documents_collection
from .preprocessing import clean_text

FEEDS = {
    "economics": "http://feeds.bbci.co.uk/news/business/rss.xml",
    "entertainment": "http://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml",
    "politics": "http://feeds.bbci.co.uk/news/politics/rss.xml",
}


def fetch_all():
    collection = get_documents_collection()
    total = 0
    for category, feed_url in FEEDS.items():
        print(f"Fetching {category} feed: {feed_url}")
        parsed = feedparser.parse(feed_url)
        for entry in parsed.entries:
            title = clean_text(getattr(entry, "title", ""))
            description = clean_text(getattr(entry, "description", ""))
            link = getattr(entry, "link", "")
            text = f"{title}. {description}".strip()
            if not text or not link:
                continue

            doc = {
                "text": text,
                "category": category,
                "source": "BBC News RSS",
                "source_url": link,
                "fetched_at": datetime.now(timezone.utc),
            }
            collection.update_one(
                {"source_url": link}, {"$set": doc}, upsert=True
            )
            total += 1
        print(f"  -> {len(parsed.entries)} items processed for {category}")

    print(f"Done. {total} BBC RSS documents upserted into MongoDB "
          f"(citation: source_url preserved per document).")


if __name__ == "__main__":
    fetch_all()
