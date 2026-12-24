from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "local-development-only"
DEBUG = False
ALLOWED_HOSTS = ["*"]
INSTALLED_APPS = ["ledger"]
MIDDLEWARE = ["ledger.auth.UserMiddleware"]
ROOT_URLCONF = "exchange.urls"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
