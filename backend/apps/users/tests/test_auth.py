"""认证模块单元测试：注册/登录/JWT/me。"""

import pytest
from rest_framework.test import APIClient

from apps.users.models import User


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_register_success_returns_jwt(api_client):
    """注册成功：返回 access/refresh/user。"""
    resp = api_client.post('/api/users/register/', {
        'username': 'newuser', 'password': 'Str0ng!Pass',
    }, format='json')
    assert resp.status_code == 201
    data = resp.json()
    assert 'access' in data and 'refresh' in data
    assert data['user']['username'] == 'newuser'
    assert User.objects.filter(username='newuser').exists()


@pytest.mark.django_db
def test_register_duplicate_username_rejected(api_client):
    """注册：重复用户名应被拒绝。"""
    User.objects.create_user(username='dup', password='Str0ng!Pass')
    resp = api_client.post('/api/users/register/', {
        'username': 'dup', 'password': 'Str0ng!Pass',
    }, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_register_weak_password_rejected(api_client):
    """注册：弱密码应被 Django 密码校验拒绝。"""
    resp = api_client.post('/api/users/register/', {
        'username': 'weak', 'password': '123',
    }, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_login_success_returns_jwt(api_client):
    """登录成功：返回 JWT。"""
    User.objects.create_user(username='loginer', password='Str0ng!Pass')
    resp = api_client.post('/api/users/login/', {
        'username': 'loginer', 'password': 'Str0ng!Pass',
    }, format='json')
    assert resp.status_code == 200
    assert 'access' in resp.json()


@pytest.mark.django_db
def test_login_wrong_password_rejected(api_client):
    """登录：密码错误应返回 401。"""
    User.objects.create_user(username='loginer', password='Str0ng!Pass')
    resp = api_client.post('/api/users/login/', {
        'username': 'loginer', 'password': 'wrong',
    }, format='json')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_login_with_phone(api_client):
    """登录：支持手机号登录（验证码注册的用户用手机号+密码登录）。"""
    User.objects.create_user(username='13800001234', password='Str0ng!Pass', phone='13800001234')
    resp = api_client.post('/api/users/login/', {
        'username': '13800001234', 'password': 'Str0ng!Pass',
    }, format='json')
    assert resp.status_code == 200
    assert 'access' in resp.json()


@pytest.mark.django_db
def test_login_with_nonexistent_phone_returns_401(api_client):
    """登录：不存在的手机号应返回 401（不泄露用户是否存在）。"""
    resp = api_client.post('/api/users/login/', {
        'username': '13900000000', 'password': 'whatever',
    }, format='json')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_login_disabled_account_forbidden(api_client):
    """登录：禁用账号应返回 403。"""
    user = User.objects.create_user(username='banned', password='Str0ng!Pass')
    user.is_active = False
    user.save()
    resp = api_client.post('/api/users/login/', {
        'username': 'banned', 'password': 'Str0ng!Pass',
    }, format='json')
    assert resp.status_code == 403


@pytest.mark.django_db
def test_me_requires_auth(api_client):
    """me 接口：未携带 JWT 应返回 401。"""
    resp = api_client.get('/api/users/me/')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_me_returns_current_user(api_client):
    """me 接口：携带 JWT 返回当前用户信息。"""
    user = User.objects.create_user(username='meuser', password='Str0ng!Pass', nickname='Me')
    api_client.force_authenticate(user=user)
    resp = api_client.get('/api/users/me/')
    assert resp.status_code == 200
    assert resp.json()['username'] == 'meuser'
    assert resp.json()['nickname'] == 'Me'


@pytest.mark.django_db
def test_jwt_token_refresh_works(api_client):
    """refresh 接口：用 refresh 换取新的 access。"""
    User.objects.create_user(username='refresher', password='Str0ng!Pass')
    login_resp = api_client.post('/api/users/login/', {
        'username': 'refresher', 'password': 'Str0ng!Pass',
    }, format='json')
    refresh = login_resp.json()['refresh']
    resp = api_client.post('/api/users/token/refresh/', {'refresh': refresh}, format='json')
    assert resp.status_code == 200
    assert 'access' in resp.json()
