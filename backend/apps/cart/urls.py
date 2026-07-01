"""购物车路由。"""

from django.urls import path

from .views import (
    CartClearView,
    CartDetailView,
    CartListView,
    CartMergeView,
)

app_name = 'cart'

urlpatterns = [
    path('', CartListView.as_view(), name='cart-list'),
    path('clear/', CartClearView.as_view(), name='cart-clear'),
    path('merge/', CartMergeView.as_view(), name='cart-merge'),
    path('<int:pk>/', CartDetailView.as_view(), name='cart-detail'),
]
