"""
نموذج الصيانة
"""

from django.db import models
from django.contrib.auth import get_user_model
from apps.customers.models import Customer
from apps.products.models import Product

User = get_user_model()


class Maintenance(models.Model):
    """
    نموذج الصيانة
    """
    
    # ============================================================
    # حالات الصيانة
    # ============================================================
    STATUS_CHOICES = [
        ('pending', 'قيد التشخيص'),
        ('repairing', 'جاري الإصلاح'),
        ('waiting_parts', 'بانتظار قطع'),
        ('repaired', 'تم الإصلاح'),
        ('delivered', 'تم التسليم'),
        ('cancelled', 'ملغى'),
    ]
    
    # ============================================================
    # معلومات العميل والجهاز
    # ============================================================
    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='العميل'
    )
    customer_name = models.CharField(max_length=200, verbose_name='اسم العميل')
    customer_phone = models.CharField(max_length=20, verbose_name='رقم الهاتف')
    customer_id_image = models.ImageField(
        upload_to='maintenance/ids/',
        blank=True,
        null=True,
        verbose_name='صورة الهوية'
    )
    
    # ============================================================
    # معلومات الجهاز
    # ============================================================
    device_name = models.CharField(max_length=200, verbose_name='نوع الجهاز')
    device_model = models.CharField(max_length=100, blank=True, verbose_name='الموديل')
    device_imei = models.CharField(max_length=20, blank=True, null=True, verbose_name='IMEI')
    device_serial = models.CharField(max_length=50, blank=True, null=True, verbose_name='الرقم التسلسلي')
    
    # ربط بالمنتج (إذا كان موجوداً في المخزون)
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='المنتج المرتبط'
    )
    
    # ============================================================
    # معلومات العطل
    # ============================================================
    issue_description = models.TextField(verbose_name='وصف العطل')
    estimated_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='التكلفة التقديرية'
    )
    final_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='التكلفة النهائية'
    )
    
    # ============================================================
    # معلومات الفني
    # ============================================================
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='maintenance_tasks',
        verbose_name='الفني المسؤول'
    )
    
    # ============================================================
    # الحالة والوقت
    # ============================================================
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='الحالة'
    )
    receipt_number = models.CharField(max_length=20, unique=True, verbose_name='رقم الإيصال')
    
    # ============================================================
    # التواريخ
    # ============================================================
    received_date = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الاستلام')
    estimated_completion = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الانتهاء المتوقع')
    completed_date = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ الإكمال')
    delivered_date = models.DateTimeField(null=True, blank=True, verbose_name='تاريخ التسليم')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    # ============================================================
    # ملاحظات
    # ============================================================
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    
    class Meta:
        verbose_name = 'صيانة'
        verbose_name_plural = 'الصيانة'
        ordering = ['-received_date']
    
    def __str__(self):
        return f"صيانة #{self.receipt_number} - {self.customer_name}"
    
    @property
    def is_completed(self):
        """هل تم إكمال الصيانة؟"""
        return self.status in ['repaired', 'delivered']
    
    @property
    def is_in_progress(self):
        """هل هي قيد التنفيذ؟"""
        return self.status in ['pending', 'repairing', 'waiting_parts']