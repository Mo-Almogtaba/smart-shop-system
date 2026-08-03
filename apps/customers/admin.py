from django.contrib import admin
from .models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'email', 'total_purchases', 'outstanding_debt', 'created_at')
    search_fields = ('name', 'phone', 'email')
    list_filter = ('is_active', 'created_at')
    readonly_fields = ('total_purchases', 'total_spent', 'outstanding_debt')
    
    fieldsets = (
        ('المعلومات الشخصية', {
            'fields': ('name', 'phone', 'email', 'address')
        }),
        ('معلومات إضافية', {
            'fields': ('id_image', 'notes')
        }),
        ('الإحصائيات', {
            'fields': ('total_purchases', 'total_spent', 'outstanding_debt')
        }),
        ('الحالة', {
            'fields': ('is_active',)
        }),
    )