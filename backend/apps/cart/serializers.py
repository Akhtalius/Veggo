"""购物车序列化器。"""

from rest_framework import serializers

from apps.products.models import Product
from apps.products.serializers import ProductListSerializer

from .models import Cart


class CartSerializer(serializers.ModelSerializer):
    """购物车序列化：嵌套商品信息，前端直接渲染。"""

    product = ProductListSerializer(read_only=True)
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ('id', 'product', 'quantity', 'selected', 'subtotal', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_subtotal(self, obj):
        """单条小计 = 商品单价 × 数量。"""
        return float(obj.product.price) * obj.quantity


class CartCreateSerializer(serializers.Serializer):
    """添加购物车序列化：商品 ID + 数量。"""

    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, default=1)


class CartUpdateSerializer(serializers.Serializer):
    """修改购物车序列化：数量和/或选中状态。"""

    quantity = serializers.IntegerField(min_value=1, required=False)
    selected = serializers.BooleanField(required=False)


class CartMergeSerializer(serializers.Serializer):
    """合并本地购物车序列化。"""

    items = serializers.ListField(child=serializers.DictField(), allow_empty=True)

    def validate_items(self, value):
        """校验每条 item 至少包含 product_id 和 quantity。"""
        for item in value:
            if 'product_id' not in item or 'quantity' not in item:
                raise serializers.ValidationError('每条 item 需包含 product_id 和 quantity')
            try:
                qty = int(item['quantity'])
            except (ValueError, TypeError):
                raise serializers.ValidationError('数量必须为整数')
            if qty < 1:
                raise serializers.ValidationError('数量必须 ≥ 1')
        return value
