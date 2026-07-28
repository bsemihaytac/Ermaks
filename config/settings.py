"""
ERMAKS ERP - Django ayar dosyasi.

Ortam degiskenleri .env dosyasindan okunur (python-dotenv).
Veritabani DATABASE_URL ile yapilandirilir; tanimli degilse yerel
gelistirme icin SQLite'a duser (hizli test kolayligi saglar).
"""
from pathlib import Path
import os

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# .env dosyasini yukle (varsa)
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes", "on")


SECRET_KEY = os.environ.get("SECRET_KEY", "gelistirme-icin-guvensiz-anahtar")
DEBUG = env_bool("DEBUG", True)
ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "*").split(",")
CSRF_TRUSTED_ORIGINS = [
    o for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o
]

# Render.com demo dağıtımı: platformun otomatik verdiği host'u ekle
# (alt alan adı önceden belli olmadığından ALLOWED_HOSTS + CSRF otomatik dolar).
_render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if _render_host:
    if _render_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_render_host)
    CSRF_TRUSTED_ORIGINS.append(f"https://{_render_host}")

# apps/ dizinini import yoluna ekle -> uygulamalar "core", "accounts" gibi cagrilir
import sys
sys.path.insert(0, str(BASE_DIR / "apps"))

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # Yerel uygulamalar
    "core",
    "accounts",
    "factories",
    "warehouses",
    "products",
    "inventory",
    "customers",
    "employees",
    "quotes",
    "orders",
    "machines",
    "workorders",
    "materialrequests",
    "shipments",
    "reports",
    "backups",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "core.middleware.CurrentUserMiddleware",
    "accounts.middleware.SectionAccessMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.navigation",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# --- Veritabani ---
DATABASE_URL = os.environ.get("DATABASE_URL", "")
if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Yerellestirme ---
LANGUAGE_CODE = os.environ.get("LANGUAGE_CODE", "tr")
TIME_ZONE = os.environ.get("TIME_ZONE", "Europe/Istanbul")
USE_I18N = True
USE_TZ = True
# Sayilarda binlik ayrac (tr yerelinde 1.234.567,89)
USE_THOUSAND_SEPARATOR = True

# --- Statik ve medya ---
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Not: klasör adı "backups" app'iyle çakışmasın diye var/ altında.
BACKUP_ROOT = BASE_DIR / "var" / "backups"
BACKUP_RETENTION_DAYS = int(os.environ.get("BACKUP_RETENTION_DAYS", "15"))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Giris/cikis yonlendirmeleri ---
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "core:dashboard"
LOGOUT_REDIRECT_URL = "accounts:login"

# Yuklenen dosya turleri (dosya ekleme modulu icin)
ALLOWED_UPLOAD_EXTENSIONS = ["pdf", "xlsx", "xls", "docx", "doc", "jpg", "jpeg", "png"]
MAX_UPLOAD_SIZE_MB = 20

MESSAGE_TAGS = {
    10: "debug",
    20: "info",
    25: "success",
    30: "warning",
    40: "danger",
}

# --- Guvenlik (uretim) ---
# Ters proxy (Caddy/nginx) TLS'i sonlandirir; Django istegin HTTPS oldugunu
# X-Forwarded-Proto basligindan anlamali.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# Yuklenen dosya boyutu ust siniri (byte) — MAX_UPLOAD_SIZE_MB ile uyumlu
DATA_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_SIZE_MB * 1024 * 1024

if not DEBUG:
    # HTTPS'e yonlendir. Proxy zaten HTTPS'e zorluyorsa env ile kapatilabilir.
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", True)
    CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", True)
    SESSION_COOKIE_HTTPONLY = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"
    # HSTS: tarayiciya "bu siteye hep HTTPS ile gel" der. Domain + sertifika
    # oturana kadar 0 birak; calisinca DEPLOY.md'deki gibi 31536000 yap.
    SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "0"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", True)
    SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", False)
