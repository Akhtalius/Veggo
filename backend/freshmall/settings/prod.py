"""生产环境配置：MySQL + DEBUG=False + 严格 CORS。

敏感配置通过环境变量注入，禁止硬编码。运行前需设置以下环境变量：
  DJANGO_SECRET_KEY, DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT,
  WEIBO_APP_KEY, WEIBO_APP_SECRET, WEIBO_REDIRECT_URI,
  ALIPAY_APPID, ALIPAY_APP_PRIVATE_KEY, ALIPAY_PUBLIC_KEY,
  ALIPAY_RETURN_URL, ALIPAY_NOTIFY_URL,
  LLM_API_BASE, LLM_API_KEY, LLM_MODEL,
  CORS_ALLOWED_ORIGINS（逗号分隔）
"""

import os
from .base import *  # noqa: F401, F403

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', SECRET_KEY)
DEBUG = False
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '').split(',')

CORS_ALLOWED_ORIGINS = [
    o.strip() for o in os.environ.get('CORS_ALLOWED_ORIGINS', '').split(',') if o.strip()
]

# MySQL（生产）
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ.get('DB_NAME', 'freshmall'),
        'USER': os.environ.get('DB_USER', 'root'),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST': os.environ.get('DB_HOST', '127.0.0.1'),
        'PORT': os.environ.get('DB_PORT', '3306'),
    }
}

# 从环境变量覆盖三方配置
WEIBO_CONFIG['APP_KEY'] = os.environ.get('WEIBO_APP_KEY', '')
WEIBO_CONFIG['APP_SECRET'] = os.environ.get('WEIBO_APP_SECRET', '')
WEIBO_CONFIG['REDIRECT_URI'] = os.environ.get('WEIBO_REDIRECT_URI', '')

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
QQ_CONFIG['REDIRECT_URI'] = os.environ.get('QQ_REDIRECT_URI', '')

USDA_CONFIG['API_KEY'] = os.environ.get('USDA_API_KEY', '')
