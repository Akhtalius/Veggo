"""购物车 API 单元测试。"""

import pytest
from rest_framework.test import APIClient

from apps.products.models import Category, Product
from apps.users.models import User


@pytest.fixture
def user_and_products():
    """创建用户 + 分类 + 2 商品。"""
    user = User.objects.create_user(username='cartuser', password='Str0ng!Pass')
    cat = Category.objects.create(name='水果')
    p1 = Product.objects.create(name='苹果', category=cat, price=5.00, stock=100)
    p2 = Product.objects.create(name='香蕉', category=cat, price=3.50, stock=80)
    return user, p1, p2


@pytest.fixture
def auth_client(user_and_products):
    """已认证的 APIClient。"""
    user, _, _ = user_and_products
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_cart_list_empty(auth_client):
    """空购物车列表：返回空 + 总价 0。"""
    resp = auth_client.get('/api/cart/')
    assert resp.status_code == 200
    data = resp.json()
    assert data['items'] == []
    assert data['total_count'] == 0
    assert data['selected_total'] == 0


@pytest.mark.django_db
def test_cart_add_success(auth_client, user_and_products):
    """添加购物车成功。"""
    _, p1, _ = user_and_products
    resp = auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 2}, format='json')
    assert resp.status_code == 201
    assert resp.json()['quantity'] == 2


@pytest.mark.django_db
def test_cart_add_accumulate(auth_client, user_and_products):
    """重复添加同一商品：数量累加。"""
    _, p1, _ = user_and_products
    auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 2}, format='json')
    resp = auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 3}, format='json')
    assert resp.status_code == 201
    assert resp.json()['quantity'] == 5


@pytest.mark.django_db
def test_cart_add_stock_exceeded(auth_client, user_and_products):
    """添加数量超过库存：返回 400。"""
    _, p1, _ = user_and_products
    resp = auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 999}, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_cart_add_nonexistent_product(auth_client):
    """添加不存在的商品：返回 400。"""
    resp = auth_client.post('/api/cart/', {'product_id': 99999, 'quantity': 1}, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_cart_update_quantity(auth_client, user_and_products):
    """修改数量。"""
    _, p1, _ = user_and_products
    add_resp = auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 1}, format='json')
    cart_id = add_resp.json()['id']
    resp = auth_client.patch(f'/api/cart/{cart_id}/', {'quantity': 5}, format='json')
    assert resp.status_code == 200
    assert resp.json()['quantity'] == 5


@pytest.mark.django_db
def test_cart_update_selected(auth_client, user_and_products):
    """修改选中状态。"""
    _, p1, _ = user_and_products
    add_resp = auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 1}, format='json')
    cart_id = add_resp.json()['id']
    resp = auth_client.patch(f'/api/cart/{cart_id}/', {'selected': False}, format='json')
    assert resp.status_code == 200
    assert resp.json()['selected'] is False


@pytest.mark.django_db
def test_cart_delete(auth_client, user_and_products):
    """删除购物车条目。"""
    _, p1, _ = user_and_products
    add_resp = auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 1}, format='json')
    cart_id = add_resp.json()['id']
    resp = auth_client.delete(f'/api/cart/{cart_id}/')
    assert resp.status_code == 204


@pytest.mark.django_db
def test_cart_clear(auth_client, user_and_products):
    """清空购物车。"""
    _, p1, p2 = user_and_products
    auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 1}, format='json')
    auth_client.post('/api/cart/', {'product_id': p2.id, 'quantity': 2}, format='json')
    resp = auth_client.delete('/api/cart/clear/')
    assert resp.status_code == 200
    # 确认清空
    list_resp = auth_client.get('/api/cart/')
    assert list_resp.json()['total_count'] == 0


@pytest.mark.django_db
def test_cart_merge(auth_client, user_and_products):
    """合并本地购物车：已存在的累加，不存在的新建。"""
    _, p1, p2 = user_and_products
    # 预先添加 p1
    auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 1}, format='json')
    # 合并 p1(累加) + p2(新建)
    resp = auth_client.post('/api/cart/merge/', {
        'items': [
            {'product_id': p1.id, 'quantity': 2},
            {'product_id': p2.id, 'quantity': 3},
        ],
    }, format='json')
    assert resp.status_code == 200
    list_resp = auth_client.get('/api/cart/')
    items = {item['product']['id']: item['quantity'] for item in list_resp.json()['items']}
    assert items[p1.id] == 3  # 1+2
    assert items[p2.id] == 3


@pytest.mark.django_db
def test_cart_requires_auth():
    """未登录访问购物车：返回 401。"""
    client = APIClient()
    resp = client.get('/api/cart/')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_cart_subtotal_calculation(auth_client, user_and_products):
    """小计金额计算：单价 × 数量。"""
    _, p1, _ = user_and_products
    auth_client.post('/api/cart/', {'product_id': p1.id, 'quantity': 3}, format='json')
    resp = auth_client.get('/api/cart/')
    item = resp.json()['items'][0]
    assert float(item['subtotal']) == 15.00  # 5.00 × 3
