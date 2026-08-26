"""Configuration for the Task 1 search engine, loaded from environment / .env file."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root (one level up from this file's parent)
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("TASK1_DB_NAME", "chct_search")
PUBLICATIONS_COLLECTION = "publications"

PUREPORTAL_ORG_URL = os.getenv(
    "PUREPORTAL_ORG_URL",
    "https://pureportal.coventry.ac.uk/en/organisations/centre-for-healthcare-and-community-transformation/publications/",
)

CRAWL_INTERVAL_DAYS = int(os.getenv("CRAWL_INTERVAL_DAYS", "7"))

# Be polite to the target server
REQUEST_DELAY_SECONDS = 1.5
REQUEST_TIMEOUT_SECONDS = 20
USER_AGENT = (
    "CoventryCHCTSearchEngineCoursework/1.0 "
    "(+educational project; contact: student@coventry.ac.uk)"
)
