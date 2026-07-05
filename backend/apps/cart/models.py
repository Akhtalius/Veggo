from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Cart(models.Model):
    """购物车条目：用户与商品的多对多中间表，记录数量。"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cart_items',
        verbose_name='用户',
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='cart_items',
        verbose_name='商品',
    )
    quantity = models.IntegerField('数量', default=1, validators=[MinValueValidator(1)])
    # selected 标记结算时勾选状态，支持"选中结算"
    selected = models.BooleanField('选中', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '购物车'
        verbose_name_plural = '购物车'
        unique_together = [('user', 'product')]
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user', 'selected']),
        ]

    def __str__(self) -> str:
        return f'{self.user} - {self.product} x{self.quantity}'
