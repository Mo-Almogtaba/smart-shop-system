"""
وسيط (Middleware) للتحقق من صحة الترخيص
يتم تنفيذه قبل كل طلب للتحقق من صلاحية الترخيص
"""

from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.http import HttpResponseForbidden
from .models import License
from .utils import HardwareID


class LicenseMiddleware:
    """
    وسيط للتحقق من الترخيص في كل طلب
    يمنع الوصول إلى النظام إذا كان الترخيص غير صالح
    """
    
    def __init__(self, get_response):
        """
        يُنشأ مرة واحدة عند بدء تشغيل الخادم
        """
        self.get_response = get_response
        
        # المسارات المستثناة من التحقق (لا تحتاج ترخيصاً)
        self.exempt_urls = [
            '/activate/',          # صفحة التفعيل
            '/master-activate/',   # صفحة تفعيل مفتاح الطوارئ
            '/get-hardware-id/',   # API للحصول على Hardware ID
            '/check-status/',      # API للتحقق من حالة الترخيص
            '/admin/',             # لوحة الإدارة (للمطور)
            '/static/',            # الملفات الثابتة (CSS, JS)
            '/media/',             # الملفات المرفوعة (صور)
            '/login/',             # صفحة تسجيل الدخول
            '/logout/',            # صفحة تسجيل الخروج
        ]
    
    def __call__(self, request):
        """
        يتم تنفيذه لكل طلب (Request)
        """
        
        # 1. التحقق: هل المسار الحالي مستثنى من التحقق؟
        current_path = request.path
        is_exempt = any(current_path.startswith(url) for url in self.exempt_urls)
        
        # إذا كان المسار مستثنى، مرر الطلب بدون تحقق
        if is_exempt:
            return self.get_response(request)
        
        # 2. التحقق من وجود ترخيص مفعل
        try:
            license_obj = License.objects.get(is_active=True)
            
            # 2.1. التحقق من انتهاء الصلاحية
            if license_obj.is_expired():
                # إلغاء تفعيل الترخيص المنتهي
                license_obj.is_active = False
                license_obj.save()
                return redirect('/activate/?expired=1')
            
            # 2.2. التحقق من مطابقة Hardware ID (منع النسخ)
            current_hardware = HardwareID.generate()
            if license_obj.hardware_id != current_hardware:
                # تم نسخ النظام إلى جهاز آخر
                return redirect('/activate/?hardware_mismatch=1')
            
        except License.DoesNotExist:
            # لا يوجد ترخيص مفعل
            return redirect('/activate/')
        
        # 3. كل شيء على ما يرام، مرر الطلب
        return self.get_response(request)


class LicenseCheckMiddleware:
    """
    وسيط بسيط للتحقق من وجود ترخيص صالح
    (بديل أبسط للاستخدام في التطبيقات الأخرى)
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        try:
            license_obj = License.objects.get(is_active=True)
            if not license_obj.is_expired():
                request.has_valid_license = True
                request.license_info = {
                    'customer_name': license_obj.customer_name,
                    'expiry_date': license_obj.expiry_date,
                    'license_type': license_obj.get_license_type_display(),
                }
            else:
                request.has_valid_license = False
        except License.DoesNotExist:
            request.has_valid_license = False
        
        return self.get_response(request)