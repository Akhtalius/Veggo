"""短信验证码模块单元测试：发送/注册/登录/校验。"""

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.users.models import User
from apps.users.sms_service import send_code, verify_code

TEST_PHONE = '13800001234'


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture(autouse=True)
def clear_cache():
    """每个测试前后清空 cache，避免验证码跨用例污染。"""
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
def test_sms_send_success(api_client):
    """发送验证码：合法手机号返回 200。"""
    resp = api_client.post('/api/users/sms/send/', {'phone': TEST_PHONE}, format='json')
    assert resp.status_code == 200
    assert '已发送' in resp.json()['detail']


@pytest.mark.django_db
def test_sms_send_invalid_phone_rejected(api_client):
    """发送验证码：非法手机号格式应 400。"""
    resp = api_client.post('/api/users/sms/send/', {'phone': '12345'}, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_sms_send_rate_limit(api_client):
    """发送验证码：60s 内重复发送应被限流。"""
    resp1 = api_client.post('/api/users/sms/send/', {'phone': TEST_PHONE}, format='json')
    assert resp1.status_code == 200
    resp2 = api_client.post('/api/users/sms/send/', {'phone': TEST_PHONE}, format='json')
    assert resp2.status_code == 400
    assert '频繁' in resp2.json()['detail']


@pytest.mark.django_db
def test_verify_code_correct():
    """verify_code：正确验证码校验通过，且一次性失效。"""
    send_code(TEST_PHONE)
    assert verify_code(TEST_PHONE, '123456') is True
    # 二次校验应失败（已失效）
    assert verify_code(TEST_PHONE, '123456') is False


@pytest.mark.django_db
def test_verify_code_wrong():
    """verify_code：错误验证码校验失败。"""
    send_code(TEST_PHONE)
    assert verify_code(TEST_PHONE, '000000') is False


@pytest.mark.django_db
def test_sms_register_success(api_client):
    """验证码注册：手机号+验证码+密码，创建用户并返回 JWT。"""
    # 先发送验证码
    api_client.post('/api/users/sms/send/', {'phone': TEST_PHONE}, format='json')
    # 注册
    resp = api_client.post('/api/users/sms/register/', {
        'phone': TEST_PHONE, 'code': '123456', 'password': 'Str0ng!Pass',
    }, format='json')
    assert resp.status_code == 201
    data = resp.json()
    assert 'access' in data
    assert data['user']['phone'] == TEST_PHONE
    # 密码已设置（非明文）
    user = User.objects.get(phone=TEST_PHONE)
    assert user.check_password('Str0ng!Pass') is True
    assert user.password != 'Str0ng!Pass'


@pytest.mark.django_db
def test_sms_register_wrong_code(api_client):
    """验证码注册：错误验证码应 400。"""
    api_client.post('/api/users/sms/send/', {'phone': TEST_PHONE}, format='json')
    resp = api_client.post('/api/users/sms/register/', {
        'phone': TEST_PHONE, 'code': '000000', 'password': 'Str0ng!Pass',
    }, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_sms_register_duplicate_phone(api_client):
    """验证码注册：已注册手机号应 400。"""
    User.objects.create_user(username=TEST_PHONE, password='x', phone=TEST_PHONE)
    api_client.post('/api/users/sms/send/', {'phone': TEST_PHONE}, format='json')
    resp = api_client.post('/api/users/sms/register/', {
        'phone': TEST_PHONE, 'code': '123456', 'password': 'Str0ng!Pass',
    }, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_sms_login_success(api_client):
    """验证码登录：已注册用户用验证码登录返回 JWT。"""
    User.objects.create_user(username=TEST_PHONE, password='Str0ng!Pass', phone=TEST_PHONE)
    api_client.post('/api/users/sms/send/', {'phone': TEST_PHONE}, format='json')
    resp = api_client.post('/api/users/sms/login/', {
        'phone': TEST_PHONE, 'code': '123456',
    }, format='json')
    assert resp.status_code == 200
    assert 'access' in resp.json()


@pytest.mark.django_db
def test_sms_login_unregistered(api_client):
    """验证码登录：未注册手机号应 404。"""
    api_client.post('/api/users/sms/send/', {'phone': TEST_PHONE}, format='json')
    resp = api_client.post('/api/users/sms/login/', {
        'phone': TEST_PHONE, 'code': '123456',
    }, format='json')
    assert resp.status_code == 404


@pytest.mark.django_db
def test_sms_login_wrong_code(api_client):
    """验证码登录：错误验证码应 400。"""
    User.objects.create_user(username=TEST_PHONE, password='x', phone=TEST_PHONE)
    api_client.post('/api/users/sms/send/', {'phone': TEST_PHONE}, format='json')
    resp = api_client.post('/api/users/sms/login/', {
        'phone': TEST_PHONE, 'code': '000000',
    }, format='json')
    assert resp.status_code == 400
