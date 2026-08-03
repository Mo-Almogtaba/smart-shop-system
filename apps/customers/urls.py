"""
روابط إدارة العملاء
"""

from django.urls import path
from . import views

app_name = 'customers'

urlpatterns = [
    path('customers/', views.customer_list_view, name='customer_list'),
    path('customers/add/', views.customer_create_view, name='customer_create'),
    path('customers/edit/<int:customer_id>/', views.customer_update_view, name='customer_update'),
    path('customers/delete/<int:customer_id>/', views.customer_delete_view, name='customer_delete'),
    path('customers/detail/<int:customer_id>/', views.customer_detail_view, name='customer_detail'),
]