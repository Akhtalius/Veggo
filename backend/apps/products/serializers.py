"""商品模块序列化器。"""

from rest_framework import serializers

from .models import Category, Favorite, Product


class CategorySerializer(serializers.ModelSerializer):
    """分类序列化。"""

    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ('id', 'name', 'icon', 'sort_order', 'product_count')

    def get_product_count(self, obj):
        """返回该分类下在售商品数量，用于前端展示。"""
        return obj.products.filter(is_active=True).count()


class ProductListSerializer(serializers.ModelSerializer):
    """商品列表序列化：精简字段，列表页渲染。"""

    category_name = serializers.CharField(source='category.name', read_only=True)
    main_image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ('id', 'name', 'category_name', 'price', 'stock', 'sales', 'main_image', 'is_active')

    def get_main_image(self, obj):
        """取 images 第一张作为列表主图。"""
        images = obj.images or []
        if not images:
            return ''
        return images[0] if isinstance(images, list) else images


class ProductDetailSerializer(serializers.ModelSerializer):
    """商品详情序列化：全字段，详情页渲染。"""

    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = (
            'id', 'name', 'category', 'category_name', 'price',
            'stock', 'sales', 'images', 'description', 'is_active',
            'created_at', 'updated_at',
        )


class FavoriteSerializer(serializers.ModelSerializer):
    """收藏序列化：嵌套商品信息。"""

    product = ProductListSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ('id', 'product', 'created_at')
