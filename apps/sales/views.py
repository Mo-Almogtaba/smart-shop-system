"""
واجهات نظام البيع والفواتير (POS)
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum, F
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from decimal import Decimal
import json
import random
import string
from .models import Invoice, InvoiceItem
from apps.products.models import Product
from apps.customers.models import Customer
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
def pos_view(request):
    """واجهة نقطة البيع (POS) الرئيسية"""
    
    products = Product.objects.filter(is_active=True, quantity__gt=0).order_by('name')
    customers = Customer.objects.filter(is_active=True).order_by('name')
    
    current_invoice_id = request.session.get('current_invoice_id')
    current_invoice = None
    invoice_items = []
    
    if current_invoice_id:
        try:
            current_invoice = Invoice.objects.get(id=current_invoice_id)
            invoice_items = current_invoice.items.all()
        except Invoice.DoesNotExist:
            request.session.pop('current_invoice_id', None)
    
    context = {
        'products': products,
        'customers': customers,
        'current_invoice': current_invoice,
        'invoice_items': invoice_items,
        **get_sidebar_counts(),
    }
    
    return render(request, 'sales/pos.html', context)


@login_required
def pos_search_products(request):
    """البحث عن المنتجات عبر AJAX (للـ POS)"""
    
    query = request.GET.get('q', '').strip()
    
    if not query:
        return JsonResponse({'products': []})
    
    products = Product.objects.filter(
        Q(is_active=True) &
        Q(quantity__gt=0) &
        (
            Q(name__icontains=query) |
            Q(imei__icontains=query) |
            Q(serial_number__icontains=query) |
            Q(barcode_text__icontains=query)
        )
    )[:20]
    
    data = []
    for product in products:
        data.append({
            'id': product.id,
            'name': product.name,
            'brand': product.brand.name if product.brand else '',
            'price': float(product.selling_price),
            'wholesale_price': float(product.wholesale_price) if product.wholesale_price else None,
            'quantity': product.quantity,
            'image': product.image.url if product.image else None,
        })
    
    return JsonResponse({'products': data})


# ============================================================
# إضافة إلى السلة (باستخدام JSON)
# ============================================================
@login_required
@require_POST
def pos_add_item(request):
    """إضافة منتج إلى سلة المشتريات"""
    try:
        data = json.loads(request.body)
        product_id = data.get('product_id')
        quantity = int(data.get('quantity', 1))
        
        product = get_object_or_404(Product, id=product_id, is_active=True)
        
        if quantity > product.quantity:
            return JsonResponse({
                'status': 'error',
                'message': f'الكمية المتوفرة: {product.quantity} فقط'
            }, status=400)
        
        # الحصول على الفاتورة الحالية من الجلسة
        current_invoice_id = request.session.get('current_invoice_id')
        invoice = None
        
        if current_invoice_id:
            try:
                invoice = Invoice.objects.get(id=current_invoice_id)
            except Invoice.DoesNotExist:
                request.session.pop('current_invoice_id', None)
        
        if not invoice:
            invoice_number = generate_invoice_number()
            invoice = Invoice.objects.create(
                invoice_number=invoice_number,
                cashier=request.user,
                payment_status='unpaid',
            )
            request.session['current_invoice_id'] = invoice.id
        
        # إضافة المنتج إلى الفاتورة (بسعر التجزئة افتراضياً)
        try:
            item = InvoiceItem.objects.get(invoice=invoice, product=product)
            item.quantity += quantity
            item.total_price = item.quantity * item.unit_price
            item.save()
        except InvoiceItem.DoesNotExist:
            item = InvoiceItem.objects.create(
                invoice=invoice,
                product=product,
                quantity=quantity,
                unit_price=product.selling_price,
                total_price=quantity * product.selling_price,
                use_wholesale=False,
            )
        
        # تحديث إجمالي الفاتورة
        total = invoice.items.aggregate(total=Sum('total_price'))['total'] or 0
        invoice.total_amount = total
        invoice.save()
        
        # خفض الكمية من المخزون
        product.quantity -= quantity
        product.save()
        
        invoice_data = get_invoice_data(invoice)
        
        return JsonResponse({
            'status': 'success',
            'message': f'تم إضافة {product.name} x{quantity}',
            'invoice': invoice_data,
            'item': {
                'id': item.id,
                'product_name': product.name,
                'quantity': item.quantity,
                'unit_price': float(item.unit_price),
                'total_price': float(item.total_price),
                'use_wholesale': item.use_wholesale,
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)


# ============================================================
# حذف من السلة
# ============================================================
@login_required
@require_POST
def pos_remove_item(request, item_id):
    """حذف منتج من سلة المشتريات"""
    try:
        item = get_object_or_404(InvoiceItem, id=item_id)
        invoice = item.invoice
        product = item.product
        
        # إعادة الكمية إلى المخزون
        product.quantity += item.quantity
        product.save()
        
        # حذف البند
        item.delete()
        
        # تحديث إجمالي الفاتورة
        total = invoice.items.aggregate(total=Sum('total_price'))['total'] or 0
        invoice.total_amount = total
        
        # إعادة حساب الخصم إذا كان موجوداً
        if invoice.discount > total:
            invoice.discount = total
        
        invoice.save()
        
        # حذف الفاتورة إذا أصبحت فارغة
        if invoice.items.count() == 0:
            invoice.delete()
            request.session.pop('current_invoice_id', None)
            return JsonResponse({
                'status': 'success',
                'invoice': None,
                'message': 'الفاتورة فارغة'
            })
        
        invoice_data = get_invoice_data(invoice)
        
        return JsonResponse({
            'status': 'success',
            'message': 'تم حذف المنتج من السلة',
            'invoice': invoice_data,
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)


# ============================================================
# تحديث كمية منتج في السلة
# ============================================================
@login_required
@require_POST
def pos_update_item(request, item_id):
    """تحديث كمية منتج في سلة المشتريات"""
    try:
        data = json.loads(request.body)
        quantity = int(data.get('quantity', 1))
        
        if quantity <= 0:
            return pos_remove_item(request, item_id)
        
        item = get_object_or_404(InvoiceItem, id=item_id)
        product = item.product
        
        # حساب الفرق في الكمية
        diff = quantity - item.quantity
        
        if diff > 0 and product.quantity < diff:
            return JsonResponse({
                'status': 'error',
                'message': f'الكمية المتاحة: {product.quantity} فقط'
            }, status=400)
        
        # تحديث المخزون
        product.quantity -= diff
        product.save()
        
        # تحديث البند
        item.quantity = quantity
        item.total_price = quantity * item.unit_price
        item.save()
        
        # تحديث إجمالي الفاتورة
        invoice = item.invoice
        total = invoice.items.aggregate(total=Sum('total_price'))['total'] or 0
        invoice.total_amount = total
        
        # إعادة حساب الخصم إذا كان موجوداً
        if invoice.discount > total:
            invoice.discount = total
        
        invoice.save()
        
        invoice_data = get_invoice_data(invoice)
        
        return JsonResponse({
            'status': 'success',
            'message': 'تم تحديث الكمية',
            'invoice': invoice_data,
            'item': {
                'id': item.id,
                'product_name': product.name,
                'quantity': item.quantity,
                'unit_price': float(item.unit_price),
                'total_price': float(item.total_price),
                'use_wholesale': item.use_wholesale,
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)


# ============================================================
# تطبيق الخصم
# ============================================================
@login_required
@require_POST
def pos_apply_discount(request):
    """تطبيق خصم على الفاتورة"""
    try:
        data = json.loads(request.body)
        discount_type = data.get('discount_type', 'fixed')
        discount_value = float(data.get('discount_value', 0))
        
        if discount_value < 0:
            return JsonResponse({
                'status': 'error',
                'message': 'قيمة الخصم لا يمكن أن تكون سالبة'
            }, status=400)
        
        if discount_type == 'percentage' and discount_value > 100:
            return JsonResponse({
                'status': 'error',
                'message': 'نسبة الخصم لا يمكن أن تتجاوز 100%'
            }, status=400)
        
        current_invoice_id = request.session.get('current_invoice_id')
        
        if not current_invoice_id:
            return JsonResponse({
                'status': 'error',
                'message': 'لا توجد فاتورة حالية'
            }, status=400)
        
        invoice = get_object_or_404(Invoice, id=current_invoice_id)
        
        # تحويل Decimal إلى float
        total_amount = float(invoice.total_amount)
        
        # حساب قيمة الخصم
        if discount_type == 'percentage':
            discount = (discount_value / 100) * total_amount
        else:
            discount = discount_value
        
        # التأكد من أن الخصم لا يتجاوز المبلغ الإجمالي
        if discount > total_amount:
            discount = total_amount
        
        # تحديث الفاتورة
        invoice.discount = discount
        invoice.discount_type = discount_type
        invoice.save()
        
        invoice_data = get_invoice_data(invoice)
        
        return JsonResponse({
            'status': 'success',
            'message': f'تم تطبيق خصم {discount:.2f} ج.س',
            'invoice': invoice_data,
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)


# ============================================================
# إتمام البيع - مع دعم الدفع الجزئي
# ============================================================
@login_required
@require_POST
def pos_checkout(request):
    """إتمام عملية البيع - مع دعم الدفع الجزئي"""
    try:
        data = json.loads(request.body)
        customer_name = data.get('customer_name', '').strip()
        customer_phone = data.get('customer_phone', '').strip()
        payment_method = data.get('payment_method', 'cash')
        paid_amount = float(data.get('paid_amount', 0))
        notes = data.get('notes', '').strip()
        
        current_invoice_id = request.session.get('current_invoice_id')
        
        if not current_invoice_id:
            return JsonResponse({
                'status': 'error',
                'message': 'لا توجد فاتورة حالية'
            }, status=400)
        
        invoice = get_object_or_404(Invoice, id=current_invoice_id)
        
        if invoice.items.count() == 0:
            return JsonResponse({
                'status': 'error',
                'message': 'الفاتورة فارغة'
            }, status=400)
        
        # تحويل Decimal إلى float
        total_amount = float(invoice.total_amount)
        discount = float(invoice.discount)
        total_after_discount = total_amount - discount
        
        # البحث عن عميل أو إنشاؤه
        customer = None
        if customer_phone:
            try:
                customer = Customer.objects.get(phone=customer_phone)
            except Customer.DoesNotExist:
                customer = Customer.objects.create(
                    name=customer_name or 'عميل',
                    phone=customer_phone,
                    is_active=True
                )
        elif customer_name:
            try:
                customer = Customer.objects.filter(name=customer_name).first()
            except:
                pass
        
        if customer:
            invoice.customer = customer
        
        # حساب المبلغ المتبقي
        remaining = total_after_discount - paid_amount
        if remaining < 0:
            remaining = 0
        
        invoice.paid_amount = paid_amount
        invoice.remaining_amount = remaining
        invoice.payment_method = payment_method
        invoice.notes = notes
        
        if remaining <= 0:
            invoice.payment_status = 'paid'
        elif paid_amount > 0:
            invoice.payment_status = 'partial'
        else:
            invoice.payment_status = 'unpaid'
        
        invoice.save()
        
        # تنظيف الجلسة
        request.session.pop('current_invoice_id', None)
        
        # إعداد بيانات الفاتورة
        invoice_data = get_invoice_data(invoice)
        
        return JsonResponse({
            'status': 'success',
            'message': '✅ تم إتمام البيع بنجاح',
            'invoice': invoice_data,
            'invoice_id': invoice.id,
            'invoice_number': invoice.invoice_number,
            'redirect_url': f'/sales/invoice/{invoice.id}/'
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)


# ============================================================
# إلغاء الفاتورة
# ============================================================
@login_required
@require_POST
def pos_cancel_invoice(request):
    """إلغاء الفاتورة الحالية (ترجع الكميات للمخزون)"""
    try:
        current_invoice_id = request.session.get('current_invoice_id')
        
        if not current_invoice_id:
            return JsonResponse({
                'status': 'error',
                'message': 'لا توجد فاتورة حالية'
            }, status=400)
        
        invoice = get_object_or_404(Invoice, id=current_invoice_id)
        
        # إرجاع الكميات إلى المخزون
        for item in invoice.items.all():
            product = item.product
            product.quantity += item.quantity
            product.save()
        
        # حذف الفاتورة
        invoice.delete()
        request.session.pop('current_invoice_id', None)
        
        return JsonResponse({
            'status': 'success',
            'message': '✅ تم إلغاء الفاتورة'
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)


# ============================================================
# إكمال الدفع لفاتورة غير مدفوعة
# ============================================================
@login_required
@require_POST
def complete_payment(request, invoice_id):
    """
    إكمال الدفع لفاتورة غير مدفوعة أو مدفوعة جزئياً
    """
    try:
        data = json.loads(request.body)
        amount = float(data.get('amount', 0))
        
        if amount <= 0:
            return JsonResponse({
                'status': 'error',
                'message': 'المبلغ يجب أن يكون أكبر من صفر'
            }, status=400)
        
        invoice = get_object_or_404(Invoice, id=invoice_id)
        
        # تحويل المبلغ إلى Decimal للمطابقة مع نوع الحقل
        amount_decimal = Decimal(str(amount))
        
        # حساب المبلغ المتبقي
        remaining = invoice.remaining_amount
        
        if amount_decimal > remaining:
            return JsonResponse({
                'status': 'error',
                'message': f'المبلغ المدفوع ({amount}) أكبر من المتبقي ({remaining})'
            }, status=400)
        
        # تحديث المبالغ باستخدام Decimal
        invoice.paid_amount += amount_decimal
        invoice.remaining_amount = remaining - amount_decimal
        
        if invoice.remaining_amount <= 0:
            invoice.payment_status = 'paid'
            invoice.remaining_amount = Decimal('0.00')
        else:
            invoice.payment_status = 'partial'
        
        invoice.save()
        
        return JsonResponse({
            'status': 'success',
            'message': f'✅ تم دفع {amount:.2f} ج.س بنجاح. المتبقي: {invoice.remaining_amount:.2f} ج.س'
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=400)


@login_required
def invoice_detail_view(request, invoice_id):
    """عرض تفاصيل الفاتورة"""
    
    invoice = get_object_or_404(Invoice, id=invoice_id)
    items = invoice.items.all()
    
    # حساب الإجمالي النهائي
    net_total = float(invoice.total_amount) - float(invoice.discount)
    if net_total < 0:
        net_total = 0
    
    context = {
        'invoice': invoice,
        'items': items,
        'net_total': net_total,
        **get_sidebar_counts(),
    }
    
    return render(request, 'sales/invoice_detail.html', context)


@login_required
def invoice_list_view(request):
    """عرض قائمة الفواتير"""
    
    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '')
    
    invoices = Invoice.objects.all().order_by('-created_at')
    
    if search:
        invoices = invoices.filter(
            Q(invoice_number__icontains=search) |
            Q(customer__name__icontains=search) |
            Q(customer__phone__icontains=search)
        )
    
    if status:
        invoices = invoices.filter(payment_status=status)
    
    context = {
        'invoices': invoices[:50],
        'search': search,
        'status': status,
        'total_invoices': invoices.count(),
        **get_sidebar_counts(),
    }
    
    return render(request, 'sales/invoice_list.html', context)


# ============================================================
# طباعة وتصدير الفواتير
# ============================================================

from django.template.loader import get_template
from io import BytesIO
from reportlab.lib.pagesizes import A5
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm


@login_required
def invoice_print_view(request, invoice_id):
    """
    عرض الفاتورة للطباعة (نسخة مبسطة)
    """
    invoice = get_object_or_404(Invoice, id=invoice_id)
    items = invoice.items.all()
    
    net_total = float(invoice.total_amount) - float(invoice.discount)
    if net_total < 0:
        net_total = 0
    
    context = {
        'invoice': invoice,
        'items': items,
        'net_total': net_total,
    }
    
    return render(request, 'sales/invoice_print.html', context)


@login_required
def invoice_pdf_view(request, invoice_id):
    """
    تصدير الفاتورة كملف PDF
    """
    invoice = get_object_or_404(Invoice, id=invoice_id)
    items = invoice.items.all()
    
    net_total = float(invoice.total_amount) - float(invoice.discount)
    if net_total < 0:
        net_total = 0
    
    # إنشاء استجابة PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="فاتورة_{invoice.invoice_number}.pdf"'
    
    # إنشاء مستند PDF
    doc = SimpleDocTemplate(response, pagesize=A5, rightMargin=1*cm, leftMargin=1*cm, topMargin=1*cm, bottomMargin=1*cm)
    
    # إعداد الأنماط
    styles = getSampleStyleSheet()
    title_style = styles['Title']
    title_style.alignment = 1
    
    # المحتوى
    elements = []
    
    # العنوان
    elements.append(Paragraph("🏪 نظام إدارة المحلات", title_style))
    elements.append(Spacer(1, 0.3*cm))
    elements.append(Paragraph(f"فاتورة #{invoice.invoice_number}", styles['Heading2']))
    elements.append(Spacer(1, 0.5*cm))
    
    # معلومات الفاتورة
    info_data = [
        ['العميل:', invoice.customer.name if invoice.customer else 'عميل عادي'],
        ['الهاتف:', invoice.customer.phone if invoice.customer else '-'],
        ['التاريخ:', invoice.created_at.strftime('%Y-%m-%d %H:%M')],
        ['الكاشير:', invoice.cashier.get_full_name() or invoice.cashier.username],
        ['طريقة الدفع:', invoice.get_payment_method_display()],
        ['حالة الدفع:', invoice.get_payment_status_display()],
    ]
    
    info_table = Table(info_data, colWidths=[3*cm, 5*cm])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 0.5*cm))
    
    # جدول المنتجات
    table_data = [
        ['#', 'المنتج', 'الكمية', 'سعر الوحدة', 'الإجمالي']
    ]
    
    for i, item in enumerate(items, 1):
        table_data.append([
            str(i),
            item.product.name,
            str(item.quantity),
            f"{item.unit_price:.0f} ج.س",
            f"{item.total_price:.0f} ج.س"
        ])
    
    # إضافة الإجماليات
    table_data.append(['', '', '', 'المجموع:', f"{invoice.total_amount:.0f} ج.س"])
    if invoice.discount > 0:
        table_data.append(['', '', '', 'الخصم:', f"-{invoice.discount:.0f} ج.س"])
    table_data.append(['', '', '', 'الإجمالي النهائي:', f"{net_total:.0f} ج.س"])
    
    product_table = Table(table_data, colWidths=[0.8*cm, 4*cm, 1.5*cm, 2.5*cm, 2.5*cm])
    product_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('GRID', (0, 0), (-1, -2), 0.5, colors.grey),
        ('BACKGROUND', (0, -3), (-1, -1), colors.lightgrey),
        ('FONTNAME', (0, -3), (-1, -1), 'Helvetica-Bold'),
    ]))
    elements.append(product_table)
    
    # رسالة شكر
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph("شكراً لثقتكم بنا", styles['Normal']))
    
    # بناء المستند
    doc.build(elements)
    
    return response


@login_required
def invoice_excel_view(request, invoice_id):
    """
    تصدير الفاتورة كملف Excel
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    
    invoice = get_object_or_404(Invoice, id=invoice_id)
    items = invoice.items.all()
    
    net_total = float(invoice.total_amount) - float(invoice.discount)
    if net_total < 0:
        net_total = 0
    
    # إنشاء ملف Excel
    wb = Workbook()
    ws = wb.active
    ws.title = "الفاتورة"
    
    # الأنماط
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    
    # عنوان الفاتورة
    ws.merge_cells('A1:E1')
    ws['A1'] = f"فاتورة #{invoice.invoice_number}"
    ws['A1'].font = Font(bold=True, size=16)
    ws['A1'].alignment = Alignment(horizontal="center")
    
    # معلومات الفاتورة
    row = 3
    info = [
        ('العميل', invoice.customer.name if invoice.customer else 'عميل عادي'),
        ('الهاتف', invoice.customer.phone if invoice.customer else '-'),
        ('التاريخ', invoice.created_at.strftime('%Y-%m-%d %H:%M')),
        ('الكاشير', invoice.cashier.get_full_name() or invoice.cashier.username),
        ('طريقة الدفع', invoice.get_payment_method_display()),
        ('حالة الدفع', invoice.get_payment_status_display()),
    ]
    
    for label, value in info:
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        ws.cell(row=row, column=2, value=value)
        row += 1
    
    row += 1
    
    # جدول المنتجات
    headers = ['#', 'المنتج', 'الكمية', 'سعر الوحدة', 'الإجمالي']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
    
    row += 1
    
    # بيانات المنتجات
    for i, item in enumerate(items, 1):
        ws.cell(row=row, column=1, value=i)
        ws.cell(row=row, column=2, value=item.product.name)
        ws.cell(row=row, column=3, value=item.quantity)
        ws.cell(row=row, column=4, value=float(item.unit_price))
        ws.cell(row=row, column=5, value=float(item.total_price))
        row += 1
    
    # الإجماليات
    row += 1
    ws.cell(row=row, column=4, value="المجموع:").font = Font(bold=True)
    ws.cell(row=row, column=5, value=float(invoice.total_amount))
    row += 1
    
    if invoice.discount > 0:
        ws.cell(row=row, column=4, value="الخصم:").font = Font(bold=True)
        ws.cell(row=row, column=5, value=float(invoice.discount))
        row += 1
    
    ws.cell(row=row, column=4, value="الإجمالي النهائي:").font = Font(bold=True, color="22c55e")
    ws.cell(row=row, column=5, value=float(net_total))
    
    # ضبط عرض الأعمدة
    for col in range(1, 6):
        ws.column_dimensions[chr(64 + col)].width = 20
    
    # إنشاء استجابة HTTP
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="فاتورة_{invoice.invoice_number}.xlsx"'
    
    wb.save(response)
    return response


