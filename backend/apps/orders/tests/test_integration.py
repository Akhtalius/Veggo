"""订单+支付集成测试：加购→下单→支付→查询 全链路。"""

import pytest
from rest_framework.test import APIClient

from apps.cart.models import Cart
from apps.products.models import Category, Product
from apps.users.models import User
from apps.orders.models import Order


@pytest.fixture
def auth_client():
    user = User.objects.create_user(username='integbuyer', password='Str0ng!Pass', phone='13800001234')
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def cart_with_items(auth_client):
    """已加购的用户。"""
    user = User.objects.get(username='integbuyer')
    cat = Category.objects.create(name='水果')
    p1 = Product.objects.create(name='苹果', category=cat, price=5.00, stock=100)
    p2 = Product.objects.create(name='香蕉', category=cat, price=3.50, stock=80)
    c1 = Cart.objects.create(user=user, product=p1, quantity=2, selected=True)
    c2 = Cart.objects.create(user=user, product=p2, quantity=3, selected=True)
    return auth_client, [c1, c2], [p1, p2]


@pytest.mark.django_db
def test_full_flow_cart_to_order_to_pay(auth_client, cart_with_items):
    """集成：加购 → 下单 → 模拟支付 → 查询状态。"""
    client, [c1, c2], [p1, p2] = cart_with_items

    # 1. 创建订单
    resp = client.post('/api/orders/', {
        'cart_item_ids': [c1.id, c2.id],
        'address': '北京市朝阳区',
        'phone': '13800001234',
    }, format='json')
    assert resp.status_code == 201
    order_id = resp.json()['id']
    assert resp.json()['status'] == 'pending'
    assert resp.json()['total_amount'] == '20.50'  # 5*2 + 3.5*3

    # 2. 模拟支付（未配置支付宝，自动模拟成功）
    resp = client.post(f'/api/orders/{order_id}/pay/')
    assert resp.status_code == 200
    assert resp.json()['paid'] is True

    # 3. 查询支付状态
    resp = client.get(f'/api/orders/{order_id}/query-pay/')
    assert resp.status_code == 200
    assert resp.json()['paid'] is True
    assert resp.json()['status'] == 'paid'


@pytest.mark.django_db
def test_full_flow_cancel_restores_stock(auth_client, cart_with_items):
    """集成：下单 → 取消 → 库存恢复。"""
    client, [c1, c2], [p1, p2] = cart_with_items

    resp = client.post('/api/orders/', {
        'cart_item_ids': [c1.id],
        'address': 'x', 'phone': '1',
    }, format='json')
    order_id = resp.json()['id']

    # 取消前库存
    p1.refresh_from_db()
    assert p1.stock == 98  # 100-2

    # 取消
    resp = client.post(f'/api/orders/{order_id}/cancel/')
    assert resp.status_code == 200
    assert resp.json()['status'] == 'cancelled'

    # 库存恢复
    p1.refresh_from_db()
    assert p1.stock == 100


@pytest.mark.django_db
def test_order_list_filter_and_detail(auth_client, cart_with_items):
    """集成：下单 → 列表筛选 → 详情。"""
    client, [c1, c2], _ = cart_with_items

    # 创建两个订单
    resp1 = client.post('/api/orders/', {
        'cart_item_ids': [c1.id], 'address': 'x', 'phone': '1',
    }, format='json')
    # c1 已被删除，用 c2
    resp2 = client.post('/api/orders/', {
        'cart_item_ids': [c2.id], 'address': 'y', 'phone': '2',
    }, format='json')

    # 列表
    resp = client.get('/api/orders/')
    assert resp.status_code == 200
    assert len(resp.json()['results']) == 2
    assert resp.json()['status_counts']['pending'] == 2

    # 筛选 pending
    resp = client.get('/api/orders/?status=pending')
    assert len(resp.json()['results']) == 2

    # 详情
    resp = client.get(f'/api/orders/{resp1.json()["id"]}/')
    assert resp.status_code == 200
    assert len(resp.json()['items']) == 1


@pytest.mark.django_db
def test_cannot_pay_non_pending_order(auth_client, cart_with_items):
    """集成：已付款订单不能重复支付。"""
    client, [c1, c2], _ = cart_with_items
    resp = client.post('/api/orders/', {
        'cart_item_ids': [c1.id], 'address': 'x', 'phone': '1',
    }, format='json')
    order_id = resp.json()['id']

    # 第一次支付成功
    client.post(f'/api/orders/{order_id}/pay/')
    # 再次支付应拒绝
    resp = client.post(f'/api/orders/{order_id}/pay/')
    assert resp.status_code == 400
