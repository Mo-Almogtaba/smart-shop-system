"""
واجهات نظام الترخيص
تشمل صفحة التفعيل ومنطق التحقق ومفتاح الطوارئ
"""

from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from datetime import timedelta
from .models import License
from .utils import HardwareID

# ============================================================
# 🔑 مفتاح الطوارئ الثابت (Master Key)
# يفتح أي ترخيص للأبد - يستخدم فقط في حالات الطوارئ
# ============================================================
MASTER_KEYS = [
    "SHOP-MASTER-2025-FOREVER-KEY",      # المفتاح الرئيسي - غيّره!
    "EMERGENCY-RECOVERY-2025-KEY",       # مفتاح احتياطي
    "DEV-ACCESS-MASTER-2025-KEY",        # مفتاح للمطور
]


def activate_view(request):
    """
    صفحة تفعيل الترخيص
    تعرض نموذج إدخال المفتاح وتتحقق من صحته
    """
    
    # التحقق: هل يوجد ترخيص مفعل بالفعل؟
    try:
        existing_license = License.objects.get(is_active=True)
        if not existing_license.is_expired():
            return redirect('/')
    except License.DoesNotExist:
        pass
    
    # التحقق من رسائل URL
    expired = request.GET.get('expired')
    hardware_mismatch = request.GET.get('hardware_mismatch')
    
    if expired:
        messages.error(request, '⚠️ انتهت صلاحية الترخيص. يرجى التواصل مع المطور للتجديد.')
    elif hardware_mismatch:
        messages.error(request, '⚠️ هذا الترخيص مفعل على جهاز آخر. لا يمكن استخدامه هنا.')
    
    if request.method == 'POST':
        license_key = request.POST.get('license_key', '').strip().upper()
        
        if not license_key:
            messages.error(request, 'الرجاء إدخال مفتاح الترخيص')
            return render(request, 'license/activate.html')
        
        # ============================================================
        # 🔑 التحقق من مفتاح الطوارئ الثابت (Master Key)
        # ============================================================
        if license_key in MASTER_KEYS:
            # إنشاء ترخيص دائم (صلاحية 100 سنة)
            hardware_id = HardwareID.generate()
            expiry_date = timezone.now() + timedelta(days=36500)  # 100 سنة
            
            # التحقق: هل يوجد ترخيص بنفس المفتاح؟
            try:
                emergency_license = License.objects.get(license_key=license_key)
                if emergency_license.is_active:
                    # تمديد الصلاحية
                    emergency_license.expiry_date = expiry_date
                    emergency_license.is_active = True
                    emergency_license.hardware_id = hardware_id
                    emergency_license.activation_date = timezone.now()
                    emergency_license.save()
                    
                    messages.success(request, '✅ تم تمديد صلاحية مفتاح الطوارئ للأبد!')
                    return redirect('/')
                else:
                    # تفعيل الترخيص الموجود
                    emergency_license.hardware_id = hardware_id
                    emergency_license.is_active = True
                    emergency_license.activation_date = timezone.now()
                    emergency_license.expiry_date = expiry_date
                    emergency_license.save()
                    
                    messages.success(request, '✅ تم تفعيل مفتاح الطوارئ للأبد!')
                    return redirect('/')
                    
            except License.DoesNotExist:
                # إنشاء ترخيص جديد
                License.objects.create(
                    license_key=license_key,
                    license_type='lifetime',
                    customer_name='مفتاح الطوارئ (Master Key)',
                    customer_phone='0000000000',
                    shop_name='حالة طوارئ - تفعيل دائم',
                    hardware_id=hardware_id,
                    expiry_date=expiry_date,
                    is_active=True,
                    activation_date=timezone.now(),
                    failed_attempts=0
                )
                
                messages.success(request, '✅ تم تفعيل مفتاح الطوارئ للأبد!')
                return redirect('/')
        
        # ============================================================
        # التحقق العادي من الترخيص (للمستخدمين العاديين)
        # ============================================================
        try:
            license_obj = License.objects.get(license_key=license_key)
            
            if license_obj.is_active:
                messages.error(request, 'هذا الترخيص مفعل بالفعل على جهاز آخر')
                return render(request, 'license/activate.html')
            
            if license_obj.is_expired():
                messages.error(request, 'انتهت صلاحية هذا الترخيص')
                return render(request, 'license/activate.html')
            
            if license_obj.failed_attempts >= 5:
                messages.error(request, 'تم تجاوز عدد المحاولات المسموح بها، يرجى التواصل مع المطور')
                return render(request, 'license/activate.html')
            
            # تفعيل الترخيص العادي
            hardware_id = HardwareID.generate()
            license_obj.hardware_id = hardware_id
            license_obj.is_active = True
            license_obj.activation_date = timezone.now()
            license_obj.failed_attempts = 0
            license_obj.save()
            
            messages.success(request, f'✅ تم تفعيل الترخيص بنجاح! مرحباً {license_obj.customer_name}')
            return redirect('/')
            
        except License.DoesNotExist:
            messages.error(request, '❌ مفتاح الترخيص غير صحيح')
            
            # تسجيل محاولة فاشلة
            try:
                license_obj = License.objects.get(license_key=license_key)
                license_obj.failed_attempts += 1
                license_obj.save()
            except License.DoesNotExist:
                pass
            
            return render(request, 'license/activate.html')
    
    return render(request, 'license/activate.html')


def master_activate_view(request):
    """
    صفحة خاصة لتفعيل مفتاح الطوارئ
    يمكن الوصول إليها عبر: /master-activate/
    """
    
    if request.method == 'POST':
        master_key = request.POST.get('master_key', '').strip()
        
        if master_key in MASTER_KEYS:
            hardware_id = HardwareID.generate()
            expiry_date = timezone.now() + timedelta(days=36500)
            
            try:
                license_obj = License.objects.get(license_key=master_key)
                license_obj.hardware_id = hardware_id
                license_obj.is_active = True
                license_obj.activation_date = timezone.now()
                license_obj.expiry_date = expiry_date
                license_obj.save()
                messages.success(request, '✅ تم تفعيل مفتاح الطوارئ للأبد!')
            except License.DoesNotExist:
                License.objects.create(
                    license_key=master_key,
                    license_type='lifetime',
                    customer_name='مفتاح الطوارئ',
                    customer_phone='0000000000',
                    shop_name='تفعيل دائم',
                    hardware_id=hardware_id,
                    expiry_date=expiry_date,
                    is_active=True,
                    activation_date=timezone.now(),
                    failed_attempts=0
                )
                messages.success(request, '✅ تم تفعيل مفتاح الطوارئ للأبد!')
            
            return redirect('/')
        else:
            messages.error(request, '❌ مفتاح الطوارئ غير صحيح')
    
    return render(request, 'license/master_activate.html')


def check_license_status(request):
    """
    API للتحقق من حالة الترخيص (للـ AJAX)
    """
    try:
        license_obj = License.objects.get(is_active=True)
        
        data = {
            'is_active': True,
            'is_expired': license_obj.is_expired(),
            'customer_name': license_obj.customer_name,
            'expiry_date': license_obj.expiry_date.strftime('%Y-%m-%d'),
            'license_type': license_obj.get_license_type_display(),
        }
        
        return JsonResponse(data)
        
    except License.DoesNotExist:
        return JsonResponse({
            'is_active': False,
            'message': 'لا يوجد ترخيص مفعل'
        })


def get_hardware_id(request):
    """
    API للحصول على Hardware ID للجهاز الحالي
    """
    return JsonResponse({
        'hardware_id': HardwareID.generate()
    })