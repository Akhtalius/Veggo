"""订单模块单元测试：创建/列表/详情/取消/确认/状态机。"""

import pytest
from rest_framework.test import APIClient

from apps.cart.models import Cart
from apps.products.models import Category, Product
from apps.users.models import User
from apps.orders.models import Order, OrderItem


@pytest.fixture
def user_and_cart():
    """创建用户 + 商品 + 购物车条目。"""
    user = User.objects.create_user(username='orderuser', password='Str0ng!Pass')
    cat = Category.objects.create(name='水果')
    p1 = Product.objects.create(name='苹果', category=cat, price=5.00, stock=100)
    p2 = Product.objects.create(name='香蕉', category=cat, price=3.50, stock=80)
    p3 = Product.objects.create(name='芒果', category=cat, price=8.00, stock=50)
    c1 = Cart.objects.create(user=user, product=p1, quantity=3, selected=True)
    c2 = Cart.objects.create(user=user, product=p2, quantity=2, selected=True)
    # 一条未选中的，不应出现在订单中
    c3 = Cart.objects.create(user=user, product=p3, quantity=1, selected=False)
    return user, [c1, c2, c3], [p1, p2, p3]


@pytest.fixture
def auth_client(user_and_cart):
    user, _, _ = user_and_cart
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_create_order_success(auth_client, user_and_cart):
    """创建订单：从选中购物车条目生成，扣库存、清理购物车。"""
    user, [c1, c2, c3], [p1, p2, p3] = user_and_cart
    resp = auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id, c2.id],
        'address': '北京市朝阳区',
        'phone': '13800000000',
    }, format='json')
    assert resp.status_code == 201
    data = resp.json()
    assert data['status'] == 'pending'
    assert data['total_amount'] == '22.00'  # 5*3 + 3.5*2 = 22
    assert len(data['items']) == 2
    # 库存已扣减
    p1.refresh_from_db()
    p2.refresh_from_db()
    assert p1.stock == 97  # 100-3
    assert p2.stock == 78  # 80-2
    # 已选中的购物车条目已删除，未选中的保留
    assert not Cart.objects.filter(id=c1.id).exists()
    assert not Cart.objects.filter(id=c2.id).exists()
    assert Cart.objects.filter(id=c3.id).exists()


@pytest.mark.django_db
def test_create_order_no_selected_items(auth_client):
    """创建订单：没有选中商品应返回 400。"""
    resp = auth_client.post('/api/orders/', {
        'cart_item_ids': [99999],
        'address': 'x', 'phone': '1',
    }, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_create_order_stock_insufficient(auth_client, user_and_cart):
    """创建订单：库存不足应拒绝（事务回滚）。"""
    user, [c1, c2, c3], [p1, p2, p3] = user_and_cart
    # 把库存设为不够
    p1.stock = 1
    p1.save()
    resp = auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id],  # c1 quantity=3 > stock=1
        'address': 'x', 'phone': '1',
    }, format='json')
    assert resp.status_code == 400
    # 事务回滚，库存不变
    p1.refresh_from_db()
    assert p1.stock == 1
    # 订单未创建
    assert Order.objects.count() == 0


@pytest.mark.django_db
def test_order_list_with_status_counts(auth_client, user_and_cart):
    """订单列表：返回状态聚合统计。"""
    user, [c1, c2, c3], _ = user_and_cart
    # 创建一个订单
    auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id], 'address': 'x', 'phone': '1',
    }, format='json')
    resp = auth_client.get('/api/orders/')
    assert resp.status_code == 200
    data = resp.json()
    assert len(data['results']) == 1
    assert 'status_counts' in data
    assert data['status_counts']['pending'] == 1


@pytest.mark.django_db
def test_order_list_filter_by_status(auth_client, user_and_cart):
    """订单列表：按状态筛选。"""
    user, [c1, c2, c3], _ = user_and_cart
    auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id], 'address': 'x', 'phone': '1',
    }, format='json')
    resp = auth_client.get('/api/orders/?status=pending')
    assert resp.status_code == 200
    assert len(resp.json()['results']) == 1
    resp = auth_client.get('/api/orders/?status=completed')
    assert len(resp.json()['results']) == 0


