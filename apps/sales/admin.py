from django.contrib import admin
from .models import Invoice, InvoiceItem


class InvoiceItemInline(admin.TabularInline):
    """عرض بنود الفاتورة داخل صفحة الفاتورة في لوحة الإدارة"""
    model = InvoiceItem
    extra = 1
    fields = ('product', 'quantity', 'unit_price', 'total_price')
    readonly_fields = ('total_price',)
    autocomplete_fields = ('product',)


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    """تخصيص عرض الفواتير في لوحة الإدارة"""
    
    list_display = (
        'invoice_number',
        'customer',
        'cashier',
        'total_amount',
        'discount',
        'net_total_display',
        'payment_status',
        'payment_method',
        'created_at'
    )
    
    list_filter = ('payment_status', 'payment_method', 'created_at')
    search_fields = ('invoice_number', 'customer__name', 'customer__phone', 'cashier__username')
    readonly_fields = ('invoice_number', 'created_at', 'updated_at')
    inlines = [InvoiceItemInline]
    list_editable = ('payment_status',)
    
    fieldsets = (
        ('معلومات الفاتورة', {
            'fields': ('invoice_number', 'customer', 'cashier')
        }),
        ('المبالغ', {
            'fields': ('total_amount', 'discount', 'discount_type', 'paid_amount', 'remaining_amount')
        }),
        ('الدفع', {
            'fields': ('payment_method', 'payment_status')
        }),
        ('ملاحظات', {
            'fields': ('notes',)
        }),
        ('التواريخ', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    def net_total_display(self, obj):
        """عرض الإجمالي النهائي (بعد الخصم)"""
        net = float(obj.total_amount) - float(obj.discount)
        if net < 0:
            net = 0
        return f"{net:.2f} ج.س"
    net_total_display.short_description = 'الإجمالي النهائي'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('customer', 'cashier')


@admin.register(InvoiceItem)
class InvoiceItemAdmin(admin.ModelAdmin):
    """تخصيص عرض بنود الفاتورة في لوحة الإدارة"""
    
    list_display = ('invoice', 'product', 'quantity', 'unit_price', 'total_price')
    list_filter = ('invoice__payment_status',)
    search_fields = ('invoice__invoice_number', 'product__name')
    autocomplete_fields = ('product',)