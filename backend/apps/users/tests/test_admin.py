"""Admin 配置测试：验证后台管理定制（商品图片/订单日志/会员启禁用）。"""

import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import AnonymousUser

from apps.products.admin import ProductAdmin, CategoryAdmin
from apps.products.models import Category, Product
from apps.orders.admin import OrderAdmin
from apps.orders.models import Order
from apps.users.admin import CustomUserAdmin
from apps.users.models import User


@pytest.mark.django_db
def test_product_admin_image_preview():
    """ProductAdmin 图片预览方法：有图返回 HTML，无图返回占位。"""
    cat = Category.objects.create(name='水果')
    p1 = Product.objects.create(name='苹果', category=cat, price=5.00, images=['http://x.com/a.png'])
    p2 = Product.objects.create(name='香蕉', category=cat, price=3.00)

    admin = ProductAdmin(Product, AdminSite())
    assert 'img' in admin.image_preview(p1)
    assert admin.image_preview(p2) == '—'


@pytest.mark.django_db
def test_category_admin_product_count():
    """CategoryAdmin 商品数统计：只计算关联商品。"""
    cat = Category.objects.create(name='水果')
    Product.objects.create(name='苹果', category=cat, price=5.00)
    Product.objects.create(name='香蕉', category=cat, price=3.00)

    admin = CategoryAdmin(Category, AdminSite())
    assert admin.product_count(cat) == 2


@pytest.mark.django_db
def test_order_admin_item_count():
    """OrderAdmin 商品数显示。"""
    user = User.objects.create_user(username='admin_test', password='x')
    cat = Category.objects.create(name='水果')
    p = Product.objects.create(name='苹果', category=cat, price=5.00, stock=100)
    order = Order.objects.create(user=user, order_no='TEST001', total_amount=10, address='x', phone='1')
    from apps.orders.models import OrderItem
    OrderItem.objects.create(order=order, product=p, product_name='苹果', quantity=2, unit_price=5)

    admin = OrderAdmin(Order, AdminSite())
    assert admin.item_count(order) == 1


@pytest.mark.django_db
def test_user_admin_order_count():
    """CustomUserAdmin 订单数统计。"""
    user = User.objects.create_user(username='ucount', password='x')
    Order.objects.create(user=user, order_no='O1', total_amount=10, address='x', phone='1')
    Order.objects.create(user=user, order_no='O2', total_amount=20, address='x', phone='1')

    admin = CustomUserAdmin(User, AdminSite())
    assert admin.order_count(user) == 2


@pytest.mark.django_db
def test_user_admin_disable_action():
    """CustomUserAdmin 批量禁用：非 staff 用户被禁用。"""
    u1 = User.objects.create_user(username='dis1', password='x')
    u2 = User.objects.create_user(username='dis2', password='x')
    admin_user = User.objects.create_superuser(username='sup', password='x')

    admin = CustomUserAdmin(User, AdminSite())
    qs = User.objects.filter(username__in=['dis1', 'dis2'])
    # 模拟 request
    class FakeRequest:
        user = admin_user
        _messages = type('M', (), {'add': lambda *a: None})()
    admin.disable_users(FakeRequest(), qs)

    u1.refresh_from_db()
    u2.refresh_from_db()
    assert u1.is_active is False
    assert u2.is_active is False


@pytest.mark.django_db
def test_admin_pages_load():
    """Django Admin 页面可加载：通过 APIClient 验证。"""
    from rest_framework.test import APIClient

    admin_user = User.objects.create_superuser(username='adminload', password='admin123')
    client = APIClient()
    client.force_login(admin_user)

    # 各管理页面应返回 200
    for url in ['/admin/users/user/', '/admin/products/product/', '/admin/products/category/', '/admin/orders/order/']:
        resp = client.get(url)
        assert resp.status_code == 200, f'{url} 返回 {resp.status_code}'