@login_required
def invoice_whatsapp_view(request, invoice_id):
    """
    إرسال الفاتورة عبر واتساب
    """
    from urllib.parse import quote
    
    invoice = get_object_or_404(Invoice, id=invoice_id)
    items = invoice.items.all()
    
    net_total = float(invoice.total_amount) - float(invoice.discount)
    if net_total < 0:
        net_total = 0
    
    # بناء نص الفاتورة
    items_text = ""
    for i, item in enumerate(items, 1):
        items_text += f"{i}. {item.product.name} × {item.quantity} = {item.total_price:.0f} ج.س\n"
    
    phone = invoice.customer.phone if invoice.customer and invoice.customer.phone else ''
    
    message = f"""🛍️ *فاتورة شراء - نظام إدارة المحلات*

📋 *رقم الفاتورة:* #{invoice.invoice_number}
📅 *التاريخ:* {invoice.created_at.strftime('%Y-%m-%d %H:%M')}

📦 *الأصناف:*
{items_text}

💰 *المجموع:* {invoice.total_amount:.0f} ج.س
{'📉 *الخصم:* ' + str(invoice.discount) + ' ج.س' if invoice.discount > 0 else ''}
✅ *الإجمالي النهائي:* {net_total:.0f} ج.س
💳 *طريقة الدفع:* {invoice.get_payment_method_display()}
👤 *الكاشير:* {invoice.cashier.get_full_name() or invoice.cashier.username}

شكراً لثقتكم بنا 🌟
"""
    
    encoded_message = quote(message)
    
    if phone:
        phone = phone.replace('0', '249', 1) if phone.startswith('0') else phone
        whatsapp_url = f"https://wa.me/{phone}?text={encoded_message}"
    else:
        whatsapp_url = f"https://wa.me/?text={encoded_message}"
    
    return redirect(whatsapp_url)


