"""Optional Celery application; imported only by an explicitly started worker."""

from celery import Celery

from app.core.config import get_settings

settings = get_settings()
broker = settings.redis_url.get_secret_value() if settings.redis_url else "redis://localhost:6379/0"
celery_app = Celery(
    "dayloom",
    broker=broker,
    backend=broker,
    include=["app.workers.tasks.media_tasks", "app.workers.tasks.story_tasks"],
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)
