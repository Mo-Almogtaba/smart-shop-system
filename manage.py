#!/usr/bin/env python
import os
import sys


def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smart_shop.settings')
    
    if 'createsuperuser' in sys.argv:
        if os.path.exists('.public_version'):
            print("\n" + "=" * 60)
            print("⚠️  هذا الأمر غير متاح في النسخة العامة!")
            print("=" * 60)
            print("\n📌  النظام مرخص ولا يمكن إنشاء مستخدمين جدد.")
            print("📞  يرجى التواصل مع المطور للحصول على ترخيص.")
            print("\n" + "=" * 60)
            sys.exit(1)
    
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()