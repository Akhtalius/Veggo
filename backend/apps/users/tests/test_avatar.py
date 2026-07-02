"""头像上传测试。"""

import io

import pytest
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from apps.users.models import User


def _create_image(ext='png'):
    """生成一张最小化的测试图片。"""
    image = Image.new('RGB', (100, 100), color='red')
    buffer = io.BytesIO()
    image.save(buffer, format=ext.upper())
    buffer.seek(0)
    content_type = f'image/{ext}' if ext != 'jpg' else 'image/jpeg'
    return SimpleUploadedFile(f'test.{ext}', buffer.getvalue(), content_type=content_type)


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def auth_client(client):
    user = User.objects.create_user(username='avataruser', password='Str0ng!Pass', nickname='Avatar')
    client.force_authenticate(user=user)
    return client, user


@pytest.mark.django_db
def test_upload_avatar_success(auth_client):
    """上传合法图片后，用户 avatar 字段应更新并返回 URL。"""
    client, user = auth_client
    image = _create_image('png')

    resp = client.post('/api/users/me/avatar/', {'avatar': image}, format='multipart')

    assert resp.status_code == 200
    data = resp.json()
    assert data['detail'] == '头像上传成功'
    assert 'avatar' in data
    assert data['avatar'].startswith('http')
    user.refresh_from_db()
    assert user.avatar == data['avatar']
    assert default_storage.exists(f'avatars/user_{user.id}.png')


@pytest.mark.django_db
def test_upload_avatar_requires_login(client):
    """未登录上传头像应返回 401。"""
    image = _create_image('png')
    resp = client.post('/api/users/me/avatar/', {'avatar': image}, format='multipart')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_upload_avatar_rejects_non_image(auth_client):
    """上传非图片文件应返回 400。"""
    client, _ = auth_client
    fake_file = SimpleUploadedFile('test.txt', b'not an image', content_type='text/plain')
    resp = client.post('/api/users/me/avatar/', {'avatar': fake_file}, format='multipart')
    assert resp.status_code == 400
    assert '仅支持' in resp.json()['detail']


@pytest.mark.django_db
def test_upload_avatar_rejects_oversized(auth_client):
    """上传超过 2MB 的图片应返回 400。"""
    client, _ = auth_client
    # 构造一个声明为 image/png 但大小超过 2MB 的文件
    large_bytes = b'\x89PNG\r\n\x1a\n' + b'0' * (2 * 1024 * 1024 + 100)
    large_file = SimpleUploadedFile('large.png', large_bytes, content_type='image/png')

    resp = client.post('/api/users/me/avatar/', {'avatar': large_file}, format='multipart')
    assert resp.status_code == 400
    assert '不能超过 2MB' in resp.json()['detail']
