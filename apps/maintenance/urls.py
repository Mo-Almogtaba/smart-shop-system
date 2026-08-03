"""
روابط إدارة الصيانة
"""

from django.urls import path
from . import views

app_name = 'maintenance'

urlpatterns = [
    path('maintenance/', views.maintenance_list_view, name='maintenance_list'),
    path('maintenance/add/', views.maintenance_create_view, name='maintenance_create'),
    path('maintenance/edit/<int:maintenance_id>/', views.maintenance_update_view, name='maintenance_update'),
    path('maintenance/delete/<int:maintenance_id>/', views.maintenance_delete_view, name='maintenance_delete'),
    path('maintenance/detail/<int:maintenance_id>/', views.maintenance_detail_view, name='maintenance_detail'),
    path('maintenance/print/<int:maintenance_id>/', views.maintenance_print_view, name='maintenance_print'),
    path('maintenance/today/', views.maintenance_today_view, name='maintenance_today'),
]