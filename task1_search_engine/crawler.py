"""
Crawler for Coventry University's PurePortal — Centre for Healthcare and
Community Transformation (CHCT) publications listing.

Coventry's PurePortal (like all Elsevier "Pure" research-portal instances)
renders each publications-listing page as a list of `<li class="list-result-item">`
blocks, each containing:
  - an `<h3 class="title"><a class="link" href="...">Title</a></h3>`
  - zero or more `<a class="link person" href=".../en/persons/...">Author Name</a>`
    for authors who *are* Coventry PurePortal members (i.e. have a profile page)
  - plain `<span>` text for co-authors who are external (no profile link)
  - a `<span class="date">YYYY</span>` publication year
  - a `<span class="type">...</span>` publication type (e.g. Article, Chapter)

Pagination is via `?page=N` (0-indexed) query parameter.

NOTE on Cloudflare: pureportal.coventry.ac.uk is behind Cloudflare and can
show a JS "Performing security verification" / "Verify you are human"
challenge page instead of real content. Fetching is therefore done through
`browser_fetcher.BrowserFetcher`, a real Selenium-driven Chrome session,
rather than plain `requests` — see that module's docstring for the full
explanation and the manual-verification / attach-mode fallbacks. Everything
below this point just receives already-rendered HTML and doesn't need to
know about any of that.

NOTE on markup: Pure-portal HTML can change between Pure software upgrades.
The CSS selectors below are the standard Pure template selectors used across
all Pure-based institutional research portals as of the last verified check.
If Coventry upgrades their Pure instance and markup shifts, only the
`SELECTORS` dict below needs updating — nothing else in the pipeline changes.
"""
import time
import logging
from datetime import datetime, timezone
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .config import PUREPORTAL_ORG_URL, REQUEST_DELAY_SECONDS
from .preprocessing import clean_text, preprocess_for_index
from .db import get_publications_collection
from .browser_fetcher import BrowserFetcher, ChallengeBlockedError
from .robots import can_fetch

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("crawler")

BASE_URL = "https://pureportal.coventry.ac.uk"

# Centralised selectors -> tweak here if Coventry's Pure template changes.
SELECTORS = {
    "result_item": "li.list-result-item",
    "title_link": "h3.title a.link",
    "person_link": "a.link.person",
    "date": "span.date",
    "type": "span.type",
}


