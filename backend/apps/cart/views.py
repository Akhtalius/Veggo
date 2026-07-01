"""购物车视图：CRUD + 合并 + 清空。

所有接口需登录（JWT 鉴权），操作范围为当前用户的购物车。
"""

from django.db import transaction
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.products.models import Product

from .models import Cart
from .serializers import (
    CartCreateSerializer,
    CartMergeSerializer,
    CartSerializer,
    CartUpdateSerializer,
)


class CartListView(generics.ListCreateAPIView):
    """购物车列表 + 添加：GET/POST /api/cart/

    - GET：返回当前用户购物车全部条目
    - POST：添加商品（已存在则累加数量）
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user).select_related('product__category')

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CartCreateSerializer
        return CartSerializer

    def list(self, request, *args, **kwargs):
        """返回购物车列表 + 选中商品总价汇总。"""
        queryset = self.get_queryset()
        serializer = CartSerializer(queryset, many=True)
        items = serializer.data
        selected_total = sum(
            float(item['subtotal']) for item in items if item['selected']
        )
        return Response({
            'items': items,
            'total_count': sum(item['quantity'] for item in items),
            'selected_total': round(selected_total, 2),
        })

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product_id = serializer.validated_data['product_id']
        quantity = serializer.validated_data['quantity']

        # 校验商品存在且上架
        try:
            product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            return Response({'detail': '商品不存在或已下架'}, status=status.HTTP_400_BAD_REQUEST)

        # 库存校验
        if quantity > product.stock:
            return Response({'detail': f'库存不足，当前库存 {product.stock}'},
                            status=status.HTTP_400_BAD_REQUEST)

        # 已存在则累加，否则新建
        cart_item, created = Cart.objects.get_or_create(
            user=request.user, product=product,
            defaults={'quantity': quantity},
        )
        if not created:
            new_qty = cart_item.quantity + quantity
            if new_qty > product.stock:
                return Response({'detail': f'加购后数量超过库存（{product.stock}）'},
                                status=status.HTTP_400_BAD_REQUEST)
            cart_item.quantity = new_qty
            cart_item.save()

        return Response(CartSerializer(cart_item).data, status=status.HTTP_201_CREATED)


class CartDetailView(generics.RetrieveUpdateDestroyAPIView):
    """购物车条目修改/删除：GET/PATCH/DELETE /api/cart/<id>/"""

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """只能操作自己的购物车条目。"""
        return Cart.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.request.method in ('PATCH', 'PUT'):
            return CartUpdateSerializer
        return CartSerializer

    def patch(self, request, *args, **kwargs):
        """修改数量或选中状态，含库存校验。"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart_item = self.get_object()

        if 'quantity' in serializer.validated_data:
            new_qty = serializer.validated_data['quantity']
            if new_qty > cart_item.product.stock:
                return Response({'detail': f'数量超过库存（{cart_item.product.stock}）'},
                                status=status.HTTP_400_BAD_REQUEST)
            cart_item.quantity = new_qty
        if 'selected' in serializer.validated_data:
            cart_item.selected = serializer.validated_data['selected']
        cart_item.save()
        return Response(CartSerializer(cart_item).data)


class CartClearView(APIView):
    """清空购物车：DELETE /api/cart/clear/"""

    permission_classes = [IsAuthenticated]

    def delete(self, request):
        deleted, _ = Cart.objects.filter(user=request.user).delete()
        return Response({'detail': f'已清空 {deleted} 条购物车记录'})


class CartMergeView(APIView):
    """合并本地购物车：POST /api/cart/merge/

    请求体：{"items": [{"product_id": 1, "quantity": 2}, ...]}
    已存在的商品累加数量，不存在的新建。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CartMergeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        items = serializer.validated_data['items']

        merged_count = 0
        with transaction.atomic():
            for item in items:
                product_id = item['product_id']
                quantity = int(item['quantity'])

                try:
                    product = Product.objects.get(id=product_id, is_active=True)
                except Product.DoesNotExist:
                    continue  # 商品不存在则跳过，不中断整个合并

                cart_item, created = Cart.objects.get_or_create(
                    user=request.user, product=product,
                    defaults={'quantity': min(quantity, product.stock)},
                )
                if not created:
                    new_qty = cart_item.quantity + quantity
                    cart_item.quantity = min(new_qty, product.stock)
                    cart_item.save()
                merged_count += 1

        return Response({'detail': f'已合并 {merged_count} 条记录'})
