"""
schedule_runner.py  (Option 1 — Python schedule library)
---------------------------------------------------------
Keeps this process alive and runs wake_all_apps() once per day at 06:00.

Requirements:
    pip install schedule requests

Usage:
    python schedule_runner.py

Leave this terminal (or a background process) running.  The script will
fire at 06:00 every day and then go back to sleep.

To run it silently in the background on macOS/Linux:
    nohup python schedule_runner.py &> schedule.log &

To stop it:
    kill <PID>   # find the PID with: pgrep -f schedule_runner.py
"""

import time
import logging

import schedule

from wake_apps import wake_all_apps, logger

# ---------------------------------------------------------------------------
# Schedule configuration
# ---------------------------------------------------------------------------

# Time of day to run the wake-up (24-hour HH:MM format, local system time)
RUN_AT = "06:00"

# How often to check whether a job is due (seconds).
# Smaller = more accurate timing; 30s is a good balance.
POLL_INTERVAL = 30


# ---------------------------------------------------------------------------
# Job setup
# ---------------------------------------------------------------------------

def scheduled_job() -> None:
    """Wrapper so schedule can call wake_all_apps cleanly."""
    wake_all_apps()


schedule.every().day.at(RUN_AT).do(scheduled_job)

logger.info("Scheduler started.  Next wake-up run scheduled at %s daily.", RUN_AT)
logger.info("Press Ctrl+C to stop.")

# ---------------------------------------------------------------------------
# Event loop — runs forever until the process is killed
# ---------------------------------------------------------------------------

try:
    while True:
        schedule.run_pending()
        time.sleep(POLL_INTERVAL)
except KeyboardInterrupt:
    logger.info("Scheduler stopped by user.")
