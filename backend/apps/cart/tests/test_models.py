"""Cart 模型字段约束与行为测试。"""

import pytest
from django.db import IntegrityError

from apps.cart.models import Cart
from apps.products.models import Category, Product
from apps.users.models import User


@pytest.fixture
def user_and_product():
    user = User.objects.create_user(username='buyer1', password='Passw0rd!')
    cat = Category.objects.create(name='水果')
    product = Product.objects.create(name='苹果', category=cat, price=5.00, stock=50)
    return user, product


@pytest.mark.django_db
def test_create_cart_item_ok(user_and_product):
    """购物车条目创建：默认数量 1、选中 True。"""
    user, product = user_and_product
    item = Cart.objects.create(user=user, product=product)
    assert item.quantity == 1
    assert item.selected is True


@pytest.mark.django_db
def test_cart_unique_together_user_product(user_and_product):
    """同一用户同一商品唯一约束：重复插入应触发 IntegrityError。"""
    user, product = user_and_product
    Cart.objects.create(user=user, product=product, quantity=2)
    with pytest.raises(IntegrityError):
        Cart.objects.create(user=user, product=product, quantity=3)


@pytest.mark.django_db
def test_cart_str_representation(user_and_product):
    """__str__ 包含用户、商品、数量。"""
    user, product = user_and_product
    item = Cart.objects.create(user=user, product=product, quantity=3)
    assert 'x3' in str(item)
