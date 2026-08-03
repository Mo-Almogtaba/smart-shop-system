"""
واجهات إدارة الصيانة
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, F
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import timedelta
from .models import Maintenance
from apps.customers.models import Customer
from apps.products.models import Product
from apps.maintenance.models import Maintenance
import random
import string


def get_sidebar_counts():
    """الحصول على عدادات للقائمة الجانبية"""
    low_stock_count = Product.objects.filter(
        is_active=True,
        quantity__lte=F('min_quantity')
    ).count()
    
    pending_maintenance = Maintenance.objects.filter(
        status__in=['pending', 'repairing', 'waiting_parts']
    ).count()
    
    return {
        'low_stock_count': low_stock_count,
        'pending_maintenance': pending_maintenance,
    }


@login_required
def maintenance_list_view(request):
    """عرض قائمة الصيانة مع البحث والتصفية"""
    
    search = request.GET.get('search', '').strip()
    status_filter = request.GET.get('status', '')
    
    maintenance = Maintenance.objects.all().order_by('-received_date')
    
    if search:
        maintenance = maintenance.filter(
            Q(receipt_number__icontains=search) |
            Q(customer_name__icontains=search) |
            Q(customer_phone__icontains=search) |
            Q(device_name__icontains=search) |
            Q(device_imei__icontains=search)
        )
    
    if status_filter:
        maintenance = maintenance.filter(status=status_filter)
    
    paginator = Paginator(maintenance, 20)
    page_number = request.GET.get('page', 1)
    maintenance_page = paginator.get_page(page_number)
    
    stats = {
        'pending': Maintenance.objects.filter(status='pending').count(),
        'repairing': Maintenance.objects.filter(status='repairing').count(),
        'waiting_parts': Maintenance.objects.filter(status='waiting_parts').count(),
        'repaired': Maintenance.objects.filter(status='repaired').count(),
        'delivered': Maintenance.objects.filter(status='delivered').count(),
    }
    
    context = {
        'maintenance': maintenance_page,
        'search': search,
        'status_filter': status_filter,
        'stats': stats,
        'status_choices': Maintenance.STATUS_CHOICES,
        'total_maintenance': Maintenance.objects.count(),
        **get_sidebar_counts(),
    }
    
    return render(request, 'maintenance/maintenance_list.html', context)


@login_required
def maintenance_create_view(request):
    """إضافة جهاز للصيانة"""
    
    if request.method == 'POST':
        customer_name = request.POST.get('customer_name', '').strip()
        customer_phone = request.POST.get('customer_phone', '').strip()
        customer_id = request.POST.get('customer', '')
        
        device_name = request.POST.get('device_name', '').strip()
        device_model = request.POST.get('device_model', '').strip()
        device_imei = request.POST.get('device_imei', '').strip()
        device_serial = request.POST.get('device_serial', '').strip()
        
        issue_description = request.POST.get('issue_description', '').strip()
        estimated_cost = request.POST.get('estimated_cost', 0) or 0
        
        assigned_to = request.POST.get('assigned_to', '')
        notes = request.POST.get('notes', '').strip()
        
        # ✅ إذا تم اختيار عميل مسجل
        if customer_id:
            try:
                customer = Customer.objects.get(id=customer_id)
                # تعبئة البيانات من العميل المسجل
                customer_name = customer.name
                customer_phone = customer.phone
            except Customer.DoesNotExist:
                pass
        
        # التحقق من البيانات المطلوبة
        if not customer_name:
            messages.error(request, '❌ اسم العميل مطلوب')
            return render(request, 'maintenance/maintenance_form.html', {
                'customers': Customer.objects.filter(is_active=True),
                'products': Product.objects.filter(is_active=True),
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        if not customer_phone:
            messages.error(request, '❌ رقم الهاتف مطلوب')
            return render(request, 'maintenance/maintenance_form.html', {
                'customers': Customer.objects.filter(is_active=True),
                'products': Product.objects.filter(is_active=True),
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        if not device_name:
            messages.error(request, '❌ نوع الجهاز مطلوب')
            return render(request, 'maintenance/maintenance_form.html', {
                'customers': Customer.objects.filter(is_active=True),
                'products': Product.objects.filter(is_active=True),
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        if not issue_description:
            messages.error(request, '❌ وصف العطل مطلوب')
            return render(request, 'maintenance/maintenance_form.html', {
                'customers': Customer.objects.filter(is_active=True),
                'products': Product.objects.filter(is_active=True),
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        # توليد رقم إيصال فريد
        receipt_number = generate_receipt_number()
        
        # إنشاء سجل الصيانة
        maintenance = Maintenance(
            customer_name=customer_name,
            customer_phone=customer_phone,
            device_name=device_name,
            device_model=device_model,
            device_imei=device_imei if device_imei else None,
            device_serial=device_serial if device_serial else None,
            issue_description=issue_description,
            estimated_cost=estimated_cost or 0,
            status='pending',
            receipt_number=receipt_number,
            notes=notes,
        )
        
        if customer_id:
            try:
                customer = Customer.objects.get(id=customer_id)
                maintenance.customer = customer
            except Customer.DoesNotExist:
                pass
        
        if assigned_to:
            maintenance.assigned_to_id = assigned_to
        
        maintenance.save()
        
        messages.success(request, f'✅ تم تسجيل جهاز {device_name} للصيانة برقم {receipt_number}')
        return redirect('/maintenance/')
    
    context = {
        'customers': Customer.objects.filter(is_active=True),
        'products': Product.objects.filter(is_active=True),
        'is_edit': False,
        **get_sidebar_counts(),
    }
    
    return render(request, 'maintenance/maintenance_form.html', context)


@login_required
def maintenance_update_view(request, maintenance_id):
    """تحديث حالة الصيانة"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بتعديل الصيانة')
        return redirect('/maintenance/')
    
    maintenance = get_object_or_404(Maintenance, id=maintenance_id)
    
    if request.method == 'POST':
        maintenance.status = request.POST.get('status', maintenance.status)
        maintenance.final_cost = request.POST.get('final_cost', 0) or 0
        maintenance.notes = request.POST.get('notes', maintenance.notes)
        
        if maintenance.status == 'repaired' and not maintenance.completed_date:
            maintenance.completed_date = timezone.now()
        elif maintenance.status == 'delivered' and not maintenance.delivered_date:
            maintenance.delivered_date = timezone.now()
        
        maintenance.save()
        
        status_display = dict(Maintenance.STATUS_CHOICES).get(maintenance.status, maintenance.status)
        messages.success(request, f'✅ تم تحديث حالة الصيانة إلى: {status_display}')
        return redirect('/maintenance/')
    
    context = {
        'maintenance': maintenance,
        'status_choices': Maintenance.STATUS_CHOICES,
        **get_sidebar_counts(),
    }
    
    return render(request, 'maintenance/maintenance_update.html', context)


