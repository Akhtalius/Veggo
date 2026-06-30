from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'quantity', 'unit_price')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_no', 'user', 'status', 'total_amount', 'created_at')
    list_filter = ('status',)
    search_fields = ('order_no', 'user__username', 'phone')
    list_editable = ('status',)
    readonly_fields = ('order_no', 'total_amount', 'user', 'address', 'phone', 'remark', 'created_at')
    inlines = [OrderItemInline]
    ordering = ('-created_at',)
