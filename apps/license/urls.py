"""
روابط نظام الترخيص
"""

from django.urls import path
from . import views

app_name = 'license'

urlpatterns = [
    path('activate/', views.activate_view, name='activate'),
    path('master-activate/', views.master_activate_view, name='master_activate'),
    path('check-status/', views.check_license_status, name='check_status'),
    path('get-hardware-id/', views.get_hardware_id, name='get_hardware_id'),
]