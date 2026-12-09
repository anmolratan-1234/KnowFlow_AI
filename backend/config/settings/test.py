from .local import *  # noqa
CELERY_TASK_ALWAYS_EAGER = True
LLM_PROVIDER = "fake"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_RATES": {"user": "100000/hour", "anon": "100000/hour", "auth": "100000/hour"}}
