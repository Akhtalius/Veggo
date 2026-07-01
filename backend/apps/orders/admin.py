from django.contrib import admin
from django.contrib.admin.models import LogEntry, CHANGE
from django.contrib.contenttypes.models import ContentType
from django.utils.translation import ngettext

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'quantity', 'unit_price', 'subtotal_display')

    @admin.display(description='小计')
    def subtotal_display(self, obj):
        return f'¥{obj.subtotal}'


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_no', 'user', 'status', 'total_amount', 'item_count', 'created_at')
    list_filter = ('status',)
    search_fields = ('order_no', 'user__username', 'phone')
    list_editable = ('status',)
    readonly_fields = ('order_no', 'total_amount', 'user', 'address', 'phone', 'remark', 'created_at', 'updated_at')
    inlines = [OrderItemInline]
    ordering = ('-created_at',)
    actions = ['mark_shipped', 'mark_completed']

    @admin.display(description='状态')
    def status_display(self, obj):
        return obj.get_status_display()

    @admin.display(description='商品数')
    def item_count(self, obj):
        return obj.items.count()

    def save_model(self, request, obj, form, change):
        """状态变更时记录操作日志到 Django Admin LogEntry。"""
        if change and 'status' in form.changed_data:
            old_status = form.initial.get('status', '')
            new_status = obj.status
            msg = f'订单状态变更：{old_status} → {new_status}（操作人：{request.user.username}）'
            LogEntry.objects.log_action(
                user_id=request.user.id,
                content_type_id=ContentType.objects.get_for_model(obj).pk,
                object_id=obj.id,
                object_repr=str(obj),
                action_flag=CHANGE,
                change_message=msg,
            )
        super().save_model(request, obj, form, change)

    @admin.action(description='批量标记为已发货')
    def mark_shipped(self, request, queryset):
        """批量发货：仅已付款订单可发货。"""
        updated = 0
        for order in queryset.filter(status='paid'):
            order.status = 'shipped'
            order.save()
            LogEntry.objects.log_action(
                user_id=request.user.id,
                content_type_id=ContentType.objects.get_for_model(order).pk,
                object_id=order.id,
                object_repr=str(order),
                action_flag=CHANGE,
                change_message=f'批量发货（操作人：{request.user.username}）',
            )
            updated += 1
        self.message_user(request, ngettext(
            f'已发货 {updated} 个订单',
            f'已发货 {updated} 个订单',
            updated,
        ), messages.SUCCESS)

    @admin.action(description='批量标记为已完成')
    def mark_completed(self, request, queryset):
        """批量完成：仅已发货订单可完成。"""
        updated = 0
        for order in queryset.filter(status='shipped'):
            order.status = 'completed'
            order.save()
            updated += 1
        self.message_user(request, ngettext(
            f'已完成 {updated} 个订单',
            f'已完成 {updated} 个订单',
            updated,
        ), messages.SUCCESS)


# 延迟导入（避免循环引用）
from django.contrib import messages  # noqa: E402
