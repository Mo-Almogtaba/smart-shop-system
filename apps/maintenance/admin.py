from django.contrib import admin
from .models import Maintenance


@admin.register(Maintenance)
class MaintenanceAdmin(admin.ModelAdmin):
    list_display = (
        'receipt_number',
        'customer_name',
        'device_name',
        'status',
        'estimated_cost',
        'assigned_to',
        'received_date'
    )
    list_filter = ('status', 'assigned_to', 'received_date')
    search_fields = ('receipt_number', 'customer_name', 'customer_phone', 'device_imei')
    
    fieldsets = (
        ('معلومات العميل', {
            'fields': ('customer', 'customer_name', 'customer_phone', 'customer_id_image')
        }),
        ('معلومات الجهاز', {
            'fields': ('device_name', 'device_model', 'device_imei', 'device_serial', 'product')
        }),
        ('العطل والصيانة', {
            'fields': ('issue_description', 'estimated_cost', 'final_cost')
        }),
        ('الفني والحالة', {
            'fields': ('assigned_to', 'status', 'estimated_completion', 'completed_date', 'delivered_date')
        }),
        ('ملاحظات', {
            'fields': ('notes',)
        }),
    )
    
    readonly_fields = ('receipt_number', 'received_date', 'updated_at')