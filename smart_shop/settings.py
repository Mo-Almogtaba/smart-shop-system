"""
Django settings for smart_shop project.
نظام إدارة محلات الأجهزة الذكية - Offline POS
"""

import os
from pathlib import Path
from django.contrib.messages import constants as messages

# بناء مسار المشروع
BASE_DIR = Path(__file__).resolve().parent.parent

# 🔐 الأمان (للتطوير المحلي)
SECRET_KEY = 'django-insecure-@8x!q9z3#v7m2k5n8p1w4t6y9b2c5e7h9j3l6m8n1p4w7t9y2b5c8e1'

# 🚨 للتطوير فقط - في الإنتاج غيّر إلى False
DEBUG = True

# 🌐 السماح بجميع المضيفين (للشبكة المحلية)
ALLOWED_HOSTS = ['*']

# 📦 التطبيقات المثبتة
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # تطبيقاتنا
    'apps.authentication.apps.AuthenticationConfig',
    'apps.license.apps.LicenseConfig',
    'apps.products.apps.ProductsConfig',
    'apps.customers.apps.CustomersConfig',
    'apps.suppliers.apps.SuppliersConfig',
    'apps.sales.apps.SalesConfig',
    'apps.maintenance.apps.MaintenanceConfig',
    'apps.reports.apps.ReportsConfig',
]

# 🔧 الوسيطات
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    
    # ميدلوير التحقق من الترخيص
    'apps.license.middleware.LicenseMiddleware',
]

# 🌐 الروابط الرئيسية
ROOT_URLCONF = 'smart_shop.urls'

# 📄 إعدادات القوالب
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

# 🚀 WSGI
WSGI_APPLICATION = 'smart_shop.wsgi.application'

# 🗄️ قاعدة البيانات (SQLite - Offline)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# 🔑 التحقق من كلمات المرور
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# 🌍 اللغة والوقت (السودان)
LANGUAGE_CODE = 'ar'
TIME_ZONE = 'Africa/Khartoum'
USE_I18N = True
USE_TZ = False  # Offline لا نحتاج مناطق زمنية

# الملفات الثابتة (CSS, JS)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# ✅ الملفات المرفوعة (الصور) - الأهم
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
# 📦 تخزين الملفات (محلي)
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'
DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'

# 👤 نموذج المستخدم المخصص
AUTH_USER_MODEL = 'authentication.User'

# 🔐 روابط تسجيل الدخول
LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/dashboard/'
LOGOUT_REDIRECT_URL = '/login/'

# 🛡️ إعدادات الأمان للشبكة المحلية
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# ✉️ البريد الإلكتروني (للمستقبل - Offline)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# 🏷️ إعدادات إضافية
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# 📌 إعدادات النظام
SYSTEM_NAME = 'نظام إدارة محلات الأجهزة الذكية'
SYSTEM_VERSION = '1.0.0'
SYSTEM_CURRENCY = 'ج.س'  # جنيه سوداني

# 🔑 إعدادات الترخيص
TRIAL_DAYS = 30  # مدة النسخة التجريبية

# 🖨️ إعدادات الطابعة الحرارية
THERMAL_PRINTER = {
    'vendor_id': 0x0483,
    'product_id': 0x5740,
    'timeout': 10,
}

# 📱 إعدادات واتساب
WHATSAPP_NUMBER = ''

# 📋 عدد الأصناف في الفاتورة الواحدة
MAX_INVOICE_ITEMS = 50

# 📊 عدد المنتجات في الصفحة الواحدة
PRODUCTS_PER_PAGE = 20

# ⚠️ حد التنبيه لنقص المخزون
MIN_STOCK_ALERT = 5

# 🗄️ النسخ الاحتياطي
BACKUP_PATH = BASE_DIR / 'backups'
BACKUP_KEEP_DAYS = 30

# 📨 إعدادات الرسائل
MESSAGE_TAGS = {
    messages.DEBUG: 'debug',
    messages.INFO: 'info',
    messages.SUCCESS: 'success',
    messages.WARNING: 'warning',
    messages.ERROR: 'error',
}