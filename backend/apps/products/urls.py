"""商品模块路由。"""

from django.urls import path

from .views import (
    CartNutritionView,
    CategoryListView,
    FavoriteCheckView,
    FavoriteListView,
    FavoriteToggleView,
    ProductDetailView,
    ProductListView,
    ReviewListCreateView,
)

app_name = 'products'

urlpatterns = [
    path('categories/', CategoryListView.as_view(), name='category-list'),
    path('products/', ProductListView.as_view(), name='product-list'),
    path('products/<int:pk>/', ProductDetailView.as_view(), name='product-detail'),
    path('products/<int:pk>/reviews/', ReviewListCreateView.as_view(), name='review-list-create'),
    # 收藏
    path('favorites/', FavoriteListView.as_view(), name='favorite-list'),
    path('favorites/toggle/', FavoriteToggleView.as_view(), name='favorite-toggle'),
    path('favorites/check/', FavoriteCheckView.as_view(), name='favorite-check'),
    # 营养汇总
    path('cart/nutrition/', CartNutritionView.as_view(), name='cart-nutrition'),
]
