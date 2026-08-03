"""
نموذج الموردين
"""

from django.db import models
from django.core.validators import MinValueValidator


class Supplier(models.Model):
    """
    نموذج المورد
    """
    
    # ============================================================
    # المعلومات الأساسية
    # ============================================================
    name = models.CharField(max_length=200, unique=True, verbose_name='اسم المورد')
    phone = models.CharField(max_length=20, verbose_name='رقم الهاتف')
    email = models.EmailField(blank=True, null=True, verbose_name='البريد الإلكتروني')
    address = models.TextField(blank=True, verbose_name='العنوان')
    
    # ============================================================
    # معلومات إضافية
    # ============================================================
    contact_person = models.CharField(max_length=100, blank=True, verbose_name='شخص الاتصال')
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
        verbose_name = 'مورد'
        verbose_name_plural = 'الموردين'
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    @property
    def total_products(self):
        """عدد المنتجات الموردة"""
        from apps.products.models import Product
        return Product.objects.filter(supplier=self).count()
    
    @property
    def total_purchases(self):
        """إجمالي المشتريات من هذا المورد"""
        # سيتم إضافته لاحقاً في نظام المشتريات
        return 0