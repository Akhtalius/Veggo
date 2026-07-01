"""微博 OAuth 回调单元测试：使用 responses 库 Mock 外部 HTTP。"""

import pytest
import responses
from django.test import override_settings
from rest_framework.test import APIClient

from apps.users.models import User

# 测试用微博配置
WEIBO_TEST_CFG = {
    'APP_KEY': 'test_key',
    'APP_SECRET': 'test_secret',
    'REDIRECT_URI': 'http://localhost:5173/weibo/callback',
    'AUTHORIZE_URL': 'https://api.weibo.com/oauth2/authorize',
    'TOKEN_URL': 'https://api.weibo.com/oauth2/access_token',
    'USER_INFO_URL': 'https://api.weibo.com/2/users/show.json',
}


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_weibo_authorize_returns_url(api_client):
    """authorize 接口：返回带 client_id/redirect_uri 的授权 URL。"""
    with override_settings(WEIBO_CONFIG=WEIBO_TEST_CFG):
        resp = api_client.get('/api/users/weibo/authorize/')
    assert resp.status_code == 200
    url = resp.json()['authorize_url']
    assert 'client_id=test_key' in url
    assert 'response_type=code' in url


@pytest.mark.django_db
def test_weibo_authorize_unconfigured_returns_400(api_client):
    """authorize 接口：APP_KEY 未配置时应返回 400 明确提示。"""
    empty_cfg = {**WEIBO_TEST_CFG, 'APP_KEY': ''}
    with override_settings(WEIBO_CONFIG=empty_cfg):
        resp = api_client.get('/api/users/weibo/authorize/')
    assert resp.status_code == 400
    assert '未配置' in resp.json()['detail']


@pytest.mark.django_db
@responses.activate
def test_weibo_callback_creates_new_user(api_client):
    """callback：首次授权自动创建本地账号并签发 JWT。"""
    # Mock 微博 token 接口
    responses.add(
        responses.POST, WEIBO_TEST_CFG['TOKEN_URL'],
        json={'access_token': 'wb_token_123', 'uid': '1234567'},
        status=200,
    )
    # Mock 微博用户信息接口
    responses.add(
        responses.GET, WEIBO_TEST_CFG['USER_INFO_URL'],
        json={'id': 1234567, 'screen_name': '微博用户', 'avatar_large': 'https://img.weibo.com/a.png'},
        status=200,
    )

    with override_settings(WEIBO_CONFIG=WEIBO_TEST_CFG):
        resp = api_client.get('/api/users/weibo/callback/', {'code': 'test_code'})

    assert resp.status_code == 200
    data = resp.json()
    assert 'access' in data
    assert data['user']['nickname'] == '微博用户'
    assert data['user']['weibo_uid'] == '1234567'
    # 确认本地账号已创建
    assert User.objects.filter(weibo_uid='1234567').count() == 1


@pytest.mark.django_db
@responses.activate
def test_weibo_callback_binds_existing_user(api_client):
    """callback：二次授权复用已绑定账号，不重复创建。"""
    User.objects.create_user(
        username='wb_1234567', password='x', weibo_uid='1234567', nickname='旧昵称',
    )
    responses.add(
        responses.POST, WEIBO_TEST_CFG['TOKEN_URL'],
        json={'access_token': 'wb_token_456', 'uid': '1234567'},
        status=200,
    )
    responses.add(
        responses.GET, WEIBO_TEST_CFG['USER_INFO_URL'],
        json={'id': 1234567, 'screen_name': '新昵称', 'avatar_large': 'https://img.weibo.com/b.png'},
        status=200,
    )

    with override_settings(WEIBO_CONFIG=WEIBO_TEST_CFG):
        resp = api_client.get('/api/users/weibo/callback/', {'code': 'test_code2'})

    assert resp.status_code == 200
    assert resp.json()['user']['nickname'] == '新昵称'
    # 不应重复创建
    assert User.objects.filter(weibo_uid='1234567').count() == 1


@pytest.mark.django_db
def test_weibo_callback_missing_code_rejected(api_client):
    """callback：缺少 code 参数应返回 400。"""
    with override_settings(WEIBO_CONFIG=WEIBO_TEST_CFG):
        resp = api_client.get('/api/users/weibo/callback/')
    assert resp.status_code == 400
