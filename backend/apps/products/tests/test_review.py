"""商品评价单元测试。"""

import pytest
from rest_framework.test import APIClient

from apps.products.models import Category, Product, Review
from apps.users.models import User


@pytest.fixture
def auth_client():
    user = User.objects.create_user(username='revuser', password='Str0ng!Pass', nickname='评论者')
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


@pytest.fixture
def product():
    cat = Category.objects.create(name='水果')
    return Product.objects.create(name='苹果', category=cat, price=5.00, stock=100)


@pytest.mark.django_db
def test_create_review_success(auth_client, product):
    """发表评价：登录用户发表 1-5 星评价成功。"""
    client, user = auth_client

    resp = client.post(f'/api/products/{product.id}/reviews/', {
        'rating': 5,
        'content': '非常新鲜，包装完好！',
    }, format='json')
    assert resp.status_code == 201
    data = resp.json()
    assert data['rating'] == 5
    assert data['content'] == '非常新鲜，包装完好！'
    assert data['username'] == '评论者'

    assert Review.objects.filter(user=user, product=product).count() == 1


@pytest.mark.django_db
def test_list_reviews(auth_client, product):
    """评价列表：返回商品所有评价。"""
    client, user = auth_client
    user2 = User.objects.create_user(username='user2', password='p', nickname='Another')
    Review.objects.create(user=user, product=product, rating=4, content='不错')
    Review.objects.create(user=user2, product=product, rating=5, content='很棒')

    resp = client.get(f'/api/products/{product.id}/reviews/')
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert data[0]['rating'] == 5  # 按时间倒序，最新的在前


@pytest.mark.django_db
def test_duplicate_review_rejected(auth_client, product):
    """重复评价：同一用户同一商品只能评价一次。"""
    client, user = auth_client
    Review.objects.create(user=user, product=product, rating=3, content='还行')

    resp = client.post(f'/api/products/{product.id}/reviews/', {
        'rating': 4,
        'content': '第二次评价',
    }, format='json')
    assert resp.status_code == 400
    assert '已评价' in resp.json()['detail']


@pytest.mark.django_db
def test_create_review_requires_auth(product):
    """未登录发表评价返回 401。"""
    client = APIClient()
    resp = client.post(f'/api/products/{product.id}/reviews/', {
        'rating': 5,
        'content': '好',
    }, format='json')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_create_review_invalid_product(auth_client):
    """评价不存在的商品返回 404。"""
    client, _ = auth_client
    resp = client.post('/api/products/99999/reviews/', {
        'rating': 5,
        'content': '好',
    }, format='json')
    assert resp.status_code == 404


@pytest.mark.django_db
def test_create_review_invalid_rating(auth_client, product):
    """无效评分返回 400。"""
    client, _ = auth_client
    resp = client.post(f'/api/products/{product.id}/reviews/', {
        'rating': 0,
        'content': '好',
    }, format='json')
    assert resp.status_code == 400


@pytest.mark.django_db
def test_list_reviews_empty(auth_client, product):
    """空评价列表返回空数组。"""
    client, _ = auth_client
    resp = client.get(f'/api/products/{product.id}/reviews/')
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.django_db
def test_delete_own_review(auth_client, product):
    """删除自己的评价成功。"""
    client, user = auth_client
    Review.objects.create(user=user, product=product, rating=4, content='不错')

    resp = client.delete(f'/api/products/{product.id}/reviews/')
    assert resp.status_code == 200
    assert Review.objects.filter(user=user, product=product).count() == 0


@pytest.mark.django_db
def test_delete_others_review_rejected(auth_client, product):
    """不能删除他人的评价。"""
    client, _ = auth_client
    other = User.objects.create_user(username='other', password='p')
    Review.objects.create(user=other, product=product, rating=3, content='还行')

    resp = client.delete(f'/api/products/{product.id}/reviews/')
    assert resp.status_code == 404
    assert Review.objects.filter(user=other, product=product).count() == 1


@pytest.mark.django_db
def test_delete_review_requires_auth(product):
    """未登录删除评价返回 401。"""
    client = APIClient()
    resp = client.delete(f'/api/products/{product.id}/reviews/')
    assert resp.status_code == 401
