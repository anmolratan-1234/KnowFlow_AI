from .base import *  # noqa
DEBUG = env_bool("DEBUG", True)
SECRET_KEY = SECRET_KEY or "insecure-local-only-key-change-me"
REFRESH_COOKIE_SECURE = False  # http://localhost dev; Secure is the default everywhere else
