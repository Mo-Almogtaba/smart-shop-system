"""
واجهات إدارة الموردين
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, F
from django.core.paginator import Paginator
from .models import Supplier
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
def supplier_list_view(request):
    """عرض قائمة الموردين مع البحث"""
    
    search = request.GET.get('search', '').strip()
    
    suppliers = Supplier.objects.filter(is_active=True)
    
    if search:
        suppliers = suppliers.filter(
            Q(name__icontains=search) |
            Q(phone__icontains=search) |
            Q(contact_person__icontains=search)
        )
    
    suppliers = suppliers.order_by('name')
    
    paginator = Paginator(suppliers, 20)
    page_number = request.GET.get('page', 1)
    suppliers_page = paginator.get_page(page_number)
    
    context = {
        'suppliers': suppliers_page,
        'search': search,
        'total_suppliers': Supplier.objects.filter(is_active=True).count(),
        **get_sidebar_counts(),
    }
    
    return render(request, 'suppliers/supplier_list.html', context)


@login_required
def supplier_create_view(request):
    """إضافة مورد جديد"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بإضافة موردين')
        return redirect('/suppliers/')
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        email = request.POST.get('email', '').strip()
        address = request.POST.get('address', '').strip()
        contact_person = request.POST.get('contact_person', '').strip()
        notes = request.POST.get('notes', '').strip()
        
        if not name:
            messages.error(request, '❌ اسم المورد مطلوب')
            return render(request, 'suppliers/supplier_form.html', {
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        if not phone:
            messages.error(request, '❌ رقم الهاتف مطلوب')
            return render(request, 'suppliers/supplier_form.html', {
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        if Supplier.objects.filter(name=name).exists():
            messages.error(request, '❌ هذا المورد مسجل بالفعل')
            return render(request, 'suppliers/supplier_form.html', {
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        supplier = Supplier(
            name=name,
            phone=phone,
            email=email if email else None,
            address=address,
            contact_person=contact_person,
            notes=notes,
            is_active=True,
        )
        supplier.save()
        
        messages.success(request, f'✅ تم إضافة المورد {supplier.name} بنجاح')
        return redirect('/suppliers/')
    
    return render(request, 'suppliers/supplier_form.html', {
        'is_edit': False,
        **get_sidebar_counts(),
    })


@login_required
def supplier_update_view(request, supplier_id):
    """تعديل بيانات مورد"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بتعديل الموردين')
        return redirect('/suppliers/')
    
    supplier = get_object_or_404(Supplier, id=supplier_id)
    
    if request.method == 'POST':
        supplier.name = request.POST.get('name', '').strip()
        supplier.phone = request.POST.get('phone', '').strip()
        supplier.email = request.POST.get('email', '').strip() or None
        supplier.address = request.POST.get('address', '').strip()
        supplier.contact_person = request.POST.get('contact_person', '').strip()
        supplier.notes = request.POST.get('notes', '').strip()
        
        if not supplier.name:
            messages.error(request, '❌ اسم المورد مطلوب')
            return render(request, 'suppliers/supplier_form.html', {
                'supplier': supplier,
                'is_edit': True,
                **get_sidebar_counts(),
            })
        
        if not supplier.phone:
            messages.error(request, '❌ رقم الهاتف مطلوب')
            return render(request, 'suppliers/supplier_form.html', {
                'supplier': supplier,
                'is_edit': True,
                **get_sidebar_counts(),
            })
        
        supplier.save()
        
        messages.success(request, f'✅ تم تحديث بيانات {supplier.name} بنجاح')
        return redirect('/suppliers/')
    
    return render(request, 'suppliers/supplier_form.html', {
        'supplier': supplier,
        'is_edit': True,
        **get_sidebar_counts(),
    })


@login_required
def supplier_delete_view(request, supplier_id):
    """حذف مورد (تعطيل)"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بحذف الموردين')
        return redirect('/suppliers/')
    
    supplier = get_object_or_404(Supplier, id=supplier_id)
    
    if request.method == 'POST':
        supplier_name = supplier.name
        supplier.is_active = False
        supplier.save()
        messages.success(request, f'✅ تم حذف المورد {supplier_name} بنجاح')
        return redirect('/suppliers/')
    
    return render(request, 'suppliers/supplier_delete.html', {
        'supplier': supplier,
        **get_sidebar_counts(),
    })


@login_required
def supplier_detail_view(request, supplier_id):
    """عرض تفاصيل المورد والمنتجات المرتبطة به"""
    
    supplier = get_object_or_404(Supplier, id=supplier_id)
    products = Product.objects.filter(supplier=supplier, is_active=True)
    
    context = {
        'supplier': supplier,
        'products': products,
        'total_products': products.count(),
        **get_sidebar_counts(),
    }
    
    return render(request, 'suppliers/supplier_detail.html', context)