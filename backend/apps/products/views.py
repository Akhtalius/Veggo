"""商品模块视图：分类列表 + 商品列表(分页/筛选/搜索) + 详情 + 收藏 + 评价 + 营养汇总。"""

from django.db.models import Sum
from rest_framework import generics, filters, permissions, status
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.response import Response
from rest_framework.views import APIView

from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page

from apps.cart.models import Cart

from .models import Category, Favorite, Product, Review
from .nutrition_service import get_food_nutrition, search_food, is_configured
from .serializers import (
    CategorySerializer,
    FavoriteSerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    ReviewSerializer,
)


class CategoryListView(generics.ListAPIView):
    """分类列表：GET /api/categories/，公开接口，缓存 10 分钟。"""

    queryset = Category.objects.all().order_by('sort_order', 'id')
    serializer_class = CategorySerializer
    pagination_class = None
    permission_classes = [permissions.AllowAny]

    @method_decorator(cache_page(60 * 10))
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)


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


class FavoriteListView(generics.ListAPIView):
    """收藏列表：GET /api/favorites/"""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = FavoriteSerializer
    pagination_class = None

    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user).select_related('product__category')


class FavoriteToggleView(APIView):
    """收藏切换：POST /api/favorites/toggle/

    请求体：{"product_id": 1}
    已收藏则取消（返回取消状态），未收藏则添加（返回收藏状态）。
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        product_id = request.data.get('product_id')
        if not product_id:
            return Response({'detail': '缺少 product_id'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            return Response({'detail': '商品不存在或已下架'}, status=status.HTTP_400_BAD_REQUEST)

        fav, created = Favorite.objects.get_or_create(user=request.user, product=product)
        if created:
            return Response({'status': 'favorited', 'detail': '已收藏'}, status=status.HTTP_201_CREATED)
        else:
            fav.delete()
            return Response({'status': 'unfavorited', 'detail': '已取消收藏'}, status=status.HTTP_200_OK)


class FavoriteCheckView(APIView):
    """收藏状态检查：GET /api/favorites/check/?product_id=1

    返回 {favorited: true/false}
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        product_id = request.query_params.get('product_id')
        if not product_id:
            return Response({'favorited': False})
        fav = Favorite.objects.filter(user=request.user, product_id=product_id).exists()
        return Response({'favorited': fav})


