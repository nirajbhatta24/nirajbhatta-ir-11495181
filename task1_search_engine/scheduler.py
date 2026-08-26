"""Background scheduler that re-runs the crawler automatically every N days."""
import logging
from apscheduler.schedulers.background import BackgroundScheduler

from .config import CRAWL_INTERVAL_DAYS
from .crawler import crawl
from .indexer import build_index
from .browser_fetcher import ChallengeBlockedError

logger = logging.getLogger("scheduler")


def _job():
    logger.info("Scheduled crawl starting...")
    try:
        n = crawl(fetch_abstracts=True, headless=True)
        build_index()
        logger.info("Scheduled crawl finished: %d publications processed.", n)
    except ChallengeBlockedError as e:
        logger.error(
            "Scheduled crawl was blocked by a Cloudflare challenge that "
            "couldn't clear automatically: %s\n"
            "Run `python -m task1_search_engine.run_crawler_once --headed` "
            "once to manually re-verify, then the weekly automated job will "
            "resume working using the refreshed session.", e
        )
    except Exception as e:
        logger.exception("Scheduled crawl failed: %s", e)


def start_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        _job,
        trigger="interval",
        days=CRAWL_INTERVAL_DAYS,
        id="weekly_pureportal_crawl",
        next_run_time=None,  # first run scheduled CRAWL_INTERVAL_DAYS from now;
                              # run run_crawler_once.py manually for the initial index
    )
    scheduler.start()
    logger.info("Scheduler started: crawling every %d day(s).", CRAWL_INTERVAL_DAYS)
    return scheduler
