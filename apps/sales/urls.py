"""
روابط نظام البيع والفواتير
"""

from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    # نقطة البيع (POS)
    path('pos/', views.pos_view, name='pos'),
    path('pos/search/', views.pos_search_products, name='pos_search'),
    path('pos/add/', views.pos_add_item, name='pos_add'),
    path('pos/remove/<int:item_id>/', views.pos_remove_item, name='pos_remove'),
    path('pos/update/<int:item_id>/', views.pos_update_item, name='pos_update'),
    path('pos/discount/', views.pos_apply_discount, name='pos_discount'),
    path('pos/checkout/', views.pos_checkout, name='pos_checkout'),
    path('pos/cancel/', views.pos_cancel_invoice, name='pos_cancel'),
    
    # الفواتير
    path('sales/invoices/', views.invoice_list_view, name='invoice_list'),
    path('sales/invoice/<int:invoice_id>/', views.invoice_detail_view, name='invoice_detail'),
    path('sales/invoice/pay/<int:invoice_id>/', views.complete_payment, name='complete_payment'),
    
    # ✅ طباعة وتصدير الفواتير
    path('sales/invoice/print/<int:invoice_id>/', views.invoice_print_view, name='invoice_print'),
    path('sales/invoice/pdf/<int:invoice_id>/', views.invoice_pdf_view, name='invoice_pdf'),
    path('sales/invoice/excel/<int:invoice_id>/', views.invoice_excel_view, name='invoice_excel'),
    path('sales/invoice/whatsapp/<int:invoice_id>/', views.invoice_whatsapp_view, name='invoice_whatsapp'),
    path('sales/invoice/share/<int:invoice_id>/', views.invoice_share_view, name='invoice_share'),
    path('dashboard/profit-chart-data/', views.dashboard_profit_chart_data, name='dashboard_profit_chart_data'),
]
