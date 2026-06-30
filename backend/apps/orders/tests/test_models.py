"""Order / OrderItem 模型字段约束与状态机测试。"""

from decimal import Decimal

import pytest

from apps.orders.models import Order, OrderItem
from apps.products.models import Category, Product
from apps.users.models import User


@pytest.fixture
def order_with_item():
    user = User.objects.create_user(username='buyer', password='Passw0rd!')
    cat = Category.objects.create(name='水果')
    product = Product.objects.create(name='苹果', category=cat, price=5.00, stock=50)
    order = Order.objects.create(
        user=user, order_no='NO20260630001', total_amount=15.00,
        address='北京市朝阳区', phone='13800000000',
    )
    item = OrderItem.objects.create(
        order=order, product=product, product_name='苹果', quantity=3, unit_price=5.00,
    )
    return order, item


@pytest.mark.django_db
def test_create_order_default_status_pending(order_with_item):
    """订单创建：默认状态为待付款。"""
    order, _ = order_with_item
    assert order.status == Order.Status.PENDING
    assert str(order) == 'NO20260630001(pending)'


@pytest.mark.django_db
def test_order_no_unique(order_with_item):
    """订单编号唯一约束：重复应触发 IntegrityError。"""
    order, _ = order_with_item
    user = order.user
    with pytest.raises(Exception):
        Order.objects.create(
            user=user, order_no=order.order_no, total_amount=1.00,
            address='x', phone='1',
        )


@pytest.mark.django_db
def test_state_machine_legal_transition(order_with_item):
    """状态机：pending→paid→shipped→completed 合法。"""
    order, _ = order_with_item
    assert order.can_transition_to(Order.Status.PAID) is True
    order.status = Order.Status.PAID
    order.save()
    assert order.can_transition_to(Order.Status.SHIPPED) is True
    order.status = Order.Status.SHIPPED
    order.save()
    assert order.can_transition_to(Order.Status.COMPLETED) is True


@pytest.mark.django_db
def test_state_machine_illegal_transition(order_with_item):
    """状态机：paid→cancelled 非法跃迁。"""
    order, _ = order_with_item
    order.status = Order.Status.PAID
    order.save()
    assert order.can_transition_to(Order.Status.CANCELLED) is False


@pytest.mark.django_db
def test_pending_can_cancel(order_with_item):
    """状态机：pending→cancelled 合法。"""
    order, _ = order_with_item
    assert order.can_transition_to(Order.Status.CANCELLED) is True


@pytest.mark.django_db
def test_order_item_subtotal(order_with_item):
    """订单明细小计：单价 × 数量。"""
    _, item = order_with_item
    assert item.subtotal == Decimal('15.00')


@pytest.mark.django_db
def test_order_item_snapshot_fields(order_with_item):
    """订单明细快照：product_name 与 unit_price 独立于商品当前值。"""
    _, item = order_with_item
    assert item.product_name == '苹果'
    assert item.unit_price == Decimal('5.00')
