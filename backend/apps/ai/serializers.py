"""AI 菜谱序列化器。"""

from rest_framework import serializers


class RecipeRequestSerializer(serializers.Serializer):
    """菜谱生成请求。"""

    ingredients = serializers.CharField(
        required=False, allow_blank=True, default='',
    )
    user_input = serializers.CharField(
        required=False, allow_blank=True, default='',
    )

    def validate(self, attrs):
        if not attrs.get('ingredients') and not attrs.get('user_input'):
            attrs['user_input'] = '简单家常菜'
        return attrs


class AddToCartRequestSerializer(serializers.Serializer):
    """一键加购：根据菜谱食材名称列表匹配商品并加入购物车。"""

    ingredients = serializers.ListField(
        child=serializers.CharField(), allow_empty=False, required=True,
    )
