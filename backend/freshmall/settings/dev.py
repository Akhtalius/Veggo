"""开发环境配置：SQLite + DEBUG + 宽松 CORS + .env 注入。"""

import os
from pathlib import Path

from dotenv import load_dotenv

# 加载 backend/.env（若存在），用于本地存放微博/支付宝沙箱密钥
load_dotenv(Path(__file__).resolve().parent.parent.parent / '.env')

from .base import *  # noqa: F401, F403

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

# 从 .env 覆盖三方配置，便于本地联调而不修改代码
WEIBO_CONFIG['APP_KEY'] = os.environ.get('WEIBO_APP_KEY', '')
WEIBO_CONFIG['APP_SECRET'] = os.environ.get('WEIBO_APP_SECRET', '')
# 开发环境回调指向前端 weibo/callback 页面
WEIBO_CONFIG['REDIRECT_URI'] = os.environ.get(
    'WEIBO_REDIRECT_URI', 'http://127.0.0.1:5173/weibo/callback'
)

ALIPAY_CONFIG['APPID'] = os.environ.get('ALIPAY_APPID', '')
ALIPAY_CONFIG['APP_PRIVATE_KEY'] = os.environ.get('ALIPAY_APP_PRIVATE_KEY', '')
ALIPAY_CONFIG['ALIPAY_PUBLIC_KEY'] = os.environ.get('ALIPAY_PUBLIC_KEY', '')
ALIPAY_CONFIG['RETURN_URL'] = os.environ.get('ALIPAY_RETURN_URL', '')
ALIPAY_CONFIG['NOTIFY_URL'] = os.environ.get('ALIPAY_NOTIFY_URL', '')

LLM_CONFIG['API_BASE'] = os.environ.get('LLM_API_BASE', '')
LLM_CONFIG['API_KEY'] = os.environ.get('LLM_API_KEY', '')
LLM_CONFIG['MODEL'] = os.environ.get('LLM_MODEL', 'deepseek-chat')

QQ_CONFIG['APP_ID'] = os.environ.get('QQ_APP_ID', '')
QQ_CONFIG['APP_KEY'] = os.environ.get('QQ_APP_KEY', '')
QQ_CONFIG['REDIRECT_URI'] = os.environ.get(
    'QQ_REDIRECT_URI', 'http://127.0.0.1:5173/qq/callback'
)

USDA_CONFIG['API_KEY'] = os.environ.get('USDA_API_KEY', '')
