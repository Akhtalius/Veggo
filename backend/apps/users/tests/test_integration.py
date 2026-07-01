"""用户模块集成测试：注册→登录→me→微博授权 URL 完整链路。"""

import pytest
from django.test import override_settings
from rest_framework.test import APIClient

from apps.users.models import User

WEIBO_TEST_CFG = {
    'APP_KEY': 'test_key', 'APP_SECRET': 'test_secret',
    'REDIRECT_URI': 'http://localhost:5173/weibo/callback',
    'AUTHORIZE_URL': 'https://api.weibo.com/oauth2/authorize',
    'TOKEN_URL': 'https://api.weibo.com/oauth2/access_token',
    'USER_INFO_URL': 'https://api.weibo.com/2/users/show.json',
}


@pytest.fixture
def client():
    return APIClient()


@pytest.mark.django_db
def test_full_auth_flow_register_login_me(client):
    """集成：注册 → 登录 → 携带 token 访问 /me/ 全链路。"""
    # 1. 注册
    resp = client.post('/api/users/register/', {
        'username': 'flowuser', 'password': 'Str0ng!Pass', 'nickname': 'Flow',
    }, format='json')
    assert resp.status_code == 201
    register_token = resp.json()['access']

    # 2. 登录
    resp = client.post('/api/users/login/', {
        'username': 'flowuser', 'password': 'Str0ng!Pass',
    }, format='json')
    assert resp.status_code == 200
    login_token = resp.json()['access']

    # 3. 用登录 token 访问 /me/
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {login_token}')
    resp = client.get('/api/users/me/')
    assert resp.status_code == 200
    assert resp.json()['username'] == 'flowuser'
    assert resp.json()['nickname'] == 'Flow'

    # 4. 清除凭证后 /me/ 应拒绝
    client.credentials()
    resp = client.get('/api/users/me/')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_weibo_authorize_url_consistent(client):
    """集成：authorize 返回的 URL 可被前端直接跳转。"""
    with override_settings(WEIBO_CONFIG=WEIBO_TEST_CFG):
        resp = client.get('/api/users/weibo/authorize/')
    assert resp.status_code == 200
    url = resp.json()['authorize_url']
    assert url.startswith('https://api.weibo.com/oauth2/authorize?')
    assert 'client_id=test_key' in url
    assert 'redirect_uri=' in url


@pytest.mark.django_db
def test_login_with_wrong_user_returns_401(client):
    """集成：登录不存在的用户名应 401（不泄露用户是否存在）。"""
    resp = client.post('/api/users/login/', {
        'username': 'nonexistent', 'password': 'whatever',
    }, format='json')
    assert resp.status_code == 401
