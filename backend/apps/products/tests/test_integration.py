"""商品+购物车集成测试：浏览→加购→修改→删除→合并 完整链路。"""

import pytest
from rest_framework.test import APIClient

from apps.products.models import Category, Product
from apps.users.models import User


@pytest.fixture
def auth_client():
    """已认证客户端。"""
    user = User.objects.create_user(username='integuser', password='Str0ng!Pass')
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def products():
    cat = Category.objects.create(name='水果')
    p1 = Product.objects.create(name='苹果', category=cat, price=5.00, stock=100)
    p2 = Product.objects.create(name='香蕉', category=cat, price=3.50, stock=80)
    return p1, p2


@pytest.mark.django_db
def test_browse_then_add_to_cart(auth_client, products):
    """集成：浏览商品 → 加入购物车 → 查看购物车。"""
    p1, _ = products

    # 1. 浏览商品详情
    resp = auth_client.get(f'/api/products/{p1.id}/')
    assert resp.status_code == 200

    # 2. 加入购物车
    resp = auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 2}, format='json')
    assert resp.status_code == 201

    # 3. 查看购物车
    resp = auth_client.get('/api/cart/')
    assert resp.status_code == 200
    data = resp.json()
    assert data['total_count'] == 2
    assert len(data['items']) == 1


@pytest.mark.django_db
def test_cart_modify_and_delete(auth_client, products):
    """集成：加购 → 修改数量 → 修改选中 → 删除。"""
    p1, _ = products

    # 加购
    resp = auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 1}, format='json')
    cart_id = resp.json()['id']

    # 修改数量
    resp = auth_client.patch(f'/api/cart/{cart_id}/', {'quantity': 5}, format='json')
    assert resp.status_code == 200
    assert resp.json()['quantity'] == 5

    # 取消选中
    resp = auth_client.patch(f'/api/cart/{cart_id}/', {'selected': False}, format='json')
    assert resp.status_code == 200
    assert resp.json()['selected'] is False

    # 删除
    resp = auth_client.delete(f'/api/cart/{cart_id}/')
    assert resp.status_code == 204


@pytest.mark.django_db
def test_cart_merge_from_local(auth_client, products):
    """集成：模拟本地购物车合并到后端。"""
    p1, p2 = products

    # 后端预先有 p1
    auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 1}, format='json')

    # 合并 p1(累加) + p2(新建)
    resp = auth_client.post('/api/cart/merge/', {
        'items': [
            {'product_id': p1.id, 'quantity': 2},
            {'product_id': p2.id, 'quantity': 3},
        ],
    }, format='json')
    assert resp.status_code == 200

    # 验证合并结果
    resp = auth_client.get('/api/cart/')
    items = {item['product']['id']: item['quantity'] for item in resp.json()['items']}
    assert items[p1.id] == 3  # 1+2
    assert items[p2.id] == 3


@pytest.mark.django_db
def test_product_search_then_add(auth_client, products):
    """集成：搜索商品 → 加购。"""
    # 搜索
    resp = auth_client.get('/api/products/?search=苹果')
    assert resp.status_code == 200
    product_id = resp.json()['results'][0]['id']

    # 加购
    resp = auth_client.post('/api/cart/', {'product_id': product_id, 'quantity': 1}, format='json')
    assert resp.status_code == 201
