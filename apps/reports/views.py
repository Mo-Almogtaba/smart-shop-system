"""
واجهات التقارير ولوحة التحكم
"""

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, F
from django.db.models.functions import TruncDate
from django.utils import timezone
from datetime import timedelta, datetime
from django.contrib.auth import get_user_model
from apps.products.models import Product
from apps.customers.models import Customer
from apps.sales.models import Invoice
from apps.maintenance.models import Maintenance
from apps.license.models import License
from apps.suppliers.models import Supplier
from django.http import JsonResponse

User = get_user_model()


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
def dashboard_view(request):
    """
    لوحة التحكم الرئيسية
    تعرض إحصائيات سريعة للمستخدم
    """
    
    # ============================================================
    # الإحصائيات الأساسية
    # ============================================================
    
    total_products = Product.objects.filter(is_active=True).count()
    
    low_stock_products = Product.objects.filter(
        is_active=True,
        quantity__lte=F('min_quantity')
    ).count()
    
    total_customers = Customer.objects.filter(is_active=True).count()
    
    today = timezone.now().date()
    today_invoices = Invoice.objects.filter(created_at__date=today).count()
    
    # مبيعات اليوم
    today_sales = Invoice.objects.filter(
        created_at__date=today,
        payment_status='paid'
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    today_sales = float(today_sales)
    if today_sales > 10000000:
        today_sales = 0
    
    maintenance_in_progress = Maintenance.objects.filter(
        status__in=['pending', 'repairing', 'waiting_parts']
    ).count()
    
    recent_invoices = Invoice.objects.all().order_by('-created_at')[:5]
    
    low_stock_list = Product.objects.filter(
        is_active=True,
        quantity__lte=F('min_quantity')
    ).order_by('quantity')[:5]
    
    # ============================================================
    # ✅ بيانات الرسم البياني للأرباح (نفس طريقة صفحة الأرباح)
    # ============================================================
    profit_chart_data = []
    today = timezone.now().date()
    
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
        
        # حساب الأرباح
        daily_profit = 0
        for invoice in invoices:
            for item in invoice.items.all():
                try:
                    purchase_price = float(item.product.purchase_price)
                    selling_price = float(item.unit_price)
                    daily_profit += (selling_price - purchase_price) * item.quantity
                except:
                    pass
        
        profit_chart_data.append({
            'date': date.strftime('%Y-%m-%d'),
            'revenue': float(daily_revenue),
            'profit': float(daily_profit),
        })
    
    # ============================================================
    # مبيعات آخر 7 أيام
    # ============================================================
    last_7_days = []
    today = timezone.now().date()
    
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        start_of_day = timezone.datetime.combine(date, timezone.datetime.min.time())
        end_of_day = timezone.datetime.combine(date, timezone.datetime.max.time())
        
        daily_total = Invoice.objects.filter(
            created_at__gte=start_of_day,
            created_at__lte=end_of_day,
            payment_status='paid'
        ).aggregate(total=Sum('total_amount'))['total'] or 0
        
        daily_total = float(daily_total)
        if daily_total > 10000000:
            daily_total = 0
        
        last_7_days.append({
            'date': date.strftime('%Y-%m-%d'),
            'total': daily_total
        })
    
    # ============================================================
    # للقائمة الجانبية
    # ============================================================
    sidebar_counts = get_sidebar_counts()
    
    context = {
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'total_customers': total_customers,
        'today_invoices': today_invoices,
        'today_sales': today_sales,
        'maintenance_in_progress': maintenance_in_progress,
        'recent_invoices': recent_invoices,
        'low_stock_list': low_stock_list,
        'last_7_days': last_7_days,
        'profit_chart_data': profit_chart_data,
        **sidebar_counts,
    }
    
    return render(request, 'reports/dashboard.html', context)


@login_required
def admin_panel_view(request):
    """
    لوحة إدارة مخصصة (للمدير فقط)
    """
    
    # التحقق من صلاحية المدير
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('/dashboard/')
    
    # إحصائيات سريعة
    total_users = User.objects.count()
    total_products = Product.objects.filter(is_active=True).count()
    total_customers = Customer.objects.filter(is_active=True).count()
    total_suppliers = Supplier.objects.filter(is_active=True).count()
    total_invoices = Invoice.objects.count()
    total_maintenance = Maintenance.objects.count()
    total_licenses = License.objects.count()
    
    # التراخيص النشطة
    active_licenses = License.objects.filter(is_active=True).count()
    
    # آخر 5 فواتير
    recent_invoices = Invoice.objects.all().order_by('-created_at')[:5]
    
    # للقائمة الجانبية
    sidebar_counts = get_sidebar_counts()
    
    context = {
        'total_users': total_users,
        'total_products': total_products,
        'total_customers': total_customers,
        'total_suppliers': total_suppliers,
        'total_invoices': total_invoices,
        'total_maintenance': total_maintenance,
        'total_licenses': total_licenses,
        'active_licenses': active_licenses,
        'recent_invoices': recent_invoices,
        **sidebar_counts,
    }
    
    return render(request, 'reports/admin_panel.html', context)


# ============================================================
# ✅ الأرباح - يومي، أسبوعي، شهري، سنوي
# ============================================================

@login_required
def profit_view(request):
    """
    صفحة عرض الأرباح مع خيارات التصفية
    """
    
    # الحصول على معامل التصفية من الرابط
    period = request.GET.get('period', 'daily')
    
    # حساب التواريخ
    today = timezone.now().date()
    
    if period == 'daily':
        start_date = today
        label = 'اليوم'
    elif period == 'weekly':
        start_date = today - timedelta(days=7)
        label = 'الأسبوع'
    elif period == 'monthly':
        start_date = today - timedelta(days=30)
        label = 'الشهر'
    elif period == 'yearly':
        start_date = today - timedelta(days=365)
        label = 'السنة'
    else:
        start_date = today
        label = 'اليوم'
    
    # جلب الفواتير المدفوعة في الفترة
    invoices = Invoice.objects.filter(
        created_at__date__gte=start_date,
        payment_status='paid'
    )
    
    # حساب الإحصائيات
    total_invoices = invoices.count()
    total_revenue = invoices.aggregate(total=Sum('total_amount'))['total'] or 0
    total_discount = invoices.aggregate(total=Sum('discount'))['total'] or 0
    total_net = float(total_revenue) - float(total_discount)
    
    # حساب الأرباح (هامش الربح لكل فاتورة)
    total_profit = 0
    profit_details = []
    
    for invoice in invoices:
        invoice_profit = 0
        for item in invoice.items.all():
            # الربح = (سعر البيع - سعر الشراء) × الكمية
            purchase_price = float(item.product.purchase_price)
            selling_price = float(item.unit_price)
            profit_per_item = selling_price - purchase_price
            invoice_profit += profit_per_item * item.quantity
        
        total_profit += invoice_profit
        profit_details.append({
            'invoice': invoice,
            'profit': invoice_profit,
            'items_count': invoice.items.count(),
        })
    
    # جلب الفواتير للعرض في الجدول
    recent_invoices = invoices.order_by('-created_at')[:20]
    
    # توزيع طرق الدفع
    payment_methods = invoices.values('payment_method').annotate(
        count=Count('id'),
        total=Sum('total_amount')
    )
    
    context = {
        'period': period,
        'label': label,
        'total_invoices': total_invoices,
        'total_revenue': float(total_revenue),
        'total_discount': float(total_discount),
        'total_net': total_net,
        'total_profit': total_profit,
        'profit_margin': (total_profit / total_net * 100) if total_net > 0 else 0,
        'profit_details': profit_details[:10],
        'recent_invoices': recent_invoices,
        'payment_methods': payment_methods,
        **get_sidebar_counts(),
    }
    
    return render(request, 'reports/profit.html', context)


@login_required
def profit_chart_data(request):
    """
    API لإرجاع بيانات الأرباح للرسم البياني
    """
    period = request.GET.get('period', 'daily')
    
    today = timezone.now().date()
    data = []
    
    if period == 'daily':
        days = 7
        for i in range(days - 1, -1, -1):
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
    
    elif period == 'weekly':
        weeks = 4
        for i in range(weeks - 1, -1, -1):
            end_date = today - timedelta(days=i * 7)
            start_date = end_date - timedelta(days=6)
            
            invoices = Invoice.objects.filter(
                created_at__date__gte=start_date,
                created_at__date__lte=end_date,
                payment_status='paid'
            )
            
            weekly_revenue = invoices.aggregate(total=Sum('total_amount'))['total'] or 0
            weekly_discount = invoices.aggregate(total=Sum('discount'))['total'] or 0
            
            weekly_profit = 0
            for invoice in invoices:
                for item in invoice.items.all():
                    purchase_price = float(item.product.purchase_price)
                    selling_price = float(item.unit_price)
                    weekly_profit += (selling_price - purchase_price) * item.quantity
            
            data.append({
                'date': f'{start_date.strftime("%d/%m")} - {end_date.strftime("%d/%m")}',
                'revenue': float(weekly_revenue),
                'profit': float(weekly_profit),
                'count': invoices.count(),
            })
    
    elif period == 'monthly':
        months = 6
        for i in range(months - 1, -1, -1):
            date = today - timedelta(days=i * 30)
            month_start = date.replace(day=1)
            if date.month == 12:
                month_end = date.replace(year=date.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                month_end = date.replace(month=date.month + 1, day=1) - timedelta(days=1)
            
            invoices = Invoice.objects.filter(
                created_at__date__gte=month_start,
                created_at__date__lte=month_end,
                payment_status='paid'
            )
            
            monthly_revenue = invoices.aggregate(total=Sum('total_amount'))['total'] or 0
            monthly_discount = invoices.aggregate(total=Sum('discount'))['total'] or 0
            
            monthly_profit = 0
            for invoice in invoices:
                for item in invoice.items.all():
                    purchase_price = float(item.product.purchase_price)
                    selling_price = float(item.unit_price)
                    monthly_profit += (selling_price - purchase_price) * item.quantity
            
            data.append({
                'date': month_start.strftime('%m/%Y'),
                'revenue': float(monthly_revenue),
                'profit': float(monthly_profit),
                'count': invoices.count(),
            })
    
    elif period == 'yearly':
        years = 5
        current_year = today.year
        for i in range(years - 1, -1, -1):
            year = current_year - i
            year_start = datetime.date(year, 1, 1)
            year_end = datetime.date(year, 12, 31)
            
            invoices = Invoice.objects.filter(
                created_at__date__gte=year_start,
                created_at__date__lte=year_end,
                payment_status='paid'
            )
            
            yearly_revenue = invoices.aggregate(total=Sum('total_amount'))['total'] or 0
            yearly_discount = invoices.aggregate(total=Sum('discount'))['total'] or 0
            
            yearly_profit = 0
            for invoice in invoices:
                for item in invoice.items.all():
                    purchase_price = float(item.product.purchase_price)
                    selling_price = float(item.unit_price)
                    yearly_profit += (selling_price - purchase_price) * item.quantity
            
            data.append({
                'date': str(year),
                'revenue': float(yearly_revenue),
                'profit': float(yearly_profit),
                'count': invoices.count(),
            })
    
    return JsonResponse({'data': data})