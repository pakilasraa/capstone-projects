"""
Settings for the Student Document Request system.

Credentials are read from environment variables. Copy `.env.example`
to `.env` in this backend folder before running the project.
"""

import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _env(name, default=None, required=False):
    value = os.environ.get(name, default)
    if value is None:
        value = ""
    value = str(value).strip()
    if required and not value:
        raise ImproperlyConfigured(
            f"Missing {name}. Copy backend/.env.example to backend/.env and set it."
        )
    return value


SECRET_KEY = _env("DJANGO_SECRET_KEY", required=True)
DEBUG = _env("DJANGO_DEBUG", "False").lower() in {"1", "true", "yes"}
ALLOWED_HOSTS = [
    host.strip()
    for host in _env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,10.0.2.2").split(",")
    if host.strip()
]
# Vercel sets VERCEL_URL (deployment host) and VERCEL_PROJECT_PRODUCTION_URL.
for _name in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
    _host = _env(_name)
    if _host:
        ALLOWED_HOSTS.append(_host)
CSRF_TRUSTED_ORIGINS = [
    f"https://{host}" for host in ALLOWED_HOSTS if host.endswith(".vercel.app")
] + [
    origin.strip()
    for origin in _env("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
if _env("VERCEL"):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "django_filters",
    "drf_spectacular",
    "corsheaders",
    "accounts.apps.AccountsConfig",
    "catalog.apps.CatalogConfig",
    "docrequests.apps.DocrequestsConfig",
    "notifications.apps.NotificationsConfig",
    "office.apps.OfficeConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# PostgreSQL is required. Do not switch this project to SQLite.
# On Vercel, the Neon integration provides DATABASE_URL; locally, POSTGRES_* is used.
_DATABASE_URL = _env("DATABASE_URL")
if _DATABASE_URL:
    _db_url = urlparse(_DATABASE_URL)
    _db_query = parse_qs(_db_url.query)
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": _db_url.path.lstrip("/"),
            "USER": unquote(_db_url.username or ""),
            "PASSWORD": unquote(_db_url.password or ""),
            "HOST": _db_url.hostname,
            "PORT": str(_db_url.port or 5432),
            "CONN_MAX_AGE": 0,
            "OPTIONS": {
                "connect_timeout": 5,
                "sslmode": _db_query.get("sslmode", ["require"])[0],
            },
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": _env("POSTGRES_DB", "docrequest_db"),
            "USER": _env("POSTGRES_USER", "docrequest_user"),
            "PASSWORD": _env("POSTGRES_PASSWORD", required=True),
            "HOST": _env("POSTGRES_HOST", "localhost"),
            "PORT": _env("POSTGRES_PORT", "5432"),
            "OPTIONS": {
                # Fail quickly when PostgreSQL is not running, instead of hanging.
                "connect_timeout": 5,
            },
        }
    }

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
# Campus project in UTC+8. Change this if the school uses another zone.
TIME_ZONE = "Asia/Manila"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
# Serve static files from the app and static/ folders directly, with no
# collectstatic step (Vercel's Python build does not run one).
WHITENOISE_USE_FINDERS = True
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Uploaded files go to a private Vercel Blob store when the project has one
# (BLOB_READ_WRITE_TOKEN is set). Otherwise they stay in MEDIA_ROOT.
USE_BLOB_STORAGE = bool(_env("BLOB_READ_WRITE_TOKEN"))
STORAGES = {
    "default": {
        "BACKEND": (
            "config.blob_storage.VercelBlobStorage"
            if USE_BLOB_STORAGE
            else "django.core.files.storage.FileSystemStorage"
        ),
    },
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
# Signed file links in API responses and office pages expire after this.
MEDIA_LINK_MAX_AGE = 60 * 60

# Supporting-document uploads are rejected above this size. Vercel Functions
# accept request bodies up to 4.5 MB, so the limit stays at 4 MB.
MAX_UPLOAD_BYTES = 4 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_BYTES
FILE_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_BYTES

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "office:login"
LOGIN_REDIRECT_URL = "office:dashboard"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Student Document Request API",
    "DESCRIPTION": (
        "Request tracking for academic documents such as certificates of "
        "enrollment, certificates of grades, and transcripts of records. "
        "This system does not generate or modify official academic records."
    ),
    "VERSION": "0.1.0",
}

# Flutter web runs on another port and calls this API from the browser.
# Allow that only while debugging, and only from this computer.
if DEBUG:
    CORS_ALLOWED_ORIGIN_REGEXES = [
        r"^http://localhost:\d+$",
        r"^http://127\.0\.0\.1:\d+$",
    ]
