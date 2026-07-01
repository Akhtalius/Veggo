from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib import messages
from django.utils.translation import ngettext

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """会员管理：展示微博字段，支持批量启/禁用。"""

    list_display = ('id', 'username', 'nickname', 'phone', 'weibo_uid', 'is_staff', 'is_active', 'order_count', 'date_joined')
    list_filter = ('is_staff', 'is_active')
    search_fields = ('username', 'nickname', 'phone', 'weibo_uid')
    list_editable = ('is_active',)
    list_display_links = ('id', 'username')
    fieldsets = UserAdmin.fieldsets + (
        ('扩展信息', {'fields': ('phone', 'weibo_uid', 'nickname', 'avatar')}),
    )
    actions = ['enable_users', 'disable_users']

    @admin.display(description='订单数')
    def order_count(self, obj):
        return obj.orders.count()

    @admin.action(description='批量启用账号')
    def enable_users(self, request, queryset):
        updated = queryset.filter(is_active=False).update(is_active=True)
        self.message_user(request, ngettext(
            f'已启用 {updated} 个账号',
            f'已启用 {updated} 个账号',
            updated,
        ), messages.SUCCESS)

    @admin.action(description='批量禁用账号')
    def disable_users(self, request, queryset):
        # 不允许禁用自己
        queryset = queryset.exclude(id=request.user.id)
        updated = queryset.filter(is_active=True).update(is_active=False)
        self.message_user(request, ngettext(
            f'已禁用 {updated} 个账号',
            f'已禁用 {updated} 个账号',
            updated,
        ), messages.WARNING)
