"""
Robots.txt compliance check -- fetched once per crawl run and cached, so the
crawler never fetches a URL disallowed for our user agent. This is a
courtesy/compliance step, separate from (and unaffected by) Cloudflare's own
bot-detection challenge on the main site content -- robots.txt is a plain
static text file and typically not behind the same interactive check.
"""
import logging
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

from .config import USER_AGENT

logger = logging.getLogger("robots")

_parser_cache = {}


def _get_parser(base_url: str):
    parsed = urlparse(base_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    if origin in _parser_cache:
        return _parser_cache[origin]

    robots_url = f"{origin}/robots.txt"
    rp = None
    try:
        resp = requests.get(robots_url, timeout=10, headers={"User-Agent": USER_AGENT})
        if resp.status_code == 200 and resp.text.strip():
            rp = RobotFileParser()
            rp.parse(resp.text.splitlines())
            logger.info("Loaded robots.txt from %s", robots_url)
        else:
            logger.info("No robots.txt found at %s (status %s) -- proceeding "
                        "without restrictions.", robots_url, resp.status_code)
    except Exception as e:
        logger.warning("Could not fetch %s (%s) -- proceeding without a robots "
                        "check.", robots_url, e)

    _parser_cache[origin] = rp
    return rp


def can_fetch(url: str) -> bool:
    """True if robots.txt permits our USER_AGENT to fetch `url` (or if no
    robots.txt could be determined, in which case we default to allowed)."""
    rp = _get_parser(url)
    if rp is None:
        return True
    return rp.can_fetch(USER_AGENT, url)
