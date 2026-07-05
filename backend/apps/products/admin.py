from django import forms
from django.contrib import admin, messages
from django.utils.html import format_html
from django.core.files.storage import default_storage

from .models import Category, Favorite, Product


class ProductInline(admin.TabularInline):
    """在分类详情页内联编辑商品。"""

    model = Product
    extra = 0


class ProductAdminForm(forms.ModelForm):
    """商品表单：支持图片上传 + images URL 文本编辑。"""

    images_text = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'cols': 80}),
        label='图片URL列表',
        help_text='每行一个图片URL。上传新图片会自动追加到此处。',
    )
    upload_image = forms.FileField(
        required=False,
        label='上传新图片',
        help_text='选择图片文件，保存后自动上传到 media/products/ 并追加到图片列表',
    )

    class Meta:
        model = Product
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 初始化 images_text：从 images JSON 数组转为每行一个 URL
        if self.instance and self.instance.pk and self.instance.images:
            images = self.instance.images
            if isinstance(images, list):
                self.fields['images_text'].initial = '\n'.join(images)
            else:
                self.fields['images_text'].initial = str(images)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'icon_preview', 'name', 'sort_order', 'product_count', 'created_at')
    list_editable = ('sort_order',)
    search_fields = ('name',)
    ordering = ('sort_order', 'id')
    readonly_fields = ('icon_preview', 'product_count')

    @admin.display(description='图标')
    def icon_preview(self, obj):
        if not obj.icon:
            return '—'
        return format_html(
            '<img src="{}" style="width:40px;height:40px;object-fit:cover;border-radius:4px;" />',
            obj.icon,
        )

    @admin.display(description='商品数')
    def product_count(self, obj):
        return obj.products.count()


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm
    list_display = ('id', 'image_preview', 'name', 'category', 'price', 'stock', 'sales', 'calories_display', 'is_active', 'created_at')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'description')
    actions = ['sync_nutrition']
    list_editable = ('price', 'stock', 'is_active')
    ordering = ('-created_at',)
    readonly_fields = ('sales', 'image_preview')
    exclude = ('images',)

    @admin.display(description='主图')
    def image_preview(self, obj):
        images = obj.images or []
        if not images:
            return '—'
        first = images[0] if isinstance(images, list) else images
        return format_html(
            '<img src="{}" style="width:48px;height:48px;object-fit:cover;border-radius:4px;" />',
            first,
        )

    def save_model(self, request, obj, form, change):
        """保存时处理图片上传和 images_text。"""
        import os
        from django.conf import settings

        uploaded_file = form.cleaned_data.get('upload_image')
        images_text = form.cleaned_data.get('images_text', '')

        # 从 images_text 解析 URL 列表
        url_list = [u.strip() for u in images_text.split('\n') if u.strip()] if images_text else []

        # 上传新图片到 media/products/
        if uploaded_file:
            ext = os.path.splitext(uploaded_file.name)[1]
            safe_name = (obj.name or 'product').replace(' ', '_')
            filename = f'products/{safe_name}_{uploaded_file.name}'
            saved_path = default_storage.save(filename, uploaded_file)
            url = f'{settings.MEDIA_URL}{saved_path}'
            url_list.append(url)

        obj.images = url_list
        super().save_model(request, obj, form, change)

    @admin.display(description='热量')
    def calories_display(self, obj):
        if obj.calories is not None:
            return f'{obj.calories} kcal'
        return '未同步'

    @admin.action(description='同步 USDA 营养数据')
    def sync_nutrition(self, request, queryset):
        from .nutrition_service import search_food, get_food_nutrition
        from django.utils import timezone

        synced = 0
        for product in queryset:
            if not product.fdc_id:
                self.message_user(request, f'「{product.name}」未同步 fdc_id，请先在搜索匹配', level=messages.WARNING)
                continue
            nutrition = get_food_nutrition(product.fdc_id)
            if nutrition and nutrition['calories'] > 0:
                product.calories = nutrition['calories']
                product.protein = nutrition['protein']
                product.fat = nutrition['fat']
                product.carbs = nutrition['carbs']
                product.fiber = nutrition['fiber']
                product.nutrition_source = nutrition['source']
                product.nutrition_updated_at = timezone.now()
                product.save(update_fields=['calories', 'protein', 'fat', 'carbs', 'fiber', 'nutrition_source', 'nutrition_updated_at'])
                synced += 1
            else:
                self.message_user(request, f'「{product.name}」同步失败', level=messages.ERROR)

        self.message_user(request, f'成功同步 {synced}/{queryset.count()} 件商品')


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'product', 'created_at')
    search_fields = ('user__username', 'product__name')
