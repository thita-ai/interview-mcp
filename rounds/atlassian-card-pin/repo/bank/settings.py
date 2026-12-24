from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "local-development-only"
DEBUG = False
ALLOWED_HOSTS = ["*"]
INSTALLED_APPS = ["customers", "cards"]
MIDDLEWARE = ["bank.auth.CustomerMiddleware"]
ROOT_URLCONF = "bank.urls"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True

MAX_PIN_ATTEMPTS = 3
DEFAULT_DAILY_LIMIT_CENTS = 50_000
