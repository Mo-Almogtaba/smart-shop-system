from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

class CustomUserAdmin(UserAdmin):
    """تخصيص عرض المستخدم في لوحة الإدارة"""
    
    # الحقول التي تظهر في قائمة المستخدمين
    list_display = ('username', 'email', 'phone', 'user_type', 'is_active_user', 'joined_date')
    
    # الحقول التي تظهر في صفحة التعديل
    fieldsets = UserAdmin.fieldsets + (
        ('معلومات إضافية', {
            'fields': ('phone', 'user_type', 'is_active_user'),
        }),
    )
    
    # الحقول التي تظهر في صفحة الإضافة
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('معلومات إضافية', {
            'fields': ('phone', 'user_type', 'is_active_user'),
        }),
    )

# تسجيل النموذج
admin.site.register(User, CustomUserAdmin)