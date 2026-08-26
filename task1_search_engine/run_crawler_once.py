"""
Run this once (or via cron/launchd) to populate/refresh the MongoDB index.

Normal (headless, fully automated) run:
    python -m task1_search_engine.run_crawler_once

If pureportal.coventry.ac.uk shows an interactive Cloudflare "Verify you are
human" challenge that doesn't clear itself automatically, run once in headed
mode so you can tick the box by hand — a visible browser window will open:

    python -m task1_search_engine.run_crawler_once --headed

If the challenge keeps reappearing even in headed mode (Cloudflare detecting
the browser as automation-controlled), attach to an ordinary Chrome window
you launch yourself instead — see ATTACH_MODE in browser_fetcher.py's
docstring for the one-time setup, then:

    python -m task1_search_engine.run_crawler_once --attach
"""
import argparse
from .crawler import crawl
from .indexer import build_index

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Crawl Coventry PurePortal CHCT publications.")
    parser.add_argument(
        "--headed", action="store_true",
        help="Run with a visible browser window so you can manually solve a "
             "Cloudflare 'Verify you are human' challenge if one appears.",
    )
    parser.add_argument(
        "--attach", action="store_true",
        help="Attach to an ordinary Chrome window you started yourself with "
             "--remote-debugging-port=9222, instead of launching a new "
             "(automation-flagged) browser. See browser_fetcher.py's "
             "ATTACH_MODE docstring for the one-time setup.",
    )
    parser.add_argument(
        "--debugger-address", default="127.0.0.1:9222",
        help="host:port to attach to when using --attach "
             "(default: 127.0.0.1:9222).",
    )
    parser.add_argument(
        "--no-abstracts", action="store_true",
        help="Skip fetching each publication's detail page for its abstract "
             "(faster, but search snippets will be shorter).",
    )
    args = parser.parse_args()

    n = crawl(
        fetch_abstracts=not args.no_abstracts,
        headless=not args.headed,
        attach_debugger_address=args.debugger_address if args.attach else None,
    )
    print(f"Crawled {n} publications. Building the search index...")
    build_index()
    print("Done.")
