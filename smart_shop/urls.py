from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect


def home_redirect(request):
    """
    توجيه المستخدم إلى الصفحة المناسبة حسب حالته
    """
    if request.user.is_authenticated:
        return redirect('/dashboard/')
    return redirect('/login/')


urlpatterns = [
    # الصفحة الرئيسية
    path('', home_redirect, name='home'),
    
    # لوحة الإدارة
    path('admin/', admin.site.urls),
    
    # نظام المصادقة (تسجيل الدخول)
    path('', include('apps.authentication.urls')),
    
    # نظام الترخيص
    path('', include('apps.license.urls')),
    
    # التقارير ولوحة التحكم
    path('', include('apps.reports.urls')),
    path('', include('apps.products.urls')),
    path('', include('apps.customers.urls')),
    path('', include('apps.suppliers.urls')),
    path('', include('apps.sales.urls')),
    path('', include('apps.maintenance.urls')), 
    
]

# إضافة مسارات الملفات الثابتة والمرفوعة
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)