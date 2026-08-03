from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class License(models.Model):
    """
    نموذج الترخيص
    """
    
    # أنواع التراخيص
    LICENSE_TYPES = [
        ('trial', 'تجريبي'),
        ('monthly', 'شهري'),
        ('yearly', 'سنوي'),
        ('lifetime', 'مدى الحياة'),
    ]
    
    # المفتاح الأساسي للترخيص
    license_key = models.CharField(max_length=50, unique=True)
    license_type = models.CharField(max_length=20, choices=LICENSE_TYPES, default='trial')
    
    # بيانات العميل
    customer_name = models.CharField(max_length=200)
    customer_phone = models.CharField(max_length=20)
    shop_name = models.CharField(max_length=200, blank=True)
    
    # معرف الجهاز (يمنع النسخ)
    hardware_id = models.CharField(max_length=256, blank=True, null=True)
    
    # التواريخ
    activation_date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField()
    
    # الحالة
    is_active = models.BooleanField(default=False)
    
    # عدد المحاولات الفاشلة
    failed_attempts = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.license_key} - {self.customer_name}"
    
    def is_expired(self):
        """التحقق من انتهاء الصلاحية"""
        from django.utils import timezone
        return timezone.now() > self.expiry_date
    
    class Meta:
        verbose_name = 'ترخيص'
        verbose_name_plural = 'التراخيص'