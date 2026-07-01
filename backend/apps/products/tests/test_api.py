"""商品模块 API 单元测试。"""

import pytest
from rest_framework.test import APIClient

from apps.products.models import Category, Product


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def sample_data():
    """创建 2 分类 + 4 商品（1 下架）。"""
    cat1 = Category.objects.create(name='水果', sort_order=1)
    cat2 = Category.objects.create(name='蔬菜', sort_order=2)
    Product.objects.create(name='苹果', category=cat1, price=5.00, stock=100, sales=50)
    Product.objects.create(name='香蕉', category=cat1, price=3.50, stock=80, sales=30)
    Product.objects.create(name='西红柿', category=cat2, price=4.00, stock=60, sales=20)
    Product.objects.create(name='下架商品', category=cat2, price=1.00, stock=10, is_active=False)
    return cat1, cat2


@pytest.mark.django_db
def test_category_list(api_client, sample_data):
    """分类列表：返回全部分类，含商品数量。"""
    resp = api_client.get('/api/categories/')
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert data[0]['name'] == '水果'
    assert data[0]['product_count'] == 2  # 苹果+香蕉，下架的不算


@pytest.mark.django_db
def test_product_list_pagination(api_client, sample_data):
    """商品列表：仅返回上架商品，分页。"""
    resp = api_client.get('/api/products/')
    assert resp.status_code == 200
    data = resp.json()
    assert data['count'] == 3  # 4 商品 - 1 下架
    assert 'results' in data


@pytest.mark.django_db
def test_product_list_filter_by_category(api_client, sample_data):
    """商品列表：按分类筛选。"""
    cat1, _ = sample_data
    resp = api_client.get(f'/api/products/?category={cat1.id}')
    assert resp.status_code == 200
    data = resp.json()
    assert data['count'] == 2  # 苹果+香蕉


@pytest.mark.django_db
def test_product_list_search(api_client, sample_data):
    """商品列表：关键词搜索（icontains）。"""
    resp = api_client.get('/api/products/?search=苹果')
    assert resp.status_code == 200
    data = resp.json()
    assert data['count'] == 1
    assert data['results'][0]['name'] == '苹果'


@pytest.mark.django_db
def test_product_list_search_no_result(api_client, sample_data):
    """商品列表：搜索无结果返回空。"""
    resp = api_client.get('/api/products/?search=不存在')
    assert resp.status_code == 200
    assert resp.json()['count'] == 0


@pytest.mark.django_db
def test_product_detail(api_client, sample_data):
    """商品详情：返回全字段。"""
    p = Product.objects.get(name='苹果')
    resp = api_client.get(f'/api/products/{p.id}/')
    assert resp.status_code == 200
    data = resp.json()
    assert data['name'] == '苹果'
    assert data['price'] == '5.00'
    assert data['category_name'] == '水果'


@pytest.mark.django_db
def test_product_detail_not_found(api_client):
    """商品详情：不存在返回 404。"""
    resp = api_client.get('/api/products/99999/')
    assert resp.status_code == 404


@pytest.mark.django_db
def test_product_list_ordering_by_price(api_client, sample_data):
    """商品列表：按价格升序排序。"""
    resp = api_client.get('/api/products/?ordering=price')
    assert resp.status_code == 200
    results = resp.json()['results']
    prices = [float(r['price']) for r in results]
    assert prices == sorted(prices)
