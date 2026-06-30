from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """会员管理：展示微博字段，便于后台查看与启/禁用。"""

    list_display = ('id', 'username', 'nickname', 'phone', 'weibo_uid', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('is_staff', 'is_active')
    search_fields = ('username', 'nickname', 'phone', 'weibo_uid')
    fieldsets = UserAdmin.fieldsets + (
        ('扩展信息', {'fields': ('phone', 'weibo_uid', 'nickname', 'avatar')}),
    )
