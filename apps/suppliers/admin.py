from django.contrib import admin
from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'contact_person', 'total_products', 'is_active')
    search_fields = ('name', 'phone', 'contact_person')
    list_filter = ('is_active', 'created_at')
    
    fieldsets = (
        ('المعلومات الأساسية', {
            'fields': ('name', 'phone', 'email', 'address')
        }),
        ('معلومات إضافية', {
            'fields': ('contact_person', 'notes')
        }),
        ('الحالة', {
            'fields': ('is_active',)
        }),
    )