def _soup_from_html(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def _extract_authors(item) -> list:
    """
    Returns a list of {"name": str, "profile_url": str|None}.
    Authors with a PurePortal profile (i.e. members of Coventry, potentially
    of this centre) have profile_url populated; purely external co-authors
    (plain text, no link) get profile_url = None.
    """
    authors = []
    seen_person_links = set()

    author_container = item.select_one("div.rendering, div.result-container") or item

    for a in author_container.select(SELECTORS["person_link"]):
        name = clean_text(a.get_text())
        href = urljoin(BASE_URL, a.get("href", ""))
        if name and href not in seen_person_links:
            authors.append({"name": name, "profile_url": href})
            seen_person_links.add(href)

    person_para = author_container.select_one("p.relations.persons, p.relations")
    if person_para:
        raw_text = clean_text(person_para.get_text(separator="|"))
        for chunk in raw_text.split("|"):
            chunk = chunk.strip(" ,&")
            if chunk and chunk not in [a["name"] for a in authors]:
                if 1 <= len(chunk.split()) <= 5:
                    authors.append({"name": chunk, "profile_url": None})

    return authors


def _parse_result_item(item) -> dict:
    title_a = item.select_one(SELECTORS["title_link"])
    title = clean_text(title_a.get_text()) if title_a else None
    pub_url = urljoin(BASE_URL, title_a.get("href")) if title_a else None

    date_span = item.select_one(SELECTORS["date"])
    year = clean_text(date_span.get_text()) if date_span else None

    type_span = item.select_one(SELECTORS["type"])
    pub_type = clean_text(type_span.get_text()) if type_span else None

    authors = _extract_authors(item)

    return {
        "title": title,
        "pub_url": pub_url,
        "year": year,
        "pub_type": pub_type,
        "authors": authors,
    }


def _fetch_abstract(fetcher: BrowserFetcher, pub_url: str) -> str:
    """Best-effort fetch of the abstract text from a publication's detail page."""
    try:
        html = fetcher.get_html(pub_url)
        soup = _soup_from_html(html)
        abstract_div = soup.select_one("div.rendering_researchoutput div.textblock") or \
            soup.select_one("div.abstract, section.abstract")
        if abstract_div:
            return clean_text(abstract_div.get_text())
    except ChallengeBlockedError:
        raise
    except Exception as e:
        logger.warning("Could not fetch abstract for %s: %s", pub_url, e)
    return ""


def crawl(fetch_abstracts: bool = True, max_pages: int = 200, headless: bool = True,
          attach_debugger_address: str | None = None) -> int:
    """
    Crawls every paginated listing page of the CHCT publications, upserts each
    publication into MongoDB. Returns the number of publications processed.

    Set headless=False the first time (or whenever pureportal starts showing
    an interactive Cloudflare challenge that won't clear on its own) so you
    can tick "Verify you are human" once by hand — see browser_fetcher.py.

    Set attach_debugger_address (e.g. "127.0.0.1:9222") to instead attach to
    an ordinary Chrome window you started yourself, rather than launching a
    new one — see ATTACH_MODE in browser_fetcher.py's docstring.
    """
    collection = get_publications_collection()
    total_processed = 0
    page = 0

    with BrowserFetcher(headless=headless,
                         attach_debugger_address=attach_debugger_address) as fetcher:
        while page < max_pages:
            page_url = PUREPORTAL_ORG_URL if page == 0 else f"{PUREPORTAL_ORG_URL}?page={page}"

            if not can_fetch(page_url):
                logger.warning("robots.txt disallows fetching %s -- stopping.", page_url)
                break

            logger.info("Fetching listing page %d: %s", page, page_url)
            try:
                html = fetcher.get_html(page_url)
            except ChallengeBlockedError as e:
                logger.error(str(e))
                break

            if not html:
                logger.error("Got empty page content for %s -- stopping this run. "
                             "Already-processed publications remain saved in MongoDB; "
                             "just re-run the crawler.", page_url)
                break

            soup = _soup_from_html(html)
            items = soup.select(SELECTORS["result_item"])
            if not items:
                logger.info("No more result items found on page %d — stopping.", page)
                break

            for item in items:
                record = _parse_result_item(item)
                if not record["title"] or not record["pub_url"]:
                    continue  # skip malformed entries

                abstract = ""
                if fetch_abstracts:
                    if not can_fetch(record["pub_url"]):
                        logger.warning("robots.txt disallows fetching %s -- skipping abstract.",
                                       record["pub_url"])
                    else:
                        time.sleep(REQUEST_DELAY_SECONDS)
                        try:
                            abstract = _fetch_abstract(fetcher, record["pub_url"])
                        except ChallengeBlockedError as e:
                            logger.error(str(e))
                            logger.error("Stopping crawl early; already-processed "
                                         "publications remain saved in MongoDB.")
                            return total_processed

                searchable_text = " ".join(
                    filter(None, [record["title"], abstract, record.get("pub_type") or ""])
                )
                author_names = " ".join(a["name"] for a in record["authors"])

                doc = {
                    "title": record["title"],
                    "pub_url": record["pub_url"],
                    "year": record["year"],
                    "pub_type": record["pub_type"],
                    "authors": record["authors"],
                    "abstract": abstract,
                    "search_index_text": preprocess_for_index(
                        searchable_text + " " + author_names
                    ),
                    "crawled_at": datetime.now(timezone.utc),
                    "source_org": "Centre for Healthcare and Community Transformation",
                }

                collection.update_one(
                    {"pub_url": doc["pub_url"]}, {"$set": doc}, upsert=True
                )
                total_processed += 1

            page += 1
            time.sleep(REQUEST_DELAY_SECONDS)

    logger.info("Crawl finished. Total publications processed: %d", total_processed)
    return total_processed


# Run via `python -m task1_search_engine.run_crawler_once` from the project root
# (this module itself uses relative imports so it can't be run directly).
