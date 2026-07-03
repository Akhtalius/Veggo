"""会员系统序列化器。"""

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    """用户信息序列化：用于 /me/ 与注册后返回。"""

    class Meta:
        model = User
        fields = ('id', 'username', 'nickname', 'phone', 'avatar', 'weibo_uid', 'is_staff')
        read_only_fields = ('id', 'is_staff')


class RegisterSerializer(serializers.ModelSerializer):
    """注册序列化：校验用户名唯一性与密码强度。"""

    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    nickname = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ('username', 'password', 'nickname', 'phone')

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('用户名已存在')
        return value

    def create(self, validated_data):
        # create_user 自动 bcrypt 加密密码
        return User.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password'],
            nickname=validated_data.get('nickname', ''),
            phone=validated_data.get('phone', ''),
        )


class LoginSerializer(serializers.Serializer):
    """登录序列化：用户名或手机号 + 密码。"""

    username = serializers.CharField(label='用户名或手机号')
    password = serializers.CharField()


class WeiboUserSerializer(serializers.ModelSerializer):
    """微博用户信息序列化：用于 OAuth 回调后返回。"""

    class Meta:
        model = User
        fields = ('id', 'username', 'nickname', 'avatar', 'weibo_uid')


class SmsSendSerializer(serializers.Serializer):
    """发送短信验证码序列化。"""

    phone = serializers.RegexField(r'^1[3-9]\d{9}$', required=True)


class SmsRegisterSerializer(serializers.ModelSerializer):
    """验证码注册序列化：手机号 + 验证码 + 密码 + 昵称。

    验证码注册的用户也设置密码，与需求一致。
    """

    phone = serializers.RegexField(r'^1[3-9]\d{9}$', required=True)
    code = serializers.CharField(min_length=4, max_length=8, write_only=True, required=True)
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    nickname = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ('phone', 'code', 'password', 'nickname')

    def validate_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError('该手机号已注册')
        return value


class SmsLoginSerializer(serializers.Serializer):
    """验证码登录序列化：手机号 + 验证码。仅限已注册用户。"""

    phone = serializers.RegexField(r'^1[3-9]\d{9}$', required=True)
    code = serializers.CharField(min_length=4, max_length=8, write_only=True, required=True)


class PhoneBindSerializer(serializers.Serializer):
    """绑定手机号序列化：手机号 + 验证码。"""

    phone = serializers.RegexField(r'^1[3-9]\d{9}$', required=True)
    code = serializers.CharField(min_length=4, max_length=8, write_only=True, required=True)
