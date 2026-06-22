"""
APScheduler nightly job. Runs the pipeline once a night (configurable hour/min).
On mock data this is free; on real data it respects the spend cap.
"""

from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from . import settings
from .pipeline import run_pipeline

log = logging.getLogger("str_engine.scheduler")

_scheduler: BackgroundScheduler | None = None


def _nightly_job():
    log.info("nightly pipeline starting")
    try:
        summary = run_pipeline(trigger="nightly")
        log.info("nightly pipeline done: %s", summary)
    except Exception:  # noqa: BLE001 - never let the scheduler thread die
        log.exception("nightly pipeline failed")


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler:
        return _scheduler
    sched = BackgroundScheduler(daemon=True)
    sched.add_job(
        _nightly_job,
        CronTrigger(hour=settings.NIGHTLY_HOUR, minute=settings.NIGHTLY_MINUTE),
        id="nightly_pipeline",
        replace_existing=True,
    )
    sched.start()
    _scheduler = sched
    log.info("scheduler started: nightly at %02d:%02d",
             settings.NIGHTLY_HOUR, settings.NIGHTLY_MINUTE)
    return sched


def next_run_time() -> str | None:
    if not _scheduler:
        return None
    job = _scheduler.get_job("nightly_pipeline")
    return job.next_run_time.isoformat() if job and job.next_run_time else None