@pytest.mark.django_db
def test_order_detail(auth_client, user_and_cart):
    """订单详情：返回明细列表。"""
    user, [c1, c2, c3], _ = user_and_cart
    resp = auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id, c2.id], 'address': 'x', 'phone': '1',
    }, format='json')
    order_id = resp.json()['id']
    resp = auth_client.get(f'/api/orders/{order_id}/')
    assert resp.status_code == 200
    assert len(resp.json()['items']) == 2


@pytest.mark.django_db
def test_order_cancel_restores_stock(auth_client, user_and_cart):
    """取消订单：恢复库存，状态变为 cancelled。"""
    user, [c1, c2, c3], [p1, p2, p3] = user_and_cart
    resp = auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id], 'address': 'x', 'phone': '1',
    }, format='json')
    order_id = resp.json()['id']
    p1.refresh_from_db()
    stock_after_order = p1.stock  # 97
    resp = auth_client.post(f'/api/orders/{order_id}/cancel/')
    assert resp.status_code == 200
    assert resp.json()['status'] == 'cancelled'
    p1.refresh_from_db()
    assert p1.stock == 100  # 恢复


@pytest.mark.django_db
def test_order_cancel_only_pending(auth_client, user_and_cart):
    """取消订单：非待付款状态应拒绝。"""
    user, [c1, c2, c3], _ = user_and_cart
    resp = auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id], 'address': 'x', 'phone': '1',
    }, format='json')
    order_id = resp.json()['id']
    # 手动改为已付款
    order = Order.objects.get(id=order_id)
    order.status = Order.Status.PAID
    order.save()
    resp = auth_client.post(f'/api/orders/{order_id}/cancel/')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_order_confirm_only_shipped(auth_client, user_and_cart):
    """确认收货：仅已发货可确认。"""
    user, [c1, c2, c3], _ = user_and_cart
    resp = auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id], 'address': 'x', 'phone': '1',
    }, format='json')
    order_id = resp.json()['id']
    # 待付款时确认应失败
    resp = auth_client.post(f'/api/orders/{order_id}/confirm/')
    assert resp.status_code == 400
    # 改为已发货后确认
    order = Order.objects.get(id=order_id)
    order.status = Order.Status.SHIPPED
    order.save()
    resp = auth_client.post(f'/api/orders/{order_id}/confirm/')
    assert resp.status_code == 200
    assert resp.json()['status'] == 'completed'


@pytest.mark.django_db
def test_order_pay_mock_when_unconfigured(auth_client, user_and_cart):
    """支付：未配置支付宝时模拟支付成功。"""
    user, [c1, c2, c3], _ = user_and_cart
    resp = auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id], 'address': 'x', 'phone': '1',
    }, format='json')
    order_id = resp.json()['id']
    resp = auth_client.post(f'/api/orders/{order_id}/pay/')
    assert resp.status_code == 200
    assert resp.json()['paid'] is True
    assert resp.json()['mock'] is True
    order = Order.objects.get(id=order_id)
    assert order.status == 'paid'


@pytest.mark.django_db
def test_order_pay_only_pending(auth_client, user_and_cart):
    """支付：非待付款状态应拒绝。"""
    user, [c1, c2, c3], _ = user_and_cart
    resp = auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id], 'address': 'x', 'phone': '1',
    }, format='json')
    order_id = resp.json()['id']
    # 先模拟支付
    auth_client.post(f'/api/orders/{order_id}/pay/')
    # 再次支付应拒绝
    resp = auth_client.post(f'/api/orders/{order_id}/pay/')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_order_query_pay_status(auth_client, user_and_cart):
    """查询支付状态：返回订单当前付款状态。"""
    user, [c1, c2, c3], _ = user_and_cart
    resp = auth_client.post('/api/orders/', {
        'cart_item_ids': [c1.id], 'address': 'x', 'phone': '1',
    }, format='json')
    order_id = resp.json()['id']
    resp = auth_client.get(f'/api/orders/{order_id}/query-pay/')
    assert resp.status_code == 200
    assert resp.json()['paid'] is False
    # 模拟支付后
    auth_client.post(f'/api/orders/{order_id}/pay/')
    resp = auth_client.get(f'/api/orders/{order_id}/query-pay/')
    assert resp.json()['paid'] is True


@pytest.mark.django_db
def test_order_requires_auth():
    """未登录访问订单列表：返回 401。"""
    client = APIClient()
    resp = client.get('/api/orders/')
    assert resp.status_code == 401
