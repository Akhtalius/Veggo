"""开发环境配置：SQLite + DEBUG + 宽松 CORS。"""

from .base import *  # noqa: F401, F403
from pathlib import Path

DEBUG = True
ALLOWED_HOSTS = ['*']

# 开发环境放宽 CORS，便于本地前后端联调
CORS_ALLOW_ALL_ORIGINS = True

# SQLite（开发）
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': Path(__file__).resolve().parent.parent.parent / 'db.sqlite3',
    }
}
