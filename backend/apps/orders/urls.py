"""订单模块路由。"""

from django.urls import path

from .views import (
    AlipayNotifyView,
    AlipayReturnView,
    OrderCancelView,
    OrderConfirmView,
    OrderDetailView,
    OrderListView,
    OrderPayView,
    OrderQueryPayView,
)

app_name = 'orders'

urlpatterns = [
    path('', OrderListView.as_view(), name='order-list'),
    path('<int:pk>/', OrderDetailView.as_view(), name='order-detail'),
    path('<int:pk>/cancel/', OrderCancelView.as_view(), name='order-cancel'),
    path('<int:pk>/confirm/', OrderConfirmView.as_view(), name='order-confirm'),
    path('<int:pk>/pay/', OrderPayView.as_view(), name='order-pay'),
    path('<int:pk>/query-pay/', OrderQueryPayView.as_view(), name='order-query-pay'),
    # 支付宝回调
    path('alipay/return/', AlipayReturnView.as_view(), name='alipay-return'),
    path('alipay/notify/', AlipayNotifyView.as_view(), name='alipay-notify'),
]
