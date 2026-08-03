"""
نموذج المبيعات والفواتير
"""

from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.auth import get_user_model
from apps.customers.models import Customer
from apps.products.models import Product

User = get_user_model()


class Invoice(models.Model):
    """
    نموذج الفاتورة
    """
    
    # ============================================================
    # طرق الدفع
    # ============================================================
    PAYMENT_METHODS = [
        ('cash', 'كاش'),
        ('electronic', 'إلكتروني'),
        ('credit', 'آجل/تقسيط'),
    ]
    
    PAYMENT_STATUS = [
        ('paid', 'مدفوع'),
        ('partial', 'مدفوع جزئياً'),
        ('unpaid', 'غير مدفوع'),
    ]
    
    # ============================================================
    # المعلومات الأساسية
    # ============================================================
    invoice_number = models.CharField(max_length=20, unique=True, verbose_name='رقم الفاتورة')
    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='العميل'
    )
    cashier = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='الكاشير'
    )
    
    # ============================================================
    # المبالغ
    # ============================================================
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='المجموع'
    )
    discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='الخصم'
    )
    discount_type = models.CharField(
        max_length=10,
        choices=[('fixed', 'مبلغ ثابت'), ('percentage', 'نسبة مئوية')],
        default='fixed',
        verbose_name='نوع الخصم'
    )
    paid_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='المدفوع'
    )
    remaining_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='المتبقي'
    )
    
    # ============================================================
    # الدفع
    # ============================================================
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS,
        default='cash',
        verbose_name='طريقة الدفع'
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default='paid',
        verbose_name='حالة الدفع'
    )
    
    # ============================================================
    # معلومات إضافية
    # ============================================================
    notes = models.TextField(blank=True, verbose_name='ملاحظات')
    
    # ============================================================
    # التواريخ
    # ============================================================
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    class Meta:
        verbose_name = 'فاتورة'
        verbose_name_plural = 'الفواتير'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"فاتورة #{self.invoice_number} - {self.customer.name if self.customer else 'بدون عميل'}"
    
    @property
    def is_paid(self):
        """هل الفاتورة مدفوعة بالكامل؟"""
        return self.payment_status == 'paid'
    
    @property
    def is_partial(self):
        """هل الفاتورة مدفوعة جزئياً؟"""
        return self.payment_status == 'partial'
    
    def calculate_remaining(self):
        """حساب المبلغ المتبقي"""
        self.remaining_amount = self.total_amount - self.discount - self.paid_amount
        if self.remaining_amount <= 0:
            self.remaining_amount = 0
            self.payment_status = 'paid'
        elif self.paid_amount > 0:
            self.payment_status = 'partial'
        else:
            self.payment_status = 'unpaid'
        self.save()
        return self.remaining_amount


class InvoiceItem(models.Model):
    """
    بنود الفاتورة (المنتجات المباعة)
    """
    
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='الفاتورة'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        verbose_name='المنتج'
    )
    quantity = models.IntegerField(
        validators=[MinValueValidator(1)],
        verbose_name='الكمية'
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='سعر الوحدة'
    )
    total_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='الإجمالي'
    )
    discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='خصم البند'
    )
    
    # ============================================================
    # ✅ حقل تبديل سعر الجملة
    # ============================================================
    use_wholesale = models.BooleanField(
        default=False,
        verbose_name='سعر الجملة'
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإضافة')
    
    class Meta:
        verbose_name = 'بند فاتورة'
        verbose_name_plural = 'بنود الفاتورة'
    
    def __str__(self):
        return f"{self.product.name} x{self.quantity}"
    
    def save(self, *args, **kwargs):
        """حساب الإجمالي تلقائياً"""
        self.total_price = self.quantity * self.unit_price - self.discount
        super().save(*args, **kwargs)
    
    @property
    def profit(self):
        """هامش الربح لهذا البند"""
        return (self.unit_price - self.product.purchase_price) * self.quantity