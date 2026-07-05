"""订单模块视图：创建/列表/详情/取消/确认收货/支付。

创建订单核心逻辑：
1. 从购物车选中条目读取商品和数量
2. 事务内原子扣减库存、创建订单和明细、清理购物车
3. 生成唯一订单号（时间戳 + 随机数）
"""

import logging
import uuid
from datetime import datetime
from decimal import Decimal

import requests
from django.conf import settings
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404

logger = logging.getLogger(__name__)
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart.models import Cart
from apps.products.models import Product

from .models import Order, OrderItem
from .serializers import (
    CreateOrderSerializer,
    OrderDetailSerializer,
    OrderListSerializer,
)


def generate_order_no() -> str:
    """生成唯一订单号：FM + 年月日时分秒 + 6位随机。"""
    ts = datetime.now().strftime('%Y%m%d%H%M%S')
    rand = uuid.uuid4().hex[:6].upper()
    return f'FM{ts}{rand}'


class OrderListView(generics.ListCreateAPIView):
    """订单列表 + 创建：GET/POST /api/orders/

    - GET：按 status 筛选当前用户订单
    - POST：从购物车选中条目创建订单
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Order.objects.filter(user=self.request.user).prefetch_related('items')
        status_param = self.request.query_params.get('status')
        if status_param:
            qs = qs.filter(status=status_param)
        return qs

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CreateOrderSerializer
        return OrderListSerializer

    def list(self, request, *args, **kwargs):
        """列表返回时附带状态聚合统计。"""
        qs = self.get_queryset()
        serializer = OrderListSerializer(qs, many=True)

        base_qs = Order.objects.filter(user=request.user)
        counts = dict(
            base_qs.values('status').annotate(cnt=Count('id')).values_list('status', 'cnt')
        )
        status_counts = {s: counts.get(s, 0) for s in Order.Status.values}

        return Response({
            'results': serializer.data,
            'status_counts': status_counts,
        })

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        cart_item_ids = data['cart_item_ids']
        address = data['address']
        phone = data['phone']
        remark = data.get('remark', '')

        # 查询选中的购物车条目（必须是当前用户的）
        cart_items = Cart.objects.filter(
            id__in=cart_item_ids, user=request.user, selected=True,
        ).select_related('product')

        if not cart_items.exists():
            return Response({'detail': '购物车中没有选中的商品'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            # 1. 锁定商品行，校验库存并扣减
            total_amount = Decimal('0.00')
            order_items_data = []

            try:
                for cart_item in cart_items:
                    # select_for_update 防止并发超卖
                    product = Product.objects.select_for_update().get(id=cart_item.product_id)
                    if product.stock < cart_item.quantity:
                        raise ValueError(f'商品「{product.name}」库存不足（剩 {product.stock}）')
                    if not product.is_active:
                        raise ValueError(f'商品「{product.name}」已下架')

                    # 扣减库存、增加销量
                    product.stock -= cart_item.quantity
                    product.sales += cart_item.quantity
                    product.save()

                    line_total = product.price * cart_item.quantity
                    total_amount += line_total
                    order_items_data.append({
                        'product': product,
                        'product_name': product.name,
                        'quantity': cart_item.quantity,
                        'unit_price': product.price,
                    })
            except ValueError as e:
                return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
            except Product.DoesNotExist:
                return Response({'detail': '部分商品已下架或不存在，请刷新购物车'},
                                status=status.HTTP_400_BAD_REQUEST)

            # 2. 创建订单
            order = Order.objects.create(
                user=request.user,
                order_no=generate_order_no(),
                status=Order.Status.PENDING,
                total_amount=total_amount,
                address=address,
                phone=phone,
                remark=remark,
            )

            # 3. 创建订单明细（快照价格）
            for item_data in order_items_data:
                OrderItem.objects.create(
                    order=order,
                    product=item_data['product'],
                    product_name=item_data['product_name'],
                    quantity=item_data['quantity'],
                    unit_price=item_data['unit_price'],
                )

            # 4. 清理已下单的购物车条目
            cart_items.delete()

        return Response(OrderDetailSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetailView(generics.RetrieveAPIView):
    """订单详情：GET /api/orders/<id>/"""

    permission_classes = [IsAuthenticated]
    serializer_class = OrderDetailSerializer

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related('items')


class OrderCancelView(APIView):
    """取消订单：POST /api/orders/<id>/cancel/

    仅待付款状态可取消，取消后恢复库存。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        order = get_object_or_404(Order, id=pk, user=request.user)
        if order.status != Order.Status.PENDING:
            return Response({'detail': '仅待付款订单可取消'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            # 恢复库存
            for item in order.items.select_related('product'):
                product = item.product
                product.stock += item.quantity
                product.sales = max(product.sales - item.quantity, 0)
                product.save()

            order.status = Order.Status.CANCELLED
            order.save()

        return Response(OrderDetailSerializer(order).data)


class OrderConfirmView(APIView):
    """确认收货：POST /api/orders/<id>/confirm/

    仅已发货状态可确认，确认后变为已完成。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        order = get_object_or_404(Order, id=pk, user=request.user)
        if order.status != Order.Status.SHIPPED:
            return Response({'detail': '仅已发货订单可确认收货'}, status=status.HTTP_400_BAD_REQUEST)

        order.status = Order.Status.COMPLETED
        order.save()
        return Response(OrderDetailSerializer(order).data)


class OrderPayView(APIView):
    """发起支付：POST /api/orders/<id>/pay/

    调用支付宝沙箱生成支付页面 URL，前端跳转完成支付。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        order = get_object_or_404(Order, id=pk, user=request.user)
        if order.status != Order.Status.PENDING:
            return Response({'detail': '仅待付款订单可支付'}, status=status.HTTP_400_BAD_REQUEST)

        from .payment import create_payment, _get_alipay_client

        # 检查支付宝是否已配置
        cfg = settings.ALIPAY_CONFIG
        if not cfg['APPID'] or not cfg['APP_PRIVATE_KEY']:
            # 未配置沙箱密钥：开发环境直接模拟支付成功
            order.status = Order.Status.PAID
            order.save()
            return Response({
                'detail': '支付宝未配置，已模拟支付成功',
                'paid': True,
                'mock': True,
            })

        subject = f'FreshMall订单 {order.order_no}'
        pay_url = create_payment(order.order_no, str(order.total_amount), subject)
        return Response({'pay_url': pay_url, 'paid': False})


class AlipayReturnView(APIView):
    """支付宝同步跳转：GET /api/orders/alipay/return/

    支付完成后支付宝同步跳转回前端，后端仅做状态查询并返回。
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        order_no = request.query_params.get('out_trade_no')
        if not order_no:
            return Response({'detail': '缺少订单号'}, status=status.HTTP_400_BAD_REQUEST)

        from .payment import query_trade
        try:
            result = query_trade(order_no)
            if result['paid']:
                order = get_object_or_404(Order, order_no=order_no, user=request.user)
                if order.status == Order.Status.PENDING:
                    order.status = Order.Status.PAID
                    order.save()
                return Response({'status': 'paid', 'order_id': order.id})
        except requests.RequestException as e:
            logger.warning(f'支付宝查询失败: {e}')
        except (KeyError, ValueError) as e:
            logger.warning(f'支付宝查询结果解析失败: {e}')

        return Response({'status': 'unknown', 'order_no': order_no})


class AlipayNotifyView(APIView):
    """支付宝异步通知：POST /api/orders/alipay/notify/

    支付宝服务器异步通知支付结果，后端验签后更新订单状态。
    此接口无需 JWT 鉴权（支付宝服务器调用）。
    """

    permission_classes = []

    def post(self, request):
        # 将 POST 数据转为 dict
        data = dict(request.POST.items())
        order_no = data.get('out_trade_no')
        trade_status = data.get('trade_status')

        if not order_no:
            return Response('fail')

        from .payment import verify_notify

        # 验签
        if not verify_notify(data):
            return Response('fail')

        # 验签通过，更新订单状态
        try:
            order = Order.objects.get(order_no=order_no)
        except Order.DoesNotExist:
            return Response('fail')

        if trade_status in ('TRADE_SUCCESS', 'TRADE_FINISHED'):
            if order.status == Order.Status.PENDING:
                order.status = Order.Status.PAID
                order.save()

        return Response('success')


class OrderQueryPayView(APIView):
    """主动查询支付状态：GET /api/orders/<id>/query-pay/

    前端轮询用：支付跳转后前端定时查询订单是否已付款。
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        order = get_object_or_404(Order, id=pk, user=request.user)

        # 如果是待付款，主动查支付宝兜底
        if order.status == Order.Status.PENDING:
            cfg = settings.ALIPAY_CONFIG
            if cfg['APPID'] and cfg['APP_PRIVATE_KEY']:
                from .payment import query_trade
                try:
                    result = query_trade(order.order_no)
                    if result['paid']:
                        order.status = Order.Status.PAID
                        order.save()
                except (requests.RequestException, KeyError, ValueError) as e:
                    logger.warning(f'支付查询失败: {e}')

        return Response({
            'status': order.status,
            'paid': order.status in (Order.Status.PAID, Order.Status.SHIPPED, Order.Status.COMPLETED),
        })