class ReviewListCreateView(APIView):
    """评价列表与创建/删除：GET/POST/DELETE /api/products/<pk>/reviews/

    GET：公开接口，返回该商品所有评价（按时间倒序）
    POST：需登录，同一用户同一商品仅可评价一次
    DELETE：需登录，仅本人可删除自己的评价
    """

    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk, is_active=True)
        except Product.DoesNotExist:
            return Response({'detail': '商品不存在'}, status=status.HTTP_404_NOT_FOUND)

        reviews = Review.objects.filter(product=product).select_related('user')
        serializer = ReviewSerializer(reviews, many=True)
        return Response(serializer.data)

    def post(self, request, pk):
        if not request.user.is_authenticated:
            return Response({'detail': '请先登录'}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            product = Product.objects.get(pk=pk, is_active=True)
        except Product.DoesNotExist:
            return Response({'detail': '商品不存在'}, status=status.HTTP_404_NOT_FOUND)

        if Review.objects.filter(user=request.user, product=product).exists():
            return Response({'detail': '您已评价过该商品'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ReviewSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        serializer.save(user=request.user, product=product)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def delete(self, request, pk):
        if not request.user.is_authenticated:
            return Response({'detail': '请先登录'}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            review = Review.objects.get(product_id=pk, user=request.user)
        except Review.DoesNotExist:
            return Response({'detail': '未找到评价'}, status=status.HTTP_404_NOT_FOUND)

        review.delete()
        return Response({'detail': '评价已删除'}, status=status.HTTP_200_OK)


class CartNutritionView(APIView):
    """购物车营养汇总：GET /api/cart/nutrition/

    聚合当前用户购物车中所有商品的营养数据（每 100g × 数量）。
    仅统计有营养数据的商品；无数据商品不影响汇总。
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        cart_items = Cart.objects.filter(user=request.user).select_related('product')

        totals = {'calories': 0, 'protein': 0, 'fat': 0, 'carbs': 0, 'fiber': 0}
        has_nutrition = False
        per_item = []

        for item in cart_items:
            p = item.product
            nutrition = {
                'product_id': p.id,
                'name': p.name,
                'quantity': item.quantity,
                'calories': float(p.calories) if p.calories is not None else None,
                'protein': float(p.protein) if p.protein is not None else None,
                'fat': float(p.fat) if p.fat is not None else None,
                'carbs': float(p.carbs) if p.carbs is not None else None,
                'fiber': float(p.fiber) if p.fiber is not None else None,
                'total_calories': None,
                'total_protein': None,
                'total_fat': None,
                'total_carbs': None,
                'total_fiber': None,
            }

            if p.calories is None and p.protein is None and p.fat is None and p.carbs is None and p.fiber is None:
                per_item.append(nutrition)
                continue

            has_nutrition = True
            qty = item.quantity

            item_cal = float(p.calories or 0) * qty
            item_pro = float(p.protein or 0) * qty
            item_fat = float(p.fat or 0) * qty
            item_car = float(p.carbs or 0) * qty
            item_fib = float(p.fiber or 0) * qty

            nutrition['total_calories'] = round(item_cal, 1)
            nutrition['total_protein'] = round(item_pro, 1)
            nutrition['total_fat'] = round(item_fat, 1)
            nutrition['total_carbs'] = round(item_car, 1)
            nutrition['total_fiber'] = round(item_fib, 1)

            totals['calories'] += item_cal
            totals['protein'] += item_pro
            totals['fat'] += item_fat
            totals['carbs'] += item_car
            totals['fiber'] += item_fib

            per_item.append(nutrition)

        return Response({
            'has_nutrition': has_nutrition,
            'item_count': cart_items.count(),
            'totals': {
                'calories': round(totals['calories'], 1),
                'protein': round(totals['protein'], 1),
                'fat': round(totals['fat'], 1),
                'carbs': round(totals['carbs'], 1),
                'fiber': round(totals['fiber'], 1),
            },
            'items': per_item,
        })


class SyncNutritionView(APIView):
    """同步营养数据：POST /api/products/<pk>/sync-nutrition/

    通过 USDA API 查询该商品的 fdc_id 对应的营养数据，
    将结果写入 Product 的本地字段并缓存。
    管理后台使用，需要登录。
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({'detail': '商品不存在'}, status=status.HTTP_404_NOT_FOUND)

        fdc_id = request.data.get('fdc_id', '').strip()
        if not fdc_id and not product.fdc_id:
            return Response({'detail': '请提供 fdc_id 或先搜索匹配'}, status=status.HTTP_400_BAD_REQUEST)

        if not is_configured():
            return Response({'detail': 'USDA API 未配置，请设置 USDA_API_KEY'},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)

        fdc_id = fdc_id or product.fdc_id
        nutrition = get_food_nutrition(fdc_id)
        if nutrition is None:
            return Response({'detail': f'USDA API 查询失败，FDC ID: {fdc_id}'},
                            status=status.HTTP_502_BAD_GATEWAY)

        product.calories = nutrition['calories']
        product.protein = nutrition['protein']
        product.fat = nutrition['fat']
        product.carbs = nutrition['carbs']
        product.fiber = nutrition['fiber']
        product.fdc_id = fdc_id
        product.nutrition_source = nutrition['source']
        product.nutrition_updated_at = timezone.now()
        product.save(update_fields=[
            'calories', 'protein', 'fat', 'carbs', 'fiber',
            'fdc_id', 'nutrition_source', 'nutrition_updated_at',
        ])

        serializer = ProductDetailSerializer(product)
        return Response(serializer.data)


class NutritionSearchView(APIView):
    """搜索食物营养：GET /api/nutrition/search/?q=关键词

    返回 USDA 数据库中匹配的食物列表及营养预览。
    """

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        if not q:
            return Response({'results': [], 'detail': '请输入搜索关键词'},
                            status=status.HTTP_400_BAD_REQUEST)

        if not is_configured():
            return Response({'results': [], 'detail': 'USDA API 未配置'},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)

        results = search_food(q)
        return Response({'results': results, 'count': len(results)})
