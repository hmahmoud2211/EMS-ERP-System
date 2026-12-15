"""The Celery application: the broker, the queue, and the beat schedule (ARCHITECTURE §16, D-087).

Run from backend/, beside the API:

    uv run celery -A app.workers.celery_app worker --queues default
    uv run celery -A app.workers.celery_app beat --schedule /tmp/ems-erp-beat

Redis is the broker. Tasks keep no results: what they change is in PostgreSQL. The API never calls
Celery to dispatch events: beat polls the outbox, so an event waits at most one poll interval.
Beat also runs the jobs that modules register (`registry.scheduled_jobs`), through `jobs.run`.
"""

from collections.abc import Iterable
from datetime import timedelta
from typing import Any, Final

from celery import Celery
from celery.signals import setup_logging as celery_setup_logging

from app.core.config import Settings, get_settings
from app.core.logging import setup_logging
from app.shared.services.jobs import ScheduledJob
from app.workers.runtime import worker_registry

# The other queues of ARCHITECTURE §16 (notifications, reports, finance, integrations) come with
# their first task.
DEFAULT_QUEUE: Final = "default"


def beat_schedule(
    settings: Settings, jobs: Iterable[ScheduledJob] = ()
) -> dict[str, dict[str, Any]]:
    poll = settings.outbox_poll_seconds
    # A run that waited longer than one interval is dropped, like a poll.
    module_jobs = {
        job.name: {
            "task": "jobs.run",
            "schedule": job.every,
            "args": (job.name,),
            "options": {"expires": job.every.total_seconds()},
        }
        for job in jobs
    }
    return module_jobs | {
        # A poll that waited longer than one interval is dropped: the next one does the same work.
        "outbox-dispatch": {
            "task": "outbox.dispatch",
            "schedule": poll,
            "options": {"expires": poll},
        },
        "outbox-delete-dispatched": {
            "task": "outbox.delete_dispatched",
            "schedule": timedelta(hours=24),
        },
        # Expired keys are already ignored; this only keeps the table small.
        "idempotency-delete-expired": {
            "task": "idempotency.delete_expired",
            "schedule": timedelta(hours=1),
        },
    }


def create_celery(settings: Settings) -> Celery:
    app = Celery(
        "ems_erp",
        broker=settings.redis_url.get_secret_value(),
        include=["app.workers.tasks"],
    )
    app.conf.update(
        task_default_queue=DEFAULT_QUEUE,
        task_ignore_result=True,
        task_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
        # A worker takes one task at a time, so a long dispatch doesn't hold others back.
        worker_prefetch_multiplier=1,
        broker_connection_retry_on_startup=True,
        beat_schedule=beat_schedule(settings, worker_registry().scheduled_jobs.values()),
    )
    return app


@celery_setup_logging.connect
def _use_json_logs(**_: Any) -> None:
    """The worker logs like the API: JSON on stdout, with sensitive fields redacted."""
    setup_logging(get_settings().log_level)


celery_app = create_celery(get_settings())
