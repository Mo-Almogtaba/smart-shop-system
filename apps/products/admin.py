from django.contrib import admin
from .models import Category, Brand, Product, PurchaseHistory


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at', 'is_active')
    search_fields = ('name',)
    ordering = ('name',)
    list_editable = ('is_active',)


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at', 'is_active')
    search_fields = ('name',)
    ordering = ('name',)
    list_editable = ('is_active',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name', 
        'brand', 
        'category', 
        'selling_price', 
        'average_purchase_price_display',
        'quantity', 
        'is_low_stock_display',
        'is_active'
    )
    
    list_filter = ('brand', 'category', 'is_active', 'supplier')
    search_fields = ('name', 'imei', 'serial_number', 'barcode_text')
    list_editable = ('selling_price', 'quantity', 'is_active')
    
    fieldsets = (
        ('المعلومات الأساسية', {
            'fields': ('name', 'brand', 'category', 'model', 'description')
        }),
        ('الأرقام التسلسلية', {
            'fields': ('imei', 'serial_number')
        }),
        ('الأسعار', {
            'fields': ('purchase_price', 'selling_price', 'wholesale_price')
        }),
        ('المخزون', {
            'fields': ('quantity', 'min_quantity')
        }),
        ('الصور والباركود', {
            'fields': ('image', 'barcode', 'barcode_text')
        }),
        ('المورد والحالة', {
            'fields': ('supplier', 'is_active')
        }),
    )
    
    def is_low_stock_display(self, obj):
        """عرض حالة المخزون في القائمة"""
        if obj.is_low_stock:
            return '⚠️ منخفض'
        return '✅ كافي'
    is_low_stock_display.short_description = 'حالة المخزون'
    
    def average_purchase_price_display(self, obj):
        """عرض متوسط سعر الشراء"""
        return f"{obj.average_purchase_price:.2f}"
    average_purchase_price_display.short_description = 'متوسط سعر الشراء'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('brand', 'category')


@admin.register(PurchaseHistory)
class PurchaseHistoryAdmin(admin.ModelAdmin):
    list_display = ('product', 'supplier', 'quantity', 'purchase_price', 'total_price', 'created_at')
    list_filter = ('supplier', 'created_at')
    search_fields = ('product__name', 'supplier__name')
    readonly_fields = ('total_price', 'created_at')