"""AI 菜谱 + 购物车集成测试——家常套餐版。"""

import pytest
from rest_framework.test import APIClient

from apps.cart.models import Cart
from apps.products.models import Category, Product
from apps.users.models import User


@pytest.fixture
def auth_client():
    user = User.objects.create_user(username='mealuser3', password='Str0ng!Pass')
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def products():
    cat = Category.objects.create(name='蔬菜')
    return [
        Product.objects.create(name='鸡蛋', category=cat, price=1.50, stock=200),
        Product.objects.create(name='番茄', category=cat, price=3.00, stock=150),
        Product.objects.create(name='黄瓜', category=cat, price=2.00, stock=100),
        Product.objects.create(name='西兰花', category=cat, price=6.50, stock=80),
    ]


@pytest.mark.django_db
def test_meal_reads_cart_and_returns_plan(auth_client, products):
    """套餐生成：已登录用户购物车食材自动传入。"""
    auth_client.post('/api/cart/', {'product_id': products[0].id, 'quantity': 2}, format='json')
    resp = auth_client.post('/api/ai/recipe/', {'user_input': '清淡点'}, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert 'meal_name' in data
    assert 'dishes' in data
    assert 'soup' in data


@pytest.mark.django_db
def test_meal_add_to_cart(auth_client, products):
    """一键加购：只添加 need_ingredients，验证购物车中有匹配的商品。"""
    resp = auth_client.post('/api/ai/add-to-cart/', {
        'ingredients': ['鸡蛋 3个', '番茄 2个', '西兰花'],
    }, format='json')
    assert resp.status_code == 200
    assert resp.json()['added_count'] >= 2
    assert len(resp.json().get('not_found', [])) <= 1

    # 验证购物车中具体有匹配的商品
    cart_resp = auth_client.get('/api/cart/')
    cart_items = {item['product']['name'] for item in cart_resp.json()['items']}
    expected = {'鸡蛋', '番茄', '西兰花'}
    matched = cart_items & expected
    assert len(matched) >= 2, f'购物车匹配商品: {matched}, 期望匹配至少 2 个'


@pytest.mark.django_db
def test_meal_public_access():
    client = APIClient()
    resp = client.post('/api/ai/recipe/', {'user_input': '推荐'}, format='json')
    assert resp.status_code == 200
    assert 'dishes' in resp.json()
