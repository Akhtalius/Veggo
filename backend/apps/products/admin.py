from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Product


class ProductInline(admin.TabularInline):
    """在分类详情页内联编辑商品，便于快速录入。"""

    model = Product
    extra = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'icon_preview', 'name', 'sort_order', 'created_at')
    list_editable = ('sort_order',)
    search_fields = ('name',)
    ordering = ('sort_order', 'id')
    readonly_fields = ('icon_preview',)

    @admin.display(description='图标', ordering=None)
    def icon_preview(self, obj):
        """将 icon URL 渲染为缩略图，无图标时显示占位文字。"""
        if not obj.icon:
            return '—'
        return format_html(
            '<img src="{}" style="width:40px;height:40px;object-fit:cover;border-radius:4px;" />',
            obj.icon,
        )


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'image_preview', 'name', 'category', 'price', 'stock', 'sales', 'is_active', 'created_at')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'description')
    list_editable = ('price', 'stock', 'is_active')
    ordering = ('-created_at',)
    readonly_fields = ('sales', 'image_preview')

    @admin.display(description='主图', ordering=None)
    def image_preview(self, obj):
        """取 images 列表第一张作为缩略图，无图时显示占位文字。"""
        images = obj.images or []
        if not images:
            return '—'
        first = images[0] if isinstance(images, list) else images
        return format_html(
            '<img src="{}" style="width:48px;height:48px;object-fit:cover;border-radius:4px;" />',
            first,
        )
