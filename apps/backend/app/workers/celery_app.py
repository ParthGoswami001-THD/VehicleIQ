from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "vehicleiq",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.workers.anomaly_worker",
        "app.workers.pdf_worker",
        "app.workers.demo.demo_worker",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "workers.anomaly_worker.*": {"queue": "anomaly"},
        "workers.pdf_worker.*": {"queue": "pdf"},
        "workers.demo.*": {"queue": "demo"},
    },
    task_default_priority=5,
    task_queue_max_priority=10,
    worker_max_tasks_per_child=500,  # recycle worker processes to prevent memory leaks
    beat_schedule={
        "demo-data-every-10s": {
            "task": "workers.demo.demo_worker.send_demo_telemetry",
            "schedule": 10.0,  # every 10 seconds
            "options": {"queue": "demo"},
        },
        "cache-warmup-every-5min": {
            "task": "workers.demo.demo_worker.warm_report_cache",
            "schedule": 300.0,
        },
    },
)
