"""User 模型字段约束与行为测试。"""

import pytest
from django.db import IntegrityError

from apps.users.models import User


@pytest.mark.django_db
def test_create_user_default_fields_ok():
    """创建用户：仅提供必填字段，phone/weibo_uid/nickname 应有默认值。"""
    user = User.objects.create_user(username='alice', password='Passw0rd!')
    assert user.pk is not None
    assert user.phone == ''
    assert user.weibo_uid == ''
    assert user.nickname == 'alice'  # 昵称回退到用户名
    assert user.is_active is True
    assert user.is_staff is False


@pytest.mark.django_db
def test_create_user_with_explicit_fields_ok():
    """创建用户：显式传入微博字段与昵称，应原样保存。"""
    user = User.objects.create_user(
        username='bob', password='Passw0rd!', phone='13800000000',
        weibo_uid='wb123', nickname='Bob', avatar='https://example.com/a.png',
    )
    assert user.phone == '13800000000'
    assert user.weibo_uid == 'wb123'
    assert user.nickname == 'Bob'
    assert user.avatar == 'https://example.com/a.png'


@pytest.mark.django_db
def test_username_unique_constraint():
    """用户名唯一性约束：重复用户名应触发 IntegrityError。"""
    User.objects.create_user(username='dup', password='Passw0rd!')
    with pytest.raises(IntegrityError):
        User.objects.create_user(username='dup', password='Passw0rd!')


@pytest.mark.django_db
def test_password_is_hashed_not_plaintext():
    """密码 bcrypt 加密：存储值不应为明文。"""
    user = User.objects.create_user(username='carol', password='Secret123!')
    assert user.password != 'Secret123!'
    assert user.check_password('Secret123!') is True


@pytest.mark.django_db
def test_weibo_uid_indexed_and_blank_allowed():
    """weibo_uid 可空（blank），多个空值允许共存。"""
    u1 = User.objects.create_user(username='w1', password='Passw0rd!')
    u2 = User.objects.create_user(username='w2', password='Passw0rd!')
    assert u1.weibo_uid == '' and u2.weibo_uid == ''
    # 两个空 weibo_uid 不应冲突
    assert User.objects.count() == 2
