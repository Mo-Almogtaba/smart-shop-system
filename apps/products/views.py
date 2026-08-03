"""
واجهات إدارة المنتجات
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, F
from django.core.paginator import Paginator
from .models import Product, Category, Brand, PurchaseHistory
from apps.suppliers.models import Supplier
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
def product_list_view(request):
    """عرض قائمة المنتجات مع البحث والتصفية"""
    
    search = request.GET.get('search', '').strip()
    category_id = request.GET.get('category', '')
    brand_id = request.GET.get('brand', '')
    low_stock = request.GET.get('low_stock', '')
    
    products = Product.objects.filter(is_active=True)
    
    if search:
        products = products.filter(
            Q(name__icontains=search) |
            Q(imei__icontains=search) |
            Q(serial_number__icontains=search) |
            Q(barcode_text__icontains=search)
        )
    
    if category_id:
        products = products.filter(category_id=category_id)
    
    if brand_id:
        products = products.filter(brand_id=brand_id)
    
    if low_stock:
        products = products.filter(quantity__lte=F('min_quantity'))
    
    products = products.order_by('-created_at')
    
    paginator = Paginator(products, 20)
    page_number = request.GET.get('page', 1)
    products_page = paginator.get_page(page_number)
    
    categories = Category.objects.filter(is_active=True)
    brands = Brand.objects.filter(is_active=True)
    
    sidebar_counts = get_sidebar_counts()
    
    context = {
        'products': products_page,
        'categories': categories,
        'brands': brands,
        'search': search,
        'category_id': category_id,
        'brand_id': brand_id,
        'low_stock': low_stock,
        'total_products': products.count(),
        **sidebar_counts,
    }
    
    return render(request, 'products/product_list.html', context)


@login_required
def product_create_view(request):
    """إضافة منتج جديد"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بإضافة منتجات')
        return redirect('/products/')
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        brand_id = request.POST.get('brand', '')
        category_id = request.POST.get('category', '')
        model = request.POST.get('model', '').strip()
        description = request.POST.get('description', '').strip()
        imei = request.POST.get('imei', '').strip()
        serial_number = request.POST.get('serial_number', '').strip()
        purchase_price = request.POST.get('purchase_price', 0)
        selling_price = request.POST.get('selling_price', 0)
        wholesale_price = request.POST.get('wholesale_price', 0)
        quantity = request.POST.get('quantity', 0)
        min_quantity = request.POST.get('min_quantity', 5)
        supplier_id = request.POST.get('supplier', '')
        barcode_text = request.POST.get('barcode_text', '').strip()
        
        if not name:
            messages.error(request, '❌ اسم المنتج مطلوب')
            return render(request, 'products/product_form.html', {
                'categories': Category.objects.filter(is_active=True),
                'brands': Brand.objects.filter(is_active=True),
                'suppliers': Supplier.objects.filter(is_active=True),
                'is_edit': False,
                **get_sidebar_counts(),
            })
        
        product = Product(
            name=name,
            model=model,
            description=description,
            imei=imei if imei else None,
            serial_number=serial_number if serial_number else None,
            purchase_price=purchase_price or 0,
            selling_price=selling_price or 0,
            wholesale_price=wholesale_price or 0,
            quantity=quantity or 0,
            min_quantity=min_quantity or 5,
            is_active=True,
        )
        
        if brand_id:
            product.brand_id = brand_id
        if category_id:
            product.category_id = category_id
        if supplier_id:
            product.supplier_id = supplier_id
        
        # توليد باركود إذا لم يتم إدخاله
        if barcode_text:
            product.barcode_text = barcode_text
        else:
            product.barcode_text = ''.join(random.choices(
                string.ascii_uppercase + string.digits, k=12
            ))
        # ✅ معالجة الصورة المرفوعة
        if request.FILES.get('image'):
            product.image = request.FILES['image']

        if brand_id:
            product.brand_id = brand_id
        if category_id:
            product.category_id = category_id
        if supplier_id:
            product.supplier_id = supplier_id

        if not product.barcode_text:
            product.barcode_text = ''.join(random.choices(
                string.ascii_uppercase + string.digits, k=12
            ))

        
        product.save()
        
        messages.success(request, f'✅ تم إضافة المنتج {product.name} بنجاح')
        return redirect('/products/')
    
    context = {
        'categories': Category.objects.filter(is_active=True),
        'brands': Brand.objects.filter(is_active=True),
        'suppliers': Supplier.objects.filter(is_active=True),
        'is_edit': False,
        **get_sidebar_counts(),
    }
    
    return render(request, 'products/product_form.html', context)


