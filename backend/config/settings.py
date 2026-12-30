"""
Clean Modular Django Settings — Sana'a University Student Housing Management System.
Uses built-in SQLite locally out of the box, with seamless PostgreSQL switch via env vars.
"""
import os
from datetime import timedelta
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_PORTAL_DIR = PROJECT_ROOT / 'frontend' / 'web_portal'

SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'sanaa-university-housing-dev-secret-key-change-in-production-2026',
)
DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() in ('1', 'true', 'yes')
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party
    'rest_framework',
    # Modular Domain Apps (Clean Architecture)
    'apps.accounts',
    'apps.governance',
    'apps.saar',
    'apps.admissions',
    'apps.clearances',
    'apps.housing',
    'apps.operations',
    'apps.core.apps.CoreConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'apps.core.permissions.RBACPortalGuardMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

X_FRAME_OPTIONS = 'SAMEORIGIN'

ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [FRONTEND_PORTAL_DIR / 'templates'],
        'OPTIONS': {
            'loaders': (
                [
                    'django.template.loaders.filesystem.Loader',
                    'django.template.loaders.app_directories.Loader',
                ]
                if DEBUG
                else [
                    (
                        'django.template.loaders.cached.Loader',
                        [
                            'django.template.loaders.filesystem.Loader',
                            'django.template.loaders.app_directories.Loader',
                        ],
                    ),
                ]
            ),
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.core.context_processors.housing_portal_context',
            ],
        },
    },
]

# Database: Built-in SQLite locally by default; switchable to PostgreSQL via DB_ENGINE=postgresql
if os.environ.get('DB_ENGINE') == 'postgresql':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('DB_NAME', 'sanaa_housing'),
            'USER': os.environ.get('DB_USER', 'postgres'),
            'PASSWORD': os.environ.get('DB_PASSWORD', ''),
            'HOST': os.environ.get('DB_HOST', '127.0.0.1'),
            'PORT': os.environ.get('DB_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': Path(os.environ.get('SQLITE_DB_PATH', BACKEND_DIR / 'db.sqlite3')),
            'OPTIONS': {
                'timeout': 30,
                'init_command': (
                    'PRAGMA journal_mode=WAL; '
                    'PRAGMA synchronous=NORMAL; '
                    'PRAGMA temp_store=MEMORY; '
                    'PRAGMA cache_size=-32000;'
                ),
            },
        }
    }

AUTH_USER_MODEL = 'accounts.User'
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/accounts/login/'

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = 'ar'
TIME_ZONE = 'Asia/Aden'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [FRONTEND_PORTAL_DIR / 'static']
STATIC_ROOT = BACKEND_DIR / 'staticfiles'

# Media Storage Architecture:
# Never store binary images/PDFs inside the database — only relative file paths are stored in DB columns.
# Physical media files are stored in a separate root (`media_storage/` or an external disk/NAS/CDN/S3 host).
MEDIA_URL = os.environ.get('HOUSING_MEDIA_URL', '/media/')
MEDIA_ROOT = Path(os.environ.get('HOUSING_MEDIA_ROOT', PROJECT_ROOT / 'media_storage'))
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

# Optional External S3 / Cloudflare R2 / MinIO Object Storage switch (zero code changes needed in production)
if os.environ.get('HOUSING_MEDIA_BACKEND') == 's3':
    STORAGES = {
        'default': {'BACKEND': 'storages.backends.s3.S3Storage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    }

SAAR_MOCK_JSON_PATH = FRONTEND_PORTAL_DIR / 'saar_mock' / 'saar_students_db.json'

FILE_UPLOAD_MAX_MEMORY_SIZE = 15 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=12),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
}
