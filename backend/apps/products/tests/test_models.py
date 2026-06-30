"""Product / Category 模型字段约束与行为测试。"""

import pytest
from django.db import IntegrityError

from apps.products.models import Category, Product


@pytest.mark.django_db
def test_create_category_ok():
    """分类创建：name 唯一，sort_order 默认 0。"""
    cat = Category.objects.create(name='水果')
    assert cat.pk is not None
    assert cat.sort_order == 0
    assert str(cat) == '水果'


@pytest.mark.django_db
def test_category_name_unique():
    """分类名唯一约束：重名应触发 IntegrityError。"""
    Category.objects.create(name='蔬菜')
    with pytest.raises(IntegrityError):
        Category.objects.create(name='蔬菜')


@pytest.mark.django_db
def test_create_product_ok():
    """商品创建：默认销量 0、上架 True。"""
    cat = Category.objects.create(name='水果')
    p = Product.objects.create(name='苹果', category=cat, price=9.90, stock=100)
    assert p.sales == 0
    assert p.is_active is True
    assert p.images == []
    assert str(p) == '苹果'


@pytest.mark.django_db
def test_product_price_decimal_precision():
    """价格 Decimal(10,2) 精度保留。"""
    cat = Category.objects.create(name='水果')
    from decimal import Decimal
    p = Product.objects.create(name='芒果', category=cat, price=12.50, stock=10)
    assert p.price == Decimal('12.50')


@pytest.mark.django_db
def test_product_requires_category():
    """商品必须归属分类：category 为 NOT NULL，缺失应报错。"""
    with pytest.raises(IntegrityError):
        Product.objects.create(name='无分类商品', price=1.00, stock=1)
