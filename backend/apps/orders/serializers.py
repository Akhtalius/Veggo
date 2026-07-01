"""订单模块序列化器。"""

from rest_framework import serializers

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    """订单明细序列化。"""

    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ('id', 'product', 'product_name', 'quantity', 'unit_price', 'subtotal')


class OrderListSerializer(serializers.ModelSerializer):
    """订单列表序列化：精简字段。"""

    item_count = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = (
            'id', 'order_no', 'status', 'total_amount',
            'address', 'phone', 'created_at', 'item_count',
        )

    def get_item_count(self, obj):
        return obj.items.count()


class OrderDetailSerializer(serializers.ModelSerializer):
    """订单详情序列化：含明细列表。"""

    items = OrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Order
        fields = (
            'id', 'order_no', 'status', 'status_display', 'total_amount',
            'address', 'phone', 'remark', 'created_at', 'updated_at', 'items',
        )
        read_only_fields = ('id', 'order_no', 'status', 'total_amount', 'created_at', 'updated_at')


class CreateOrderSerializer(serializers.Serializer):
    """创建订单序列化：从购物车选中条目生成订单。

    cart_item_ids：选中的购物车条目 ID 列表（登录态必传）
    address：收货地址
    phone：联系电话
    remark：备注（可选）
    """

    cart_item_ids = serializers.ListField(
        child=serializers.IntegerField(), allow_empty=False, required=True,
    )
    address = serializers.CharField(max_length=500, required=True)
    phone = serializers.CharField(max_length=20, required=True)
    remark = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')
