"""会员系统视图：注册/登录/me/微博 OAuth/QQ OAuth/头像上传。"""

import os
import re
import secrets
import urllib.parse
import uuid
from pathlib import Path

import requests
from django.conf import settings
from django.core.files.storage import default_storage
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .sms_service import send_code, verify_code
from .serializers import (
    LoginSerializer,
    RegisterSerializer,
    SmsLoginSerializer,
    SmsRegisterSerializer,
    SmsSendSerializer,
    PhoneBindSerializer,
    UserSerializer,
)


def _generate_token(user: User) -> dict:
    """为用户签发 JWT access + refresh。"""
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
        'user': UserSerializer(user).data,
    }


class RegisterView(APIView):
    """注册：POST /api/users/register/"""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(_generate_token(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """登录：POST /api/users/login/，返回 JWT。"""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        # 支持用户名或手机号登录：先按用户名查，再按手机号查
        user = User.objects.filter(username=username).first()
        if user is None:
            user = User.objects.filter(phone=username).first()
        if user is None:
            return Response({'detail': '用户名或密码错误'}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.check_password(password):
            return Response({'detail': '用户名或密码错误'}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.is_active:
            return Response({'detail': '账号已被禁用'}, status=status.HTTP_403_FORBIDDEN)
        return Response(_generate_token(user))


class MeView(APIView):
    """当前用户信息：GET /api/users/me/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class AvatarUploadView(APIView):
    """上传用户头像：POST /api/users/me/avatar/

    将图片保存到 media/avatars/，并返回可访问的 avatar URL。
    支持常见图片格式，大小限制 2MB。
    """

    permission_classes = [IsAuthenticated]

    MAX_SIZE = 2 * 1024 * 1024  # 2MB
    ALLOWED_TYPES = {'image/jpeg', 'image/png', 'image/gif', 'image/webp'}

    def post(self, request):
        file = request.FILES.get('avatar')
        if not file:
            return Response({'detail': '请选择要上传的头像文件'}, status=status.HTTP_400_BAD_REQUEST)

        if file.content_type not in self.ALLOWED_TYPES:
            return Response({'detail': '仅支持 JPG/PNG/GIF/WebP 图片'}, status=status.HTTP_400_BAD_REQUEST)

        if file.size > self.MAX_SIZE:
            return Response({'detail': '图片大小不能超过 2MB'}, status=status.HTTP_400_BAD_REQUEST)

        ext = Path(file.name).suffix.lower() or '.jpg'
        if ext not in {'.jpg', '.jpeg', '.png', '.gif', '.webp'}:
            ext = '.jpg'

        filename = f'avatars/user_{request.user.id}{ext}'
        # 同名覆盖，保证每个用户只保留最新头像
        if default_storage.exists(filename):
            default_storage.delete(filename)
        saved_path = default_storage.save(filename, file)

        # 返回完整 URL（开发环境使用相对路径 /media/...）
        avatar_url = request.build_absolute_uri(settings.MEDIA_URL + saved_path)
        request.user.avatar = avatar_url
        request.user.save()

        return Response({
            'detail': '头像上传成功',
            'avatar': avatar_url,
            'user': UserSerializer(request.user).data,
        })


class WeiboAuthorizeView(APIView):
    """微博 OAuth 授权跳转：GET /api/users/weibo/authorize/，返回授权页 URL。"""

    permission_classes = [AllowAny]

    def get(self, request):
        cfg = settings.WEIBO_CONFIG
        if not cfg['APP_KEY']:
            return Response(
                {'detail': '微博 OAuth 未配置，请在 backend/.env 设置 WEIBO_APP_KEY / WEIBO_APP_SECRET'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        params = {
            'client_id': cfg['APP_KEY'],
            'redirect_uri': cfg['REDIRECT_URI'],
            'response_type': 'code',
        }
        authorize_url = f"{cfg['AUTHORIZE_URL']}?{urllib.parse.urlencode(params)}"
        return Response({'authorize_url': authorize_url})


class WeiboCallbackView(APIView):
    """微博 OAuth 回调：GET /api/users/weibo/callback/?code=xxx

    流程：code → 换 access_token → 获取用户信息 → 创建/绑定本地账号 → 签发 JWT。
    """

    permission_classes = [AllowAny]

    def get(self, request):
        code = request.query_params.get('code')
        if not code:
            return Response({'detail': '缺少授权码 code'}, status=status.HTTP_400_BAD_REQUEST)

        cfg = settings.WEIBO_CONFIG

        # 第一步：code 换 access_token
        token_resp = requests.post(cfg['TOKEN_URL'], data={
            'client_id': cfg['APP_KEY'],
            'client_secret': cfg['APP_SECRET'],
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': cfg['REDIRECT_URI'],
        }, timeout=10)
        if token_resp.status_code != 200:
            return Response({'detail': '微博授权失败，无法获取 access_token'},
                            status=status.HTTP_400_BAD_REQUEST)
        token_data = token_resp.json()
        access_token = token_data.get('access_token')
        if not access_token:
            return Response({'detail': '微博授权失败：未返回 access_token'},
                            status=status.HTTP_400_BAD_REQUEST)

        # 第二步：获取 uid（token 响应不一定含 uid，需单独查询）
        uid = token_data.get('uid')
        if not uid:
            uid_resp = requests.get(cfg['GET_UID_URL'], params={
                'access_token': access_token,
            }, timeout=10)
            if uid_resp.status_code == 200:
                uid = uid_resp.json().get('uid')

        # 第三步：获取用户信息
        params = {'access_token': access_token}
        if uid:
            params['uid'] = uid

        user_resp = requests.get(cfg['USER_INFO_URL'], params=params, timeout=10)
        if user_resp.status_code != 200:
            return Response({'detail': '获取微博用户信息失败'},
                            status=status.HTTP_400_BAD_REQUEST)
        wb_user = user_resp.json()
        weibo_uid = wb_user.get('id') or uid or token_data.get('uid')
        nickname = wb_user.get('screen_name') or wb_user.get('name') or ''
        avatar = (
            wb_user.get('avatar_hd')
            or wb_user.get('avatar_large')
            or wb_user.get('profile_image_url')
            or ''
        )

        # 第四步：创建或绑定本地账号
        user = User.objects.filter(weibo_uid=str(weibo_uid)).first()
        if user is None:
            # 微博用户首次登录，自动创建本地账号（用户名用 wb_<uid>）
            username = f'wb_{weibo_uid}'
            user = User.objects.create_user(
                username=username,
                password=secrets.token_urlsafe(24),
                weibo_uid=str(weibo_uid),
                nickname=nickname or username,
                avatar=avatar,
            )
        else:
            # 已绑定，更新昵称与头像
            user.nickname = nickname or user.nickname
            user.avatar = avatar or user.avatar
            user.save()

        return Response(_generate_token(user))


class SmsSendView(APIView):
    """发送短信验证码：POST /api/users/sms/send/

    请求体：{"phone": "13800000000"}
    开发环境验证码固定为 123456，打印到后端控制台。
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SmsSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data['phone']
        result = send_code(phone)
        if not result['sent']:
            return Response({'detail': result['detail']}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'detail': result['detail']}, status=status.HTTP_200_OK)


class SmsRegisterView(APIView):
    """验证码注册：POST /api/users/sms/register/

    请求体：{"phone": "...", "code": "...", "password": "...", "nickname": "..."}
    验证码注册的用户也设置密码，与需求一致。
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SmsRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # 校验验证码
        if not verify_code(data['phone'], data['code']):
            return Response({'detail': '验证码错误或已过期'}, status=status.HTTP_400_BAD_REQUEST)

        # 用户名用手机号，保证唯一；昵称缺省用手机号后 4 位
        phone = data['phone']
        nickname = data.get('nickname') or f'用户{phone[-4:]}'
        user = User.objects.create_user(
            username=phone,
            password=data['password'],
            phone=phone,
            nickname=nickname,
        )
        return Response(_generate_token(user), status=status.HTTP_201_CREATED)


class SmsLoginView(APIView):
    """验证码登录：POST /api/users/sms/login/

    请求体：{"phone": "...", "code": "..."}
    仅限已注册用户，未注册返回 404 引导注册。
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SmsLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # 校验验证码
        if not verify_code(data['phone'], data['code']):
            return Response({'detail': '验证码错误或已过期'}, status=status.HTTP_400_BAD_REQUEST)

        # 查找用户（用手机号匹配）
        user = User.objects.filter(phone=data['phone']).first()
        if user is None:
            return Response({'detail': '该手机号未注册，请先注册'}, status=status.HTTP_404_NOT_FOUND)
        if not user.is_active:
            return Response({'detail': '账号已被禁用'}, status=status.HTTP_403_FORBIDDEN)
        return Response(_generate_token(user))


class PhoneBindView(APIView):
    """绑定手机号：POST /api/users/me/bind-phone/

    请求体：{"phone": "...", "code": "..."}
    要求已登录，验证码正确，手机号未被其他账号占用。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PhoneBindSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if not verify_code(data['phone'], data['code']):
            return Response({'detail': '验证码错误或已过期'}, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(phone=data['phone']).exclude(id=request.user.id).exists():
            return Response({'detail': '该手机号已被其他账号绑定'}, status=status.HTTP_400_BAD_REQUEST)

        request.user.phone = data['phone']
        request.user.save(update_fields=['phone'])
        return Response({'detail': '手机号绑定成功', 'phone': data['phone']})


class QQAuthorizeView(APIView):
    """QQ OAuth 授权跳转：GET /api/users/qq/authorize/"""

    permission_classes = [AllowAny]

    def get(self, request):
        cfg = settings.QQ_CONFIG
        if not cfg['APP_ID']:
            return Response(
                {'detail': 'QQ 登录未配置，请在 backend/.env 设置 QQ_APP_ID / QQ_APP_KEY'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        params = {
            'response_type': 'code',
            'client_id': cfg['APP_ID'],
            'redirect_uri': cfg['REDIRECT_URI'],
            'scope': 'get_user_info',
        }
        authorize_url = f"{cfg['AUTHORIZE_URL']}?{urllib.parse.urlencode(params)}"
        return Response({'authorize_url': authorize_url})


class QQCallbackView(APIView):
    """QQ OAuth 回调：GET /api/users/qq/callback/?code=xxx

    流程：code → access_token → openid → get_user_info → 创建/绑定本地账号。
    QQ 的 token 返回 URL 查询串格式，openid 返回 JSONP 格式。
    """

    permission_classes = [AllowAny]

    def get(self, request):
        code = request.query_params.get('code')
        if not code:
            return Response({'detail': '缺少授权码 code'}, status=status.HTTP_400_BAD_REQUEST)

        cfg = settings.QQ_CONFIG

        # 第一步：code 换 access_token（QQ 返回 URL 查询串，非 JSON）
        token_resp = requests.get(cfg['TOKEN_URL'], params={
            'grant_type': 'authorization_code',
            'client_id': cfg['APP_ID'],
            'client_secret': cfg['APP_KEY'],
            'code': code,
            'redirect_uri': cfg['REDIRECT_URI'],
        }, timeout=10)
        if token_resp.status_code != 200:
            return Response({'detail': 'QQ 授权失败'}, status=status.HTTP_400_BAD_REQUEST)

        token_params = urllib.parse.parse_qs(token_resp.text)
        access_token = token_params.get('access_token', [None])[0]
        if not access_token:
            return Response({'detail': 'QQ 授权失败：未返回 access_token'}, status=status.HTTP_400_BAD_REQUEST)

        # 第二步：获取 openid（QQ 返回 JSONP 格式）
        openid_resp = requests.get(cfg['OPENID_URL'], params={
            'access_token': access_token,
        }, timeout=10)
        if openid_resp.status_code != 200:
            return Response({'detail': '获取 QQ OpenID 失败'}, status=status.HTTP_400_BAD_REQUEST)

        # 解析 JSONP: callback({...});
        match = re.search(r'callback\(\s*(\{.*\})\s*\)\s*;?', openid_resp.text, re.DOTALL)
        if not match:
            return Response({'detail': '解析 QQ OpenID 失败'}, status=status.HTTP_400_BAD_REQUEST)
        openid_data = __import__('json').loads(match.group(1))
        openid = openid_data.get('openid')
        if not openid:
            return Response({'detail': '未获取到 QQ OpenID'}, status=status.HTTP_400_BAD_REQUEST)

        # 第三步：获取用户信息（昵称、头像）
        user_resp = requests.get(cfg['USER_INFO_URL'], params={
            'access_token': access_token,
            'oauth_consumer_key': cfg['APP_ID'],
            'openid': openid,
        }, timeout=10)
        if user_resp.status_code != 200:
            return Response({'detail': '获取 QQ 用户信息失败'}, status=status.HTTP_400_BAD_REQUEST)
        qq_user = user_resp.json()
        if qq_user.get('ret') != 0:
            return Response({'detail': f"QQ API 错误: {qq_user.get('msg', '未知')}"}, status=status.HTTP_400_BAD_REQUEST)

        nickname = qq_user.get('nickname') or ''
        avatar = (
            qq_user.get('figureurl_qq_2')   # 100x100
            or qq_user.get('figureurl_qq_1')  # 40x40
            or ''
        )

        # 第四步：创建或绑定本地账号
        user = User.objects.filter(qq_openid=str(openid)).first()
        if user is None:
            username = f'qq_{openid}'
            user = User.objects.create_user(
                username=username,
                password=secrets.token_urlsafe(24),
                qq_openid=str(openid),
                nickname=nickname or username,
                avatar=avatar,
            )
        else:
            user.nickname = nickname or user.nickname
            user.avatar = avatar or user.avatar
            user.save()

        return Response(_generate_token(user))
