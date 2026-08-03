"""
واجهات إدارة العملاء
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum, F
from django.core.paginator import Paginator
from .models import Customer
from apps.sales.models import Invoice
from apps.products.models import Product
from apps.maintenance.models import Maintenance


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
def customer_list_view(request):
    """عرض قائمة العملاء مع البحث"""
    
    search = request.GET.get('search', '').strip()
    show_debtors = request.GET.get('debtors', '')
    
    customers = Customer.objects.filter(is_active=True)
    
    if search:
        customers = customers.filter(
            Q(name__icontains=search) |
            Q(phone__icontains=search) |
            Q(email__icontains=search)
        )
    
    if show_debtors:
        customers = customers.filter(remaining_balance__gt=0)
    
    customers = customers.order_by('-created_at')
    
    paginator = Paginator(customers, 20)
    page_number = request.GET.get('page', 1)
    customers_page = paginator.get_page(page_number)
    
    context = {
        'customers': customers_page,
        'search': search,
        'show_debtors': show_debtors,
        'total_customers': Customer.objects.filter(is_active=True).count(),
        **get_sidebar_counts(),
    }
    
    return render(request, 'customers/customer_list.html', context)


@login_required
def customer_create_view(request):
    """إضافة عميل جديد"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بإضافة عملاء')
        return redirect('/customers/')
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        email = request.POST.get('email', '').strip()
        address = request.POST.get('address', '').strip()
        notes = request.POST.get('notes', '').strip()
        
        if not name:
            messages.error(request, '❌ اسم العميل مطلوب')
            return render(request, 'customers/customer_form.html', {
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        if not phone:
            messages.error(request, '❌ رقم الهاتف مطلوب')
            return render(request, 'customers/customer_form.html', {
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        if Customer.objects.filter(phone=phone).exists():
            messages.error(request, '❌ هذا الرقم مسجل بالفعل')
            return render(request, 'customers/customer_form.html', {
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        customer = Customer(
            name=name,
            phone=phone,
            email=email if email else None,
            address=address,
            notes=notes,
            is_active=True,
        )
        customer.save()
        
        messages.success(request, f'✅ تم إضافة العميل {customer.name} بنجاح')
        return redirect('/customers/')
    
    return render(request, 'customers/customer_form.html', {
        'is_edit': False,
        **get_sidebar_counts(),
    })


@login_required
def customer_update_view(request, customer_id):
    """تعديل بيانات عميل"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بتعديل العملاء')
        return redirect('/customers/')
    
    customer = get_object_or_404(Customer, id=customer_id)
    
    if request.method == 'POST':
        customer.name = request.POST.get('name', '').strip()
        customer.phone = request.POST.get('phone', '').strip()
        customer.email = request.POST.get('email', '').strip() or None
        customer.address = request.POST.get('address', '').strip()
        customer.notes = request.POST.get('notes', '').strip()
        
        if not customer.name:
            messages.error(request, '❌ اسم العميل مطلوب')
            return render(request, 'customers/customer_form.html', {
                'customer': customer,
                'is_edit': True,
                **get_sidebar_counts(),
            })
        
        if not customer.phone:
            messages.error(request, '❌ رقم الهاتف مطلوب')
            return render(request, 'customers/customer_form.html', {
                'customer': customer,
                'is_edit': True,
                **get_sidebar_counts(),
            })
        
        customer.save()
        
        messages.success(request, f'✅ تم تحديث بيانات {customer.name} بنجاح')
        return redirect('/customers/')
    
    return render(request, 'customers/customer_form.html', {
        'customer': customer,
        'is_edit': True,
        **get_sidebar_counts(),
    })


@login_required
def customer_delete_view(request, customer_id):
    """حذف عميل (تعطيل)"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بحذف العملاء')
        return redirect('/customers/')
    
    customer = get_object_or_404(Customer, id=customer_id)
    
    if request.method == 'POST':
        customer_name = customer.name
        customer.is_active = False
        customer.save()
        messages.success(request, f'✅ تم حذف العميل {customer_name} بنجاح')
        return redirect('/customers/')
    
    return render(request, 'customers/customer_delete.html', {
        'customer': customer,
        **get_sidebar_counts(),
    })


@login_required
def customer_detail_view(request, customer_id):
    """عرض تفاصيل العميل وتاريخ مشترياته"""
    
    customer = get_object_or_404(Customer, id=customer_id)
    
    invoices = Invoice.objects.filter(customer=customer).order_by('-created_at')
    
    total_spent = invoices.filter(payment_status='paid').aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    
    outstanding_debt = invoices.filter(
        payment_status__in=['partial', 'unpaid']
    ).aggregate(
        total=Sum('remaining_amount')
    )['total'] or 0
    
    context = {
        'customer': customer,
        'invoices': invoices[:10],
        'total_spent': total_spent,
        'outstanding_debt': outstanding_debt,
        'total_invoices': invoices.count(),
        **get_sidebar_counts(),
    }
    
    return render(request, 'customers/customer_detail.html', context)