from decimal import Decimal

from django.conf import settings
from django.db import models


class Order(models.Model):
    """订单主表：状态机 pending→paid→shipped→completed / pending→cancelled。"""

    class Status(models.TextChoices):
        PENDING = 'pending', '待付款'
        PAID = 'paid', '已付款'
        SHIPPED = 'shipped', '已发货'
        COMPLETED = 'completed', '已完成'
        CANCELLED = 'cancelled', '已取消'

    # 合法状态跃迁映射，供状态机校验使用
    TRANSITIONS = {
        Status.PENDING: {Status.PAID, Status.CANCELLED},
        Status.PAID: {Status.SHIPPED},
        Status.SHIPPED: {Status.COMPLETED},
        Status.COMPLETED: set(),
        Status.CANCELLED: set(),
    }

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='orders',
        verbose_name='买家',
    )
    order_no = models.CharField('订单编号', max_length=32, unique=True)
    status = models.CharField(
        '订单状态', max_length=20, choices=Status.choices, default=Status.PENDING
    )
    total_amount = models.DecimalField('订单总金额', max_digits=10, decimal_places=2)
    address = models.CharField('收货地址', max_length=500)
    phone = models.CharField('联系电话', max_length=20)
    remark = models.CharField('备注', max_length=200, blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '订单'
        verbose_name_plural = '订单'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['user', 'status']),
        ]

    def __str__(self) -> str:
        return f'{self.order_no}({self.status})'

    def can_transition_to(self, target: str) -> bool:
        """校验目标状态是否在当前状态的合法跃迁集合内。"""
        return target in self.TRANSITIONS.get(self.status, set())


class OrderItem(models.Model):
    """订单明细：快照下单时的商品价格，避免商品改价影响历史订单。"""

    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name='items', verbose_name='所属订单'
    )
    product = models.ForeignKey(
        'products.Product', on_delete=models.PROTECT, verbose_name='商品'
    )
    product_name = models.CharField('商品名称快照', max_length=200)
    quantity = models.IntegerField('购买数量')
    unit_price = models.DecimalField('成交单价快照', max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = '订单明细'
        verbose_name_plural = '订单明细'

    def __str__(self) -> str:
        return f'{self.order.order_no} - {self.product_name} x{self.quantity}'

    @property
    def subtotal(self) -> Decimal:
        return Decimal(self.unit_price) * self.quantity
