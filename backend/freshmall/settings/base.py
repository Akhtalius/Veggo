"""
FreshMall 基础配置（被 dev.py / prod.py 继承）
所有环境共享的配置写在此处，环境差异由子模块覆盖。
"""

from pathlib import Path

# 项目根目录：backend/
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# 密钥与调试模式由子环境覆盖
SECRET_KEY = 'django-insecure-@8xx0+h(o)vpgn(tm1cnpo@u!^z_zzk2vpn*)h^8@tg8u#%t7c'
DEBUG = False
ALLOWED_HOSTS: list[str] = []

# 自定义用户模型——必须在首次迁移前确定
AUTH_USER_MODEL = 'users.User'

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # 第三方
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'django_filters',

    # 本项目应用
    'apps.users',
    'apps.products',
    'apps.cart',
    'apps.orders',
    'apps.ai',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',   # Django 6.0 路径
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',               # Django Admin 依赖
    'django.contrib.auth.middleware.AuthenticationMiddleware',  # Django Admin 依赖
    'django.contrib.messages.middleware.MessageMiddleware',     # Django Admin 依赖
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'freshmall.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'freshmall.wsgi.application'

# 数据库由子环境覆盖
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# 缓存：开发环境用 LocMemCache 存短信验证码，生产用 Redis（见 prod.py）
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'freshmall-cache',
        # 验证码 5 分钟过期由代码端控制，此处不设全局 TIMEOUT
        'TIMEOUT': None,
    }
}

# 短信验证码配置
SMS_CONFIG = {
    # 开发环境：固定测试码 123456 + 控制台打印；生产接真实网关
    'DEBUG': True,
    'TEST_CODE': '123456',
    'CODE_LENGTH': 6,
    'CODE_TTL_SECONDS': 300,       # 验证码有效期 5 分钟
    'RESEND_INTERVAL_SECONDS': 60,  # 同一手机号 60s 内不可重复发送
}

# DRF 配置：JWT 鉴权为主
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# JWT 配置：过期 24h，支持 refresh
from datetime import timedelta  # noqa: E402

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=24),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# 新浪微博 OAuth——实际值由 .env 注入，此处仅占位
WEIBO_CONFIG = {
    'APP_KEY': '',
    'APP_SECRET': '',
    'REDIRECT_URI': '',
    'AUTHORIZE_URL': 'https://api.weibo.com/oauth2/authorize',
    'TOKEN_URL': 'https://api.weibo.com/oauth2/access_token',
    'USER_INFO_URL': 'https://api.weibo.com/2/users/show.json',
    'GET_UID_URL': 'https://api.weibo.com/2/account/get_uid.json',
}

# QQ 互联 OAuth——实际值由 .env 注入
QQ_CONFIG = {
    'APP_ID': '',
    'APP_KEY': '',
    'REDIRECT_URI': '',
    'AUTHORIZE_URL': 'https://graph.qq.com/oauth2.0/authorize',
    'TOKEN_URL': 'https://graph.qq.com/oauth2.0/token',
    'OPENID_URL': 'https://graph.qq.com/oauth2.0/me',
    'USER_INFO_URL': 'https://graph.qq.com/user/get_user_info',
}

# 支付宝沙箱——实际值由 .env 注入
ALIPAY_CONFIG = {
    'APPID': '',
    'APP_PRIVATE_KEY': '',
    'ALIPAY_PUBLIC_KEY': '',
    'SIGN_TYPE': 'RSA2',
    'DEBUG': True,  # True=沙箱
    'GATEWAY': 'https://openapi-sandbox.dl.alipaydev.com/gateway.do',
    'RETURN_URL': '',
    'NOTIFY_URL': '',
}

# LLM API——实际值由 .env 注入
LLM_CONFIG = {
    'API_BASE': '',
    'API_KEY': '',
    'MODEL': 'deepseek-chat',
}

# USDA FoodData Central——实际值由 .env 注入
USDA_CONFIG = {
    'API_KEY': '',
    'BASE_URL': 'https://api.nal.usda.gov/fdc/v1',
    'CACHE_TTL_SECONDS': 86400,     # 营养数据缓存 24 小时
    'REQUEST_TIMEOUT': 10,          # API 请求超时 10 秒
}
