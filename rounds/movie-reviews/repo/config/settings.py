from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "local-development-only"
DEBUG = False
ALLOWED_HOSTS = ["*"]
INSTALLED_APPS = ["api"]
MIDDLEWARE = ["api.middleware.AccountMiddleware"]
ROOT_URLCONF = "config.urls"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True

# Review posts and edits
REVIEW_LIMIT = 5
REVIEW_WINDOW_SECONDS = 60
# Reports of other people's reviews
FLAG_LIMIT = 10
FLAG_WINDOW_SECONDS = 60

BANNED_WORDS = ["garbage", "idiot", "ass"]
MAX_REVIEW_LENGTH = 2000
PAGE_SIZE = 10
CHART_SIZE = 10
BADGE_CACHE_SECONDS = 300
