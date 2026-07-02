"""商品收藏集成测试：浏览→收藏→检查状态→列表→取消 完整链路。"""

import pytest
from rest_framework.test import APIClient

from apps.products.models import Category, Favorite, Product
from apps.users.models import User


@pytest.fixture
def auth_client():
    user = User.objects.create_user(username='favinteguser', password='Str0ng!Pass')
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


@pytest.fixture
def products():
    cat = Category.objects.create(name='水果')
    return [
        Product.objects.create(name='苹果', category=cat, price=5.00, stock=100),
        Product.objects.create(name='香蕉', category=cat, price=3.50, stock=80),
        Product.objects.create(name='橙子', category=cat, price=6.00, stock=60),
    ]


@pytest.mark.django_db
def test_browse_then_favorite_then_list_then_remove(auth_client, products):
    """集成：浏览商品 → 收藏两个 → 列表验证 → 取消一个 → 列表变化。"""
    client, user = auth_client

    # 1. 浏览商品详情
    for p in [products[0], products[1]]:
        resp = client.get(f'/api/products/{p.id}/')
        assert resp.status_code == 200

    # 2. 收藏两个商品
    for p in [products[0], products[1]]:
        resp = client.post('/api/favorites/toggle/', {'product_id': p.id}, format='json')
        assert resp.status_code == 201
        assert resp.json()['status'] == 'favorited'

    # 3. 检查收藏状态
    resp = client.get(f'/api/favorites/check/?product_id={products[0].id}')
    assert resp.json()['favorited'] is True
    resp = client.get(f'/api/favorites/check/?product_id={products[2].id}')
    assert resp.json()['favorited'] is False

    # 4. 收藏列表
    resp = client.get('/api/favorites/')
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    names = {item['product']['name'] for item in data}
    assert names == {'苹果', '香蕉'}

    # 5. 取消收藏一个
    resp = client.post('/api/favorites/toggle/', {'product_id': products[0].id}, format='json')
    assert resp.status_code == 200
    assert resp.json()['status'] == 'unfavorited'
    assert Favorite.objects.filter(user=user, product=products[0]).count() == 0

    # 6. 列表只剩一个
    resp = client.get('/api/favorites/')
    assert len(resp.json()) == 1
    assert resp.json()[0]['product']['name'] == '香蕉'


@pytest.mark.django_db
def test_favorite_flow_unauthenticated():
    """集成：未登录用户不能访问收藏（toggle + 列表 + 状态检查）。"""
    client = APIClient()

    resp = client.get('/api/favorites/')
    assert resp.status_code == 401

    resp = client.post('/api/favorites/toggle/', {'product_id': 1}, format='json')
    assert resp.status_code == 401

    resp = client.get('/api/favorites/check/?product_id=1')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_favorite_toggle_idempotent(auth_client, products):
    """集成：重复收藏同一商品应返回已收藏状态（幂等）。"""
    client, user = auth_client

    # 第一次收藏
    resp = client.post('/api/favorites/toggle/', {'product_id': products[0].id}, format='json')
    assert resp.status_code == 201

    # 第二次收藏同一商品（应不报错，返回已收藏）
    resp = client.post('/api/favorites/toggle/', {'product_id': products[0].id}, format='json')
    assert resp.status_code == 200
    assert resp.json()['status'] == 'unfavorited'

    # 再次收藏
    resp = client.post('/api/favorites/toggle/', {'product_id': products[0].id}, format='json')
    assert resp.status_code == 201
    assert resp.json()['status'] == 'favorited'
