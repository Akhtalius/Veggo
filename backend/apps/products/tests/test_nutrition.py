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
    assert totals['protein'] == 31.6
    assert totals['fat'] == 4.0
    assert totals['carbs'] == 28.0
    assert totals['fiber'] == 4.8

    # 验证 per-item 明细
    items = data['items']
    assert len(items) == 3
    # 苹果 x2
    apple_item = next(i for i in items if i['product_id'] == p1.id)
    assert apple_item['total_calories'] == 104.0  # 52 * 2
    assert apple_item['quantity'] == 2
    # 鸡胸肉 x1
    chicken_item = next(i for i in items if i['product_id'] == p2.id)
    assert chicken_item['total_calories'] == 165.0  # 165 * 1
    # 普通商品无营养数据 -> total_calories 为 None
    plain_item = next(i for i in items if i['product_id'] == p3.id)
    assert plain_item['total_calories'] is None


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


@pytest.mark.django_db
def test_sync_nutrition_invalid_fdc_id(products_with_nutrition):
    """无效的 FDC ID 同步返回 502。"""
    p1, _, _ = products_with_nutrition
    user = User.objects.create_user(username='admin', password='p')
    client = APIClient()
    client.force_authenticate(user=user)

    resp = client.post(f'/api/products/{p1.id}/sync-nutrition/', {'fdc_id': '999999999'}, format='json')
    assert resp.status_code == 502
    assert 'FDC ID' in resp.json()['detail']


@pytest.mark.django_db
def test_sync_nutrition_requires_auth(products_with_nutrition):
    """未登录同步营养返回 401。"""
    p1, _, _ = products_with_nutrition
    client = APIClient()
    resp = client.post(f'/api/products/{p1.id}/sync-nutrition/', {'fdc_id': '12345'}, format='json')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_sync_nutrition_product_not_found():
    """同步不存在的商品返回 404。"""
    user = User.objects.create_user(username='admin', password='p')
    client = APIClient()
    client.force_authenticate(user=user)
    resp = client.post('/api/products/99999/sync-nutrition/', {'fdc_id': '12345'}, format='json')
    assert resp.status_code == 404


@pytest.mark.django_db
def test_sync_nutrition_no_fdc_id(products_with_nutrition):
    """不提供 fdc_id 且商品无 fdc_id 返回 400。"""
    p1, _, _ = products_with_nutrition
    user = User.objects.create_user(username='admin', password='p')
    client = APIClient()
    client.force_authenticate(user=user)
    resp = client.post(f'/api/products/{p1.id}/sync-nutrition/', {}, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_nutrition_search_works():
    """配置 API Key 后搜索返回结果。"""
    client = APIClient()
    resp = client.get('/api/nutrition/search/?q=apple')
    assert resp.status_code == 200
    data = resp.json()
    assert data['count'] > 0
    first = data['results'][0]
    assert 'fdc_id' in first
    assert 'description' in first
    assert first['calories'] > 0


@pytest.mark.django_db
def test_nutrition_search_empty_query():
    """空搜索词返回 400。"""
    client = APIClient()
    resp = client.get('/api/nutrition/search/?q=')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_product_detail_includes_fdc_id(products_with_nutrition):
    """商品详情返回 fdc_id 和 nutrition_source 字段。"""
    p1, _, _ = products_with_nutrition
    p1.fdc_id = '1750340'
    p1.nutrition_source = 'USDA FDC #1750340'
    p1.save()
    client = APIClient()
    resp = client.get(f'/api/products/{p1.id}/')
    assert resp.status_code == 200
    data = resp.json()
    assert data['fdc_id'] == '1750340'
    assert data['nutrition_source'] == 'USDA FDC #1750340'