@login_required
def invoice_share_view(request, invoice_id):
    """
    عرض صفحة لمشاركة الفاتورة (نص قابل للنسخ)
    """
    invoice = get_object_or_404(Invoice, id=invoice_id)
    items = invoice.items.all()
    
    net_total = float(invoice.total_amount) - float(invoice.discount)
    if net_total < 0:
        net_total = 0
    
    context = {
        'invoice': invoice,
        'items': items,
        'net_total': net_total,
    }
    
    return render(request, 'sales/invoice_share.html', context)


# ============================================================
# دوال مساعدة
# ============================================================

def generate_invoice_number():
    """توليد رقم فاتورة فريد"""
    prefix = 'INV'
    date_part = timezone.now().strftime('%Y%m%d')
    random_part = ''.join(random.choices(string.digits, k=4))
    return f"{prefix}-{date_part}-{random_part}"


def get_invoice_data(invoice):
    """استخراج بيانات الفاتورة كـ JSON"""
    items = []
    for item in invoice.items.all():
        items.append({
            'id': item.id,
            'product_name': item.product.name,
            'quantity': item.quantity,
            'unit_price': float(item.unit_price),
            'total_price': float(item.total_price),
            'use_wholesale': item.use_wholesale,
        })
    
    # تحويل Decimal إلى float
    total = float(invoice.total_amount)
    discount = float(invoice.discount)
    net_total = total - discount
    if net_total < 0:
        net_total = 0
    
    return {
        'id': invoice.id,
        'number': invoice.invoice_number,
        'total': total,
        'discount': discount,
        'net_total': net_total,
        'paid': float(invoice.paid_amount),
        'remaining': float(invoice.remaining_amount),
        'payment_status': invoice.payment_status,
        'items': items,
        'customer': invoice.customer.name if invoice.customer else None,
        'cashier': invoice.cashier.username if invoice.cashier else None,
        'created_at': invoice.created_at.strftime('%Y-%m-%d %H:%M'),
    }
@login_required
def dashboard_profit_chart_data(request):
    """
    API لإرجاع بيانات الأرباح للرسم البياني في لوحة التحكم
    """
    today = timezone.now().date()
    data = []
    
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        start = timezone.datetime.combine(date, timezone.datetime.min.time())
        end = timezone.datetime.combine(date, timezone.datetime.max.time())
        
        invoices = Invoice.objects.filter(
            created_at__gte=start,
            created_at__lte=end,
            payment_status='paid'
        )
        
        daily_revenue = invoices.aggregate(total=Sum('total_amount'))['total'] or 0
        daily_discount = invoices.aggregate(total=Sum('discount'))['total'] or 0
        
        # حساب الأرباح
        daily_profit = 0
        for invoice in invoices:
            for item in invoice.items.all():
                purchase_price = float(item.product.purchase_price)
                selling_price = float(item.unit_price)
                daily_profit += (selling_price - purchase_price) * item.quantity
        
        data.append({
            'date': date.strftime('%Y-%m-%d'),
            'revenue': float(daily_revenue),
            'profit': float(daily_profit),
            'count': invoices.count(),
        })
    
    return JsonResponse({'data': data})