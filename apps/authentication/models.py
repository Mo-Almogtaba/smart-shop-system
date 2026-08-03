from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """
    نموذج المستخدم المخصص
    يوسع نموذج المستخدم الافتراضي في Django
    """
    
    # رقم الهاتف
    phone = models.CharField(
        max_length=20, 
        blank=True, 
        null=True,
        verbose_name='رقم الهاتف'
    )
    
    # نوع المستخدم
    USER_TYPES = [
        ('admin', 'أدمن'),
        ('cashier', 'كاشير'),
    ]
    
    user_type = models.CharField(
        max_length=20, 
        choices=USER_TYPES, 
        default='cashier',
        verbose_name='نوع المستخدم'
    )
    
    # هل المستخدم نشط في النظام؟
    is_active_user = models.BooleanField(
        default=True,
        verbose_name='مفعل'
    )
    
    # تاريخ الانضمام
    joined_date = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاريخ الانضمام'
    )
    
    class Meta:
        verbose_name = 'مستخدم'
        verbose_name_plural = 'المستخدمين'
    
    def __str__(self):
        return f"{self.username} - {self.get_user_type_display()}"
    
    @property
    def is_admin(self):
        """التحقق من أن المستخدم أدمن"""
        return self.user_type == 'admin'
    
    @property
    def is_cashier(self):
        """التحقق من أن المستخدم كاشير"""
        return self.user_type == 'cashier'