"""商品收藏单元测试。"""

import pytest
from rest_framework.test import APIClient

from apps.products.models import Category, Favorite, Product
from apps.users.models import User


@pytest.fixture
def auth_client():
    user = User.objects.create_user(username='favuser', password='Str0ng!Pass')
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def product():
    cat = Category.objects.create(name='水果')
    return Product.objects.create(name='苹果', category=cat, price=5.00, stock=100)


@pytest.mark.django_db
def test_favorite_toggle_add(auth_client, product):
    """收藏：未收藏时点击添加收藏。"""
    resp = auth_client.post('/api/favorites/toggle/', {'product_id': product.id}, format='json')
    assert resp.status_code == 201
    assert resp.json()['status'] == 'favorited'
    assert Favorite.objects.filter(product=product).count() == 1


@pytest.mark.django_db
def test_favorite_toggle_remove(auth_client, product):
    """收藏：已收藏时点击取消收藏。"""
    Favorite.objects.create(user=User.objects.get(username='favuser'), product=product)
    resp = auth_client.post('/api/favorites/toggle/', {'product_id': product.id}, format='json')
    assert resp.status_code == 200
    assert resp.json()['status'] == 'unfavorited'
    assert Favorite.objects.filter(product=product).count() == 0


@pytest.mark.django_db
def test_favorite_check(auth_client, product):
    """检查收藏状态。"""
    resp = auth_client.get(f'/api/favorites/check/?product_id={product.id}')
    assert resp.status_code == 200
    assert resp.json()['favorited'] is False

    auth_client.post('/api/favorites/toggle/', {'product_id': product.id}, format='json')
    resp = auth_client.get(f'/api/favorites/check/?product_id={product.id}')
    assert resp.json()['favorited'] is True


@pytest.mark.django_db
def test_favorite_list(auth_client, product):
    """收藏列表：返回已收藏商品信息。"""
    user = User.objects.get(username='favuser')
    Favorite.objects.create(user=user, product=product)

    resp = auth_client.get('/api/favorites/')
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]['product']['name'] == '苹果'


@pytest.mark.django_db
def test_favorite_toggle_nonexistent_product(auth_client):
    """收藏不存在的商品返回 400。"""
    resp = auth_client.post('/api/favorites/toggle/', {'product_id': 99999}, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_favorite_requires_auth():
    """未登录访问收藏返回 401。"""
    client = APIClient()
    resp = client.get('/api/favorites/')
    assert resp.status_code == 401
    resp = client.post('/api/favorites/toggle/', {'product_id': 1}, format='json')
    assert resp.status_code == 401
