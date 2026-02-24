"""
wake_apps.py
------------
Wakes up Streamlit Community Cloud apps by sending HTTP GET requests.
Streamlit apps go to sleep after inactivity; visiting the URL causes them to spin up.

Usage:
    python wake_apps.py                  # Run once immediately
    python schedule_runner.py            # Keep running and wake at 6:00 AM daily (Option 1)
    (or use cron / Windows Task Scheduler — see README.md)
"""

import logging
import sys
import time
from datetime import datetime

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# URLs of the Streamlit apps to wake up
APPS = [
    "https://multidoc-rag-app.streamlit.app/",
    "https://cinematch-mrs.streamlit.app/",
]

# How long (seconds) to wait for a response before timing out
REQUEST_TIMEOUT = 60  # Streamlit apps can take a while to spin up

# Retry settings
MAX_RETRIES = 3          # Number of attempts per app
RETRY_WAIT_SECONDS = 10  # Seconds to wait between retries

# Log file path (created in the same directory as this script)
LOG_FILE = "wake_apps.log"

# ---------------------------------------------------------------------------
# Logging setup — writes to both the console and a log file
# ---------------------------------------------------------------------------

def setup_logging() -> logging.Logger:
    logger = logging.getLogger("wake_apps")
    logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s  [%(levelname)s]  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    # File handler (append mode so history is preserved)
    file_handler = logging.FileHandler(LOG_FILE, mode="a", encoding="utf-8")
    file_handler.setFormatter(formatter)

    # Avoid duplicate handlers if this module is imported multiple times
    if not logger.handlers:
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

    return logger


logger = setup_logging()

# ---------------------------------------------------------------------------
# HTTP session with built-in retry for transient network errors
# ---------------------------------------------------------------------------

def build_session() -> requests.Session:
    """
    Returns a requests.Session configured with automatic low-level retries
    for connection errors and 5xx responses.  Application-level retries
    (spin-up wait) are handled separately in wake_app().
    """
    session = requests.Session()

    retry_strategy = Retry(
        total=2,                          # low-level network retries
        backoff_factor=2,                 # 2s, 4s between attempts
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)

    # Mimic a real browser so the CDN/app doesn't reject the request
    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (compatible; StreamlitWaker/1.0; "
            "+https://github.com/your-username/streamlit-waker)"
        )
    })

    return session


# ---------------------------------------------------------------------------
# Core wake-up logic
# ---------------------------------------------------------------------------

def wake_app(url: str, session: requests.Session) -> bool:
    """
    Attempts to wake a single Streamlit app.

    Streamlit Community Cloud may respond with a 200 immediately (app was
    already running) or after a short spin-up period.  If the first request
    fails or returns a non-200 status, we retry up to MAX_RETRIES times,
    waiting RETRY_WAIT_SECONDS between each attempt.

    Returns True if the app responded with HTTP 200, False otherwise.
    """
    logger.info("Waking up: %s", url)

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = session.get(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)

            if response.status_code == 200:
                logger.info(
                    "  [OK] %s responded with HTTP 200 (attempt %d/%d). "
                    "Elapsed: %.1fs",
                    url, attempt, MAX_RETRIES, response.elapsed.total_seconds(),
                )
                return True

            # Non-200 but no exception — log and retry
            logger.warning(
                "  [WARN] %s returned HTTP %d (attempt %d/%d). Retrying in %ds…",
                url, response.status_code, attempt, MAX_RETRIES, RETRY_WAIT_SECONDS,
            )

        except requests.exceptions.Timeout:
            logger.warning(
                "  [WARN] %s timed out after %ds (attempt %d/%d). Retrying in %ds…",
                url, REQUEST_TIMEOUT, attempt, MAX_RETRIES, RETRY_WAIT_SECONDS,
            )
        except requests.exceptions.ConnectionError as exc:
            logger.warning(
                "  [WARN] Connection error for %s (attempt %d/%d): %s. Retrying in %ds…",
                url, attempt, MAX_RETRIES, exc, RETRY_WAIT_SECONDS,
            )
        except requests.exceptions.RequestException as exc:
            logger.error(
                "  [ERROR] Unexpected error for %s (attempt %d/%d): %s",
                url, attempt, MAX_RETRIES, exc,
            )

        # Don't sleep after the last attempt
        if attempt < MAX_RETRIES:
            time.sleep(RETRY_WAIT_SECONDS)

    logger.error("  [FAIL] Could not wake %s after %d attempts.", url, MAX_RETRIES)
    return False


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def wake_all_apps() -> None:
    """Wake every app in the APPS list and log a summary."""
    logger.info("=" * 60)
    logger.info("Starting wake-up run for %d app(s).", len(APPS))
    logger.info("=" * 60)

    session = build_session()
    results: dict[str, bool] = {}

    for url in APPS:
        results[url] = wake_app(url, session)

    # Summary
    logger.info("-" * 60)
    logger.info("Run complete.  Summary:")
    for url, success in results.items():
        status = "SUCCESS" if success else "FAILED"
        logger.info("  %s  →  %s", url, status)
    logger.info("=" * 60)


if __name__ == "__main__":
    wake_all_apps()
