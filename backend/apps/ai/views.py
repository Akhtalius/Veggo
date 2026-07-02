"""AI 菜谱视图。"""

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart.models import Cart
from apps.products.models import Product

from .llm_service import generate_recipe
from .serializers import AddToCartRequestSerializer, RecipeRequestSerializer


class RecipeGenerateView(APIView):
    """AI 菜谱生成：POST /api/ai/recipe/"""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RecipeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        recipe = generate_recipe(
            ingredients=data.get('ingredients', ''),
            user_input=data.get('user_input', ''),
        )
        return Response(recipe, status=status.HTTP_200_OK)


class AddToCartView(APIView):
    """一键加购：POST /api/ai/add-to-cart/

    根据菜谱食材名称列表，匹配现有商品并批量加入购物车。
    匹配规则：商品名包含食材关键词（icontains）。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AddToCartRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ingredients = serializer.validated_data['ingredients']

        matched_products = []
        # 提取食材关键词（去掉数量和单位）
        keywords = []
        for item in ingredients:
            # "番茄 2个" → "番茄"
            # "鸡蛋 3个" → "鸡蛋"
            word = item.strip().split()[0] if item.strip() else ''
            if word:
                keywords.append(word)

        cart_item_ids = []
        for kw in keywords:
            # 搜商品名包含关键词
            product = Product.objects.filter(
                name__icontains=kw, is_active=True,
            ).first()
            if product:
                cart_item, _ = Cart.objects.get_or_create(
                    user=request.user, product=product,
                    defaults={'quantity': 1},
                )
                if not _.created:
                    cart_item.quantity += 1
                    cart_item.save()
                cart_item_ids.append(cart_item.id)

        return Response({
            'detail': f'已添加 {len(cart_item_ids)} 种食材到购物车',
            'added_count': len(cart_item_ids),
        })
