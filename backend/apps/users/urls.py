"""会员系统路由。"""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    AvatarUploadView,
    LoginView,
    MeView,
    PhoneBindView,
    QQAuthorizeView,
    QQCallbackView,
    RegisterView,
    SmsLoginView,
    SmsRegisterView,
    SmsSendView,
    WeiboAuthorizeView,
    WeiboCallbackView,
)

app_name = 'users'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('me/', MeView.as_view(), name='me'),
    path('me/avatar/', AvatarUploadView.as_view(), name='avatar_upload'),
    path('me/bind-phone/', PhoneBindView.as_view(), name='phone_bind'),
    path('weibo/authorize/', WeiboAuthorizeView.as_view(), name='weibo_authorize'),
    path('weibo/callback/', WeiboCallbackView.as_view(), name='weibo_callback'),
    path('qq/authorize/', QQAuthorizeView.as_view(), name='qq_authorize'),
    path('qq/callback/', QQCallbackView.as_view(), name='qq_callback'),
    # 短信验证码
    path('sms/send/', SmsSendView.as_view(), name='sms_send'),
    path('sms/register/', SmsRegisterView.as_view(), name='sms_register'),
    path('sms/login/', SmsLoginView.as_view(), name='sms_login'),
]
