"""
نموذج المنتجات والمخزون
"""

from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.auth import get_user_model
from apps.suppliers.models import Supplier

User = get_user_model()


class Category(models.Model):
    """
    تصنيف المنتجات (مثل: هواتف، أجهزة لوحية، إكسسوارات)
    """
    name = models.CharField(max_length=100, unique=True, verbose_name='اسم التصنيف')
    description = models.TextField(blank=True, verbose_name='الوصف')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    is_active = models.BooleanField(default=True, verbose_name='مفعل')
    
    class Meta:
        verbose_name = 'تصنيف'
        verbose_name_plural = 'التصنيفات'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Brand(models.Model):
    """
    ماركة المنتج (مثل: Apple, Samsung, Xiaomi)
    """
    name = models.CharField(max_length=100, unique=True, verbose_name='اسم الماركة')
    logo = models.ImageField(upload_to='brands/', blank=True, null=True, verbose_name='شعار الماركة')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإنشاء')
    is_active = models.BooleanField(default=True, verbose_name='مفعل')
    
    class Meta:
        verbose_name = 'ماركة'
        verbose_name_plural = 'الماركات'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Product(models.Model):
    """
    نموذج المنتج الرئيسي
    """
    
    # ============================================================
    # المعلومات الأساسية
    # ============================================================
    name = models.CharField(max_length=200, verbose_name='اسم المنتج')
    brand = models.ForeignKey(
        Brand, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name='الماركة'
    )
    category = models.ForeignKey(
        Category, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name='التصنيف'
    )
    model = models.CharField(max_length=100, blank=True, verbose_name='الموديل')
    description = models.TextField(blank=True, verbose_name='الوصف')
    
    # ============================================================
    # الأرقام التسلسلية
    # ============================================================
    imei = models.CharField(
        max_length=20, 
        blank=True, 
        null=True, 
        unique=True,
        verbose_name='IMEI'
    )
    serial_number = models.CharField(
        max_length=50, 
        blank=True, 
        null=True,
        verbose_name='الرقم التسلسلي'
    )
    
    # ============================================================
    # الأسعار (بالجنيه السوداني)
    # ============================================================
    purchase_price = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        verbose_name='سعر الشراء'
    )
    selling_price = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        verbose_name='سعر البيع'
    )
    wholesale_price = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        blank=True, 
        null=True,
        verbose_name='سعر الجملة'
    )
    
    # ============================================================
    # المخزون
    # ============================================================
    quantity = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='الكمية المتاحة'
    )
    min_quantity = models.IntegerField(
        default=5,
        validators=[MinValueValidator(0)],
        verbose_name='الحد الأدنى للمخزون'
    )
    
    # ============================================================
    # الصور والباركود
    # ============================================================
    image = models.ImageField(
        upload_to='products/',
        blank=True, 
        null=True,
        verbose_name='صورة المنتج'
    )
    barcode = models.ImageField(
        upload_to='barcodes/',
        blank=True, 
        null=True,
        verbose_name='باركود المنتج'
    )
    barcode_text = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='نص الباركود'
    )
    
    # ============================================================
    # المورد
    # ============================================================
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='المورد'
    )
    
    # ============================================================
    # التواريخ
    # ============================================================
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاريخ الإضافة')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ التحديث')
    
    # ============================================================
    # الحالة
    # ============================================================
    is_active = models.BooleanField(default=True, verbose_name='مفعل')
    
    class Meta:
        verbose_name = 'منتج'
        verbose_name_plural = 'المنتجات'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.brand.name if self.brand else ''}"
    
    @property
    def is_low_stock(self):
        """التحقق من نقص المخزون"""
        return self.quantity <= self.min_quantity
    
    @property
    def profit_margin(self):
        """حساب هامش الربح"""
        if self.purchase_price > 0:
            return float(self.selling_price) - float(self.purchase_price)
        return 0
    
    @property
    def profit_margin_percentage(self):
        """نسبة هامش الربح"""
        if self.purchase_price > 0:
            return (self.profit_margin / float(self.purchase_price)) * 100
        return 0
    
    # ============================================================
    # ✅ دوال التكلفة المتقدمة (لحساب الربح عند تغير الأسعار)
    # ============================================================
    
    @property
    def average_purchase_price(self):
        """
        حساب متوسط سعر الشراء من سجل المشتريات
        """
        history = self.purchase_history.all()
        if not history.exists():
            return float(self.purchase_price)
        
        total_cost = sum(float(h.total_price) for h in history)
        total_quantity = sum(h.quantity for h in history)
        
        if total_quantity > 0:
            return total_cost / total_quantity
        return float(self.purchase_price)
    
    @property
    def total_cost(self):
        """
        إجمالي تكلفة المخزون الحالي (باستخدام FIFO)
        """
        history = self.purchase_history.all().order_by('created_at')
        remaining = self.quantity
        total_value = 0
        
        for h in history:
            if remaining <= 0:
                break
            if h.quantity <= remaining:
                total_value += float(h.total_price)
                remaining -= h.quantity
            else:
                total_value += float(h.purchase_price) * remaining
                remaining = 0
        
        return total_value
    
    @property
    def average_cost_per_unit(self):
        """
        متوسط التكلفة للقطعة الواحدة
        """
        if self.quantity > 0:
            return self.total_cost / self.quantity
        return float(self.purchase_price)
    
    @property
    def profit_at_current_prices(self):
        """
        الربح إذا تم بيع المخزون بسعر البيع الحالي
        """
        return (float(self.selling_price) * self.quantity) - self.total_cost
    
    def reduce_quantity(self, amount):
        """خفض الكمية عند البيع"""
        if amount > self.quantity:
            raise ValueError(f"الكمية المطلوبة ({amount}) أكبر من المتاحة ({self.quantity})")
        self.quantity -= amount
        self.save()
    
    def increase_quantity(self, amount):
        """زيادة الكمية عند إضافة مخزون جديد"""
        self.quantity += amount
        self.save()


# ============================================================
# ✅ نموذج سجل المشتريات (PurchaseHistory)
# ============================================================
class PurchaseHistory(models.Model):
    """
    سجل مشتريات المنتج (لتتبع الموردين والأسعار)
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='purchase_history',
        verbose_name='المنتج'
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='المورد'
    )
    quantity = models.IntegerField(
        verbose_name='الكمية المشتراة'
    )
    purchase_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='سعر الشراء للقطعة'
    )
    total_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='الإجمالي'
    )
    notes = models.TextField(
        blank=True,
        verbose_name='ملاحظات'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاريخ الشراء'
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='أضيف بواسطة'
    )
    
    class Meta:
        verbose_name = 'سجل شراء'
        verbose_name_plural = 'سجل المشتريات'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.product.name} - {self.supplier.name if self.supplier else 'مورد غير محدد'} - {self.quantity} قطعة"