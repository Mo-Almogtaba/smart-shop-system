"""
نموذج العملاء
"""

from django.db import models
from django.core.validators import MinValueValidator


class Customer(models.Model):
    """
    نموذج العميل
    """
    
    # ============================================================
    # المعلومات الشخصية
    # ============================================================
    name = models.CharField(max_length=200, verbose_name='اسم العميل')
    phone = models.CharField(max_length=20, unique=True, verbose_name='رقم الهاتف')
    email = models.EmailField(blank=True, null=True, verbose_name='البريد الإلكتروني')
    address = models.TextField(blank=True, verbose_name='العنوان')
    
    # ============================================================
    # معلومات إضافية
    # ============================================================
    id_image = models.ImageField(
        upload_to='customers/ids/',
        blank=True,
        null=True,
        verbose_name='صورة الهوية'
    )
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    
    # ============================================================
    # التواريخ
    # ============================================================
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ التسجيل')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    # ============================================================
    # الحالة
    # ============================================================
    is_active = models.BooleanField(default=True, verbose_name='مفعل')
    
    class Meta:
        verbose_name = 'عميل'
        verbose_name_plural = 'العملاء'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.phone}"
    
    @property
    def total_purchases(self):
        """إجمالي مشتريات العميل"""
        from apps.sales.models import Invoice
        return Invoice.objects.filter(customer=self, payment_status='paid').count()
    
    @property
    def total_spent(self):
        """إجمالي المبلغ المنفق"""
        from apps.sales.models import Invoice
        from django.db.models import Sum
        result = Invoice.objects.filter(
            customer=self, 
            payment_status='paid'
        ).aggregate(total=Sum('total_amount'))
        return result['total'] or 0
    
    @property
    def outstanding_debt(self):
        """المبلغ المستحق على العميل"""
        from apps.sales.models import Invoice
        from django.db.models import Sum
        result = Invoice.objects.filter(
            customer=self,
            payment_status='partial'
        ).aggregate(total=Sum('remaining_amount'))
        return result['total'] or 0