@login_required
def maintenance_detail_view(request, maintenance_id):
    """عرض تفاصيل الصيانة"""
    
    maintenance = get_object_or_404(Maintenance, id=maintenance_id)
    
    context = {
        'maintenance': maintenance,
        **get_sidebar_counts(),
    }
    
    return render(request, 'maintenance/maintenance_detail.html', context)


@login_required
def maintenance_delete_view(request, maintenance_id):
    """حذف سجل صيانة"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بحذف الصيانة')
        return redirect('/maintenance/')
    
    maintenance = get_object_or_404(Maintenance, id=maintenance_id)
    
    if request.method == 'POST':
        receipt_number = maintenance.receipt_number
        maintenance.delete()
        messages.success(request, f'✅ تم حذف سجل الصيانة #{receipt_number}')
        return redirect('/maintenance/')
    
    return render(request, 'maintenance/maintenance_delete.html', {
        'maintenance': maintenance,
        **get_sidebar_counts(),
    })


@login_required
def maintenance_print_view(request, maintenance_id):
    """طباعة إيصال الصيانة"""
    
    maintenance = get_object_or_404(Maintenance, id=maintenance_id)
    
    return render(request, 'maintenance/maintenance_print.html', {
        'maintenance': maintenance,
        **get_sidebar_counts(),
    })


@login_required
def maintenance_today_view(request):
    """عرض صيانة اليوم"""
    
    today = timezone.now().date()
    today_start = timezone.datetime.combine(today, timezone.datetime.min.time())
    today_end = timezone.datetime.combine(today, timezone.datetime.max.time())
    
    maintenance = Maintenance.objects.filter(
        received_date__gte=today_start,
        received_date__lte=today_end
    ).order_by('-received_date')
    
    context = {
        'maintenance': maintenance,
        'total_today': maintenance.count(),
        **get_sidebar_counts(),
    }
    
    return render(request, 'maintenance/maintenance_today.html', context)


# ============================================================
# دوال مساعدة
# ============================================================

def generate_receipt_number():
    """توليد رقم إيصال فريد"""
    prefix = 'MNT'
    date_part = timezone.now().strftime('%Y%m%d')
    random_part = ''.join(random.choices(string.digits, k=4))
    return f"{prefix}-{date_part}-{random_part}"