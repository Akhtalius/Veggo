"""商品模块模型。"""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Category(models.Model):
    """商品分类：水果/蔬菜/肉禽蛋奶/海鲜水产/速冻食品。"""

    name = models.CharField('分类名称', max_length=50, unique=True)
    icon = models.URLField('分类图标', max_length=500, blank=True, default='')
    sort_order = models.IntegerField('排序权重', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '分类'
        verbose_name_plural = '分类'
        ordering = ['sort_order', 'id']

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    """商品表：含价格、库存、销量、多图、上下架。"""

    name = models.CharField('商品名称', max_length=200)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='products', verbose_name='所属分类'
    )
    price = models.DecimalField('单价', max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    stock = models.IntegerField('库存数量', default=0, validators=[MinValueValidator(0)])
    sales = models.IntegerField('累计销量', default=0, validators=[MinValueValidator(0)])
    images = models.JSONField('商品图片列表', default=list, blank=True)
    description = models.TextField('商品描述', blank=True, default='')
    is_active = models.BooleanField('上架', default=True)

    # 营养信息（每100克）
    calories = models.DecimalField('热量(kcal)', max_digits=7, decimal_places=1, blank=True, null=True)
    protein = models.DecimalField('蛋白质(g)', max_digits=5, decimal_places=1, blank=True, null=True)
    fat = models.DecimalField('脂肪(g)', max_digits=5, decimal_places=1, blank=True, null=True)
    carbs = models.DecimalField('碳水(g)', max_digits=5, decimal_places=1, blank=True, null=True)
    fiber = models.DecimalField('膳食纤维(g)', max_digits=5, decimal_places=1, blank=True, null=True)

    # 第三方营养数据映射
    fdc_id = models.CharField('USDA FDC ID', max_length=20, blank=True, default='')
    nutrition_source = models.CharField('数据来源', max_length=50, blank=True, default='')
    nutrition_updated_at = models.DateTimeField('营养数据更新时间', blank=True, null=True)

    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '商品'
        verbose_name_plural = '商品'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active']),
            models.Index(fields=['name']),
            models.Index(fields=['category', 'is_active']),
        ]

    def __str__(self) -> str:
        return self.name


class Favorite(models.Model):
    """商品收藏：用户与商品的多对多中间表。"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='favorites', verbose_name='用户',
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='favorites', verbose_name='商品',
    )
    created_at = models.DateTimeField('收藏时间', auto_now_add=True)

    class Meta:
        verbose_name = '收藏'
        verbose_name_plural = '收藏'
        unique_together = [('user', 'product')]
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.user} 收藏了 {self.product}'


class Review(models.Model):
    """商品评价：用户评价商品，含星级评分与文字内容。"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='reviews', verbose_name='用户',
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='reviews', verbose_name='商品',
    )
    rating = models.IntegerField('评分', choices=[(i, str(i)) for i in range(1, 6)])
    content = models.TextField('评价内容')
    created_at = models.DateTimeField('评价时间', auto_now_add=True)
    updated_at = models.DateTimeField('修改时间', auto_now=True)

    class Meta:
        verbose_name = '评价'
        verbose_name_plural = '评价'
        unique_together = [('user', 'product')]
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.user} 评价 {self.product}：{self.rating}星'
