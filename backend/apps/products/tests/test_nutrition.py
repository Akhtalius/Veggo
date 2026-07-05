"""营养分析单元测试。"""

import pytest
from rest_framework.test import APIClient

from apps.cart.models import Cart
from apps.products.models import Category, Product
from apps.users.models import User


@pytest.fixture
def products_with_nutrition():
    cat = Category.objects.create(name='水果')
    p1 = Product.objects.create(
        name='苹果', category=cat, price=5.00, stock=100,
        calories=52, protein=0.3, fat=0.2, carbs=14, fiber=2.4,
    )
    p2 = Product.objects.create(
        name='鸡胸肉', category=cat, price=15.00, stock=50,
        calories=165, protein=31, fat=3.6, carbs=0, fiber=0,
    )
    p3 = Product.objects.create(
        name='普通商品', category=cat, price=10.00, stock=30,
    )
    return p1, p2, p3


@pytest.mark.django_db
def test_product_detail_includes_nutrition(products_with_nutrition):
    """商品详情 API 返回营养字段。"""
    p1, _, _ = products_with_nutrition
    client = APIClient()
    resp = client.get(f'/api/products/{p1.id}/')
    assert resp.status_code == 200
    data = resp.json()
    assert float(data['calories']) == 52.0
    assert float(data['protein']) == 0.3
    assert float(data['fat']) == 0.2
    assert float(data['carbs']) == 14.0
    assert float(data['fiber']) == 2.4


@pytest.mark.django_db
def test_product_detail_nutrition_null(products_with_nutrition):
    """无营养数据的商品返回 null 字段。"""
    _, _, p3 = products_with_nutrition
    client = APIClient()
    resp = client.get(f'/api/products/{p3.id}/')
    assert resp.status_code == 200
    data = resp.json()
    assert data['calories'] is None
    assert data['protein'] is None
    assert data['fat'] is None
    assert data['carbs'] is None
    assert data['fiber'] is None


@pytest.mark.django_db
def test_cart_nutrition_summary(products_with_nutrition):
    """购物车营养汇总：聚合有营养数据的商品。"""
    p1, p2, p3 = products_with_nutrition
    user = User.objects.create_user(username='nutuser', password='p')
    client = APIClient()
    client.force_authenticate(user=user)

    Cart.objects.create(user=user, product=p1, quantity=2)
    Cart.objects.create(user=user, product=p2, quantity=1)
    Cart.objects.create(user=user, product=p3, quantity=3)

    resp = client.get('/api/cart/nutrition/')
    assert resp.status_code == 200
    data = resp.json()
    assert data['has_nutrition'] is True
    assert data['item_count'] == 3
    totals = data['totals']
    # 苹果 52*2 + 鸡胸肉 165*1 = 269 kcal
    assert totals['calories'] == 269.0
    assert totals['protein'] == 31.6  # 0.3*2 + 31*1
    assert totals['fat'] == 4.0      # 0.2*2 + 3.6*1
    assert totals['carbs'] == 28.0   # 14*2 + 0*1
    assert totals['fiber'] == 4.8    # 2.4*2 + 0*1


@pytest.mark.django_db
def test_cart_nutrition_empty():
    """空购物车营养汇总返回全零。"""
    user = User.objects.create_user(username='empty', password='p')
    client = APIClient()
    client.force_authenticate(user=user)

    resp = client.get('/api/cart/nutrition/')
    assert resp.status_code == 200
    data = resp.json()
    assert data['has_nutrition'] is False
    assert data['item_count'] == 0
    assert data['totals']['calories'] == 0


@pytest.mark.django_db
def test_cart_nutrition_requires_auth():
    """未登录访问营养汇总返回 401。"""
    client = APIClient()
    resp = client.get('/api/cart/nutrition/')
    assert resp.status_code == 401
