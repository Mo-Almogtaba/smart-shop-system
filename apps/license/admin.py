from django.contrib import admin
from .models import License


@admin.register(License)
class LicenseAdmin(admin.ModelAdmin):
    """تخصيص عرض التراخيص في لوحة الإدارة"""
    
    list_display = (
        'license_key', 
        'customer_name', 
        'license_type', 
        'is_active', 
        'expiry_date',
        'is_expired_display'
    )
    
    search_fields = ('license_key', 'customer_name', 'customer_phone')
    list_filter = ('license_type', 'is_active', 'expiry_date')
    list_editable = ('is_active',)
    ordering = ('-expiry_date',)
    
    fieldsets = (
        ('معلومات الترخيص', {
            'fields': ('license_key', 'license_type')
        }),
        ('بيانات العميل', {
            'fields': ('customer_name', 'customer_phone', 'shop_name')
        }),
        ('معلومات الجهاز', {
            'fields': ('hardware_id', 'expiry_date')
        }),
        ('الحالة', {
            'fields': ('is_active', 'failed_attempts')
        }),
    )
    
    readonly_fields = ('activation_date',)
    
    def is_expired_display(self, obj):
        """عرض حالة الصلاحية في القائمة"""
        if obj.is_expired():
            return '✅ منتهي'
        return '❌ ساري'
    is_expired_display.short_description = 'حالة الصلاحية'