# ADR 0002: Job execution modes
Local: Celery + Redis. Public demo: CELERY_TASK_ALWAYS_EAGER=True (inline, bounded file size/pages) because no free always-on worker exists. Both modes share one task entry point.
