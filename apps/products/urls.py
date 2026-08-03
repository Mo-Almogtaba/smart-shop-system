"""
روابط إدارة المنتجات
"""

from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('products/', views.product_list_view, name='product_list'),
    path('products/add/', views.product_create_view, name='product_create'),
    path('products/edit/<int:product_id>/', views.product_update_view, name='product_update'),
    path('products/delete/<int:product_id>/', views.product_delete_view, name='product_delete'),
    path('products/stock/<int:product_id>/', views.product_stock_update_view, name='product_stock'),
]