@login_required
def product_update_view(request, product_id):
    """تعديل منتج موجود"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بتعديل المنتجات')
        return redirect('/products/')
    
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        product.name = request.POST.get('name', '').strip()
        product.model = request.POST.get('model', '').strip()
        product.description = request.POST.get('description', '').strip()
        product.imei = request.POST.get('imei', '').strip() or None
        product.serial_number = request.POST.get('serial_number', '').strip() or None
        product.purchase_price = request.POST.get('purchase_price', 0) or 0
        product.selling_price = request.POST.get('selling_price', 0) or 0
        product.wholesale_price = request.POST.get('wholesale_price', 0) or 0
        product.quantity = request.POST.get('quantity', 0) or 0
        product.min_quantity = request.POST.get('min_quantity', 5) or 5
        product.barcode_text = request.POST.get('barcode_text', '').strip() or None
        
        product.brand_id = request.POST.get('brand', '') or None
        product.category_id = request.POST.get('category', '') or None
        product.supplier_id = request.POST.get('supplier', '') or None
        
        if not product.name:
            messages.error(request, '❌ اسم المنتج مطلوب')
            return render(request, 'products/product_form.html', {
                'product': product,
                'categories': Category.objects.filter(is_active=True),
                'brands': Brand.objects.filter(is_active=True),
                'suppliers': Supplier.objects.filter(is_active=True),
                'is_edit': True,
                **get_sidebar_counts(),
                    })
        # ✅ معالجة الصورة المرفوعة (تحديث)
        if request.FILES.get('image'):
            product.image = request.FILES['image']
        product.save()
        
        messages.success(request, f'✅ تم تحديث المنتج {product.name} بنجاح')
        return redirect('/products/')
    
    context = {
        'product': product,
        'categories': Category.objects.filter(is_active=True),
        'brands': Brand.objects.filter(is_active=True),
        'suppliers': Supplier.objects.filter(is_active=True),
        'is_edit': True,
        **get_sidebar_counts(),
    }
    
    return render(request, 'products/product_form.html', context)


@login_required
def product_delete_view(request, product_id):
    """حذف منتج (تعطيل)"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بحذف المنتجات')
        return redirect('/products/')
    
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        product_name = product.name
        product.is_active = False
        product.save()
        messages.success(request, f'✅ تم حذف المنتج {product_name} بنجاح')
        return redirect('/products/')
    
    return render(request, 'products/product_delete.html', {
        'product': product,
        **get_sidebar_counts(),
    })


@login_required
def product_stock_update_view(request, product_id):
    """تحديث المخزون (إضافة كمية جديدة مع تسجيل المورد والسعر)"""
    
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بتحديث المخزون')
        return redirect('/products/')
    
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        new_quantity = int(request.POST.get('new_quantity', 0))
        supplier_id = request.POST.get('supplier', '')
        purchase_price = request.POST.get('purchase_price', 0)
        notes = request.POST.get('notes', '').strip()
        
        if new_quantity <= 0:
            messages.error(request, '❌ الكمية يجب أن تكون أكبر من صفر')
            return render(request, 'products/product_stock.html', {
                'product': product,
                'suppliers': Supplier.objects.filter(is_active=True),
                **get_sidebar_counts(),
            })
        
        # تحديث كمية المنتج
        product.quantity += new_quantity
        
        # إذا تم إدخال سعر شراء جديد، تحديث سعر الشراء في المنتج
        if purchase_price and float(purchase_price) > 0:
            product.purchase_price = float(purchase_price)
        
        product.save()
        
        # تسجيل سجل الشراء
        supplier = None
        if supplier_id:
            try:
                supplier = Supplier.objects.get(id=supplier_id)
            except Supplier.DoesNotExist:
                pass
        
        purchase_price_value = float(purchase_price) if purchase_price else float(product.purchase_price)
        total_price = purchase_price_value * new_quantity
        
        PurchaseHistory.objects.create(
            product=product,
            supplier=supplier,
            quantity=new_quantity,
            purchase_price=purchase_price_value,
            total_price=total_price,
            notes=notes,
            created_by=request.user
        )
        
        messages.success(request, f'✅ تم إضافة {new_quantity} قطعة إلى مخزون {product.name}')
        return redirect('/products/')
    
    context = {
        'product': product,
        'suppliers': Supplier.objects.filter(is_active=True),
        **get_sidebar_counts(),
    }
    
    return render(request, 'products/product_stock.html', context)