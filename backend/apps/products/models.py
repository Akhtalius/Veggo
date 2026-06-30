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
    price = models.DecimalField('单价', max_digits=10, decimal_places=2)
    stock = models.IntegerField('库存数量', default=0)
    sales = models.IntegerField('累计销量', default=0)
    images = models.JSONField('商品图片列表', default=list, blank=True)
    description = models.TextField('商品描述', blank=True, default='')
    is_active = models.BooleanField('上架', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '商品'
        verbose_name_plural = '商品'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active']),
        ]

    def __str__(self) -> str:
        return self.name
