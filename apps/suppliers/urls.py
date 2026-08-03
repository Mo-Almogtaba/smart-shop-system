"""
روابط إدارة الموردين
"""

from django.urls import path
from . import views

app_name = 'suppliers'

urlpatterns = [
    path('suppliers/', views.supplier_list_view, name='supplier_list'),
    path('suppliers/add/', views.supplier_create_view, name='supplier_create'),
    path('suppliers/edit/<int:supplier_id>/', views.supplier_update_view, name='supplier_update'),
    path('suppliers/delete/<int:supplier_id>/', views.supplier_delete_view, name='supplier_delete'),
    path('suppliers/detail/<int:supplier_id>/', views.supplier_detail_view, name='supplier_detail'),
]