"""AI 菜谱视图。"""

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart.models import Cart
from apps.products.models import Product

from .llm_service import generate_recipe
from .serializers import AddToCartRequestSerializer, RecipeRequestSerializer


def _get_cart_items(user):
    """获取用户购物车中的食材列表（含数量），格式：['苹果 x2', '鸡蛋 x3']。"""
    if not user or not user.is_authenticated:
        return []
    cart_items = Cart.objects.filter(user=user).select_related('product')
    return [f'{item.product.name} x{item.quantity}' for item in cart_items]


class RecipeGenerateView(APIView):
    """AI 菜谱生成：POST /api/ai/recipe/

    自动读取已登录用户的购物车食材，结合用户需求生成菜谱。
    返回含 have_ingredients（已有）和 need_ingredients（需购买）的菜谱。
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RecipeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # 自动读取购物车食材
        cart_items = _get_cart_items(request.user)

        recipe = generate_recipe(
            cart_items=cart_items,
            user_input=data.get('user_input', ''),
            extra_ingredients=data.get('ingredients', ''),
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

        keywords = []
        for item in ingredients:
            word = item.strip().split()[0] if item.strip() else ''
            if word:
                keywords.append(word)

        cart_item_ids = []
        for kw in keywords:
            product = Product.objects.filter(
                name__icontains=kw, is_active=True,
            ).first()
            if product:
                cart_item, created = Cart.objects.get_or_create(
                    user=request.user, product=product,
                    defaults={'quantity': 1},
                )
                if not created:
                    cart_item.quantity += 1
                    cart_item.save()
                cart_item_ids.append(cart_item.id)

        return Response({
            'detail': f'已添加 {len(cart_item_ids)} 种食材到购物车',
            'added_count': len(cart_item_ids),
        })