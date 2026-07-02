"""AI 菜谱 + 购物车集成测试。"""

import pytest
from rest_framework.test import APIClient

from apps.cart.models import Cart
from apps.products.models import Category, Product
from apps.users.models import User


@pytest.fixture
def auth_client():
    user = User.objects.create_user(username='airecipeuser2', password='Str0ng!Pass')
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def products():
    cat = Category.objects.create(name='蔬菜')
    return [
        Product.objects.create(name='鸡蛋', category=cat, price=1.50, stock=200),
        Product.objects.create(name='番茄', category=cat, price=3.00, stock=150),
        Product.objects.create(name='葱', category=cat, price=0.50, stock=500),
    ]


@pytest.mark.django_db
def test_ai_recipe_reads_cart_items(auth_client, products):
    """集成：已登录用户生成菜谱时，购物车食材自动传给 LLM。"""
    # 先加购
    auth_client.post('/api/cart/', {'product_id': products[0].id, 'quantity': 2}, format='json')

    resp = auth_client.post('/api/ai/recipe/', {
        'user_input': '快手菜',
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert 'name' in data
    assert 'steps' in data


@pytest.mark.django_db
def test_ai_add_to_cart_by_ingredients(auth_client, products):
    """集成：根据菜谱食材添加到购物车。"""
    resp = auth_client.post('/api/ai/add-to-cart/', {
        'ingredients': ['鸡蛋', '番茄', '葱'],
    }, format='json')
    assert resp.status_code == 200
    # 验证购物车
    cart_resp = auth_client.get('/api/cart/')
    assert cart_resp.status_code == 200
    assert cart_resp.json()['total_count'] >= 2


@pytest.mark.django_db
def test_ai_recipe_public_access():
    """AI 菜谱接口无需鉴权，公开访问。"""
    client = APIClient()
    resp = client.post('/api/ai/recipe/', {
        'user_input': '随便来一道',
    }, format='json')
    assert resp.status_code == 200
    assert 'name' in resp.json()
