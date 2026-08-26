"""
Alternative standalone weekly scheduler using the `schedule` package -- the
classic "blocking loop in its own long-lived process" pattern, as an
alternative to the Flask app's built-in APScheduler-based background job
(scheduler.py), for anyone who'd rather manage scheduling as its own
separate OS-level process (e.g. a dedicated terminal tab, tmux session, or
launchd/systemd service) instead of relying on the Flask app staying open.

Run (from the project root):
    python -m task1_search_engine.scheduler_standalone

Leave it running; it wakes up once a minute to check whether 7 days have
passed since the last run, and if so, re-crawls PurePortal and rebuilds the
search index.
"""
import time
import logging
import schedule

from .crawler import crawl
from .indexer import build_index
from .browser_fetcher import ChallengeBlockedError

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("scheduler_standalone")


def scheduled_job():
    logger.info("Running scheduled weekly crawl + reindex...")
    try:
        n = crawl(fetch_abstracts=True, headless=True)
        build_index()
        logger.info("Scheduled run finished: %d publications processed.", n)
    except ChallengeBlockedError as e:
        logger.error(
            "Blocked by a Cloudflare challenge that couldn't clear "
            "automatically: %s\nRun `python -m task1_search_engine.run_crawler_once "
            "--headed` once to manually re-verify.", e
        )
    except Exception as e:
        logger.exception("Scheduled run failed: %s", e)


schedule.every(7).days.do(scheduled_job)


def run_scheduler_blocking():
    logger.info("Scheduler started -- crawling once every 7 days. Leave this "
                "process running.")
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    run_scheduler_blocking()
