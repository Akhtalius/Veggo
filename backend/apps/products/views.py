"""商品模块视图：分类列表 + 商品列表(分页/筛选/搜索) + 详情。"""

from rest_framework import generics, filters, permissions
from django_filters.rest_framework import DjangoFilterBackend

from .models import Category, Product
from .serializers import (
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
)


class CategoryListView(generics.ListAPIView):
    """分类列表：GET /api/categories/，公开接口。"""

    queryset = Category.objects.all().order_by('sort_order', 'id')
    serializer_class = CategorySerializer
    pagination_class = None
    permission_classes = [permissions.AllowAny]


class ProductListView(generics.ListAPIView):
    """商品列表：GET /api/products/，公开接口。

    支持参数：
    - search：关键词搜索（name icontains）
    - category：分类 ID 筛选
    - ordering：排序（price/sales/created_at，前缀 - 为降序）
    - 仅返回 is_active=True 的上架商品
    """

    serializer_class = ProductListSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['price', 'sales', 'created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        qs = Product.objects.filter(is_active=True).select_related('category')
        category = self.request.query_params.get('category')
        if category:
            qs = qs.filter(category_id=category)
        return qs


class ProductDetailView(generics.RetrieveAPIView):
    """商品详情：GET /api/products/<id>/，公开接口。"""

    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductDetailSerializer
    permission_classes = [permissions.AllowAny]
