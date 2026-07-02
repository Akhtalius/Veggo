"""AI 菜谱视图。"""

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart.models import Cart
from apps.products.models import Product
from django.db.models import Q

from .llm_service import generate_recipe
from .serializers import AddToCartRequestSerializer, RecipeRequestSerializer


def _get_cart_items(user):
    """获取用户购物车中的食材列表（含数量）。"""
    if not user or not user.is_authenticated:
        return []
    cart_items = Cart.objects.filter(user=user).select_related('product')
    return [f'{item.product.name} x{item.quantity}' for item in cart_items]


class RecipeGenerateView(APIView):
    """AI 家常套餐生成：POST /api/ai/recipe/"""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RecipeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        cart_items = _get_cart_items(request.user)
        recipe = generate_recipe(
            cart_items=cart_items,
            user_input=data.get('user_input', ''),
            extra_ingredients=data.get('ingredients', ''),
        )
        return Response(recipe, status=status.HTTP_200_OK)


class AddToCartView(APIView):
    """一键加购：POST /api/ai/add-to-cart/

    食材名称匹配现有商品并批量加入购物车。
    匹配规则：双向模糊匹配——商品名含关键词 或 关键词含商品关键字。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AddToCartRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ingredients = serializer.validated_data['ingredients']

        cart_item_ids = []
        not_found = []

        for item in ingredients:
            # 提取核心词：去掉空格后的第一个词 / 去掉单位部分
            text = item.strip()
            if not text:
                continue
            # "鸡蛋 3个" → "鸡蛋"，"五花肉 500g" → "五花肉"
            kw = text.split()[0] if ' ' in text else text

            # 双向匹配：商品名含关键词，或关键词含商品名中的核心字
            product = Product.objects.filter(
                Q(name__icontains=kw) | Q(name__in=_product_short_names(kw)),
                is_active=True,
            ).first()

            # 放宽匹配：取关键词前 2 个字符再次匹配
            if not product and len(kw) >= 2:
                short = kw[:2]
                product = Product.objects.filter(
                    name__icontains=short, is_active=True,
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
            else:
                not_found.append(kw)

        msg = f'已添加 {len(cart_item_ids)} 种食材'
        if not_found:
            msg += f'（{len(not_found)} 种未匹配：{", ".join(not_found[:5])}）'

        return Response({
            'detail': msg,
            'added_count': len(cart_item_ids),
            'not_found': not_found[:10],
        })


def _product_short_names(keyword: str) -> list[str]:
    """将关键词拆分为可能的简短匹配。'五花肉' → ['五花肉']。"""
    return [keyword]  # 简化版本
