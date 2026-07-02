"""AI 菜谱 + 购物车集成测试：生成菜谱 → 一键加购。"""

import pytest
from rest_framework.test import APIClient

from apps.products.models import Category, Product
from apps.users.models import User


@pytest.fixture
def auth_client():
    user = User.objects.create_user(username='airecipeuser', password='Str0ng!Pass')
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
def test_ai_recipe_then_add_to_cart(auth_client, products):
    """集成：获取 AI 菜谱 → 解析食材 → 一键加购。"""
    # 1. 生成菜谱
    resp = auth_client.post('/api/ai/recipe/', {
        'ingredients': '鸡蛋、番茄',
        'user_input': '番茄炒蛋',
    }, format='json')
    assert resp.status_code == 200
    recipe = resp.json()
    assert len(recipe['ingredients']) >= 2

    # 2. 模拟一键加购：遍历食材名称，查找商品并加入购物车
    added = 0
    for ingredient_text in recipe['ingredients']:
        for product in products:
            if product.name in ingredient_text:
                resp = auth_client.post('/api/cart/', {
                    'product_id': product.id, 'quantity': 1,
                }, format='json')
                if resp.status_code in (200, 201):
                    added += 1

    assert added >= 2  # 至少匹配到 2 个食材

    # 3. 查看购物车
    resp = auth_client.get('/api/cart/')
    assert resp.status_code == 200
    assert resp.json()['total_count'] >= 2


@pytest.mark.django_db
def test_ai_recipe_without_auth(products):
    """AI 菜谱接口无需鉴权，公开访问。"""
    client = APIClient()
    resp = client.post('/api/ai/recipe/', {
        'ingredients': '土豆',
        'user_input': '',
    }, format='json')
    assert resp.status_code == 200
    assert 'name' in resp.json()
