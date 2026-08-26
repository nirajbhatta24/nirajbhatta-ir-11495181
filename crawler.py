import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

from database import publications_collection


BASE_URL = "https://pureportal.coventry.ac.uk"

START_URL = (
    "https://pureportal.coventry.ac.uk/en/organisations/"
    "centre-for-healthcare-and-community-transformation/publications/"
)

ROBOTS_URL = "https://pureportal.coventry.ac.uk/robots.txt"

USER_AGENT = "CoventryStudentSearchEngine/1.0"

# Coventry robots.txt asks for a 5 second crawl delay
DELAY = 5

headers = {
    "User-Agent": USER_AGENT
}


def can_crawl(url):
    try:
        response = requests.get(
            ROBOTS_URL,
            headers=headers,
            timeout=20
        )

        response.raise_for_status()

        robot = RobotFileParser()
        robot.parse(response.text.splitlines())

        allowed = robot.can_fetch("*", url)

        print(
            "robots.txt check:",
            "ALLOWED" if allowed else "BLOCKED"
        )

        return allowed

    except requests.RequestException as e:
        print("Could not retrieve robots.txt:", e)
        return False

        response.raise_for_status()

        robot = RobotFileParser()
        robot.set_url(ROBOTS_URL)
        robot.parse(response.text.splitlines())

        allowed = robot.can_fetch("*", url)

        print("robots.txt check:", "ALLOWED" if allowed else "BLOCKED")

        return allowed

    except requests.RequestException as e:
        print("Could not retrieve robots.txt:", e)

        # Fail closed: do not crawl if robots.txt cannot be checked
        return False


def get_page(url):
    """
    Download one allowed web page politely.
    """

    if not can_crawl(url):
        print("robots.txt does not allow crawling:")
        print(url)
        return None

    print("Requesting:", url)

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=20
        )

        response.raise_for_status()

        print("HTTP status:", response.status_code)

        # Respect Coventry's Crawl-Delay: 5
        time.sleep(DELAY)

        return response.text

    except requests.RequestException as e:
        print("Request failed:", e)
        return None


def extract_publications(html):
    """
    Extract publication data from a Pureportal listing page.
    """

    soup = BeautifulSoup(html, "lxml")

    publications = []

    items = soup.select("li.list-result-item")

    print("Publication entries found:", len(items))

    for item in items:

        title_link = item.select_one(
            "h3.title a, h2.title a, a.link"
        )

        if not title_link:
            continue

        title = title_link.get_text(
            " ",
            strip=True
        )

        publication_url = urljoin(
            BASE_URL,
            title_link.get("href", "")
        )

        raw_text = item.get_text(
            " ",
            strip=True
        )

        authors = []

        for link in item.select("a[href*='/persons/']"):

            author_name = link.get_text(
                " ",
                strip=True
            )

            author_url = urljoin(
                BASE_URL,
                link.get("href", "")
            )

            if author_name:
                authors.append(
                    {
                        "name": author_name,
                        "profile_url": author_url
                    }
                )

        publication = {
            "title": title,
            "publication_url": publication_url,
            "authors": authors,
            "raw_text": raw_text
        }

        publications.append(publication)

    return publications


def save_publications(publications):
    """
    Store publications in MongoDB without creating duplicates.
    """

    for publication in publications:

        publications_collection.update_one(
            {
                "publication_url":
                    publication["publication_url"]
            },
            {
                "$set": publication
            },
            upsert=True
        )

    print(
        len(publications),
        "publications stored/updated in MongoDB"
    )


def crawl():

    print("=" * 60)
    print("Coventry CHCT Publication Crawler")
    print("=" * 60)

    html = get_page(START_URL)

    if html is None:
        print("Could not download starting page.")
        return

    publications = extract_publications(html)

    if not publications:
        print("No publications were extracted.")
        return

    save_publications(publications)

    print("=" * 60)
    print("Crawler finished successfully.")
    print("=" * 60)


if __name__ == "__main__":
    crawl()