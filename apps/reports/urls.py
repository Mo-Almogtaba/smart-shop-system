"""
روابط التقارير ولوحة التحكم
"""

from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('admin-panel/', views.admin_panel_view, name='admin_panel'),
    
    # الأرباح
    path('profits/', views.profit_view, name='profits'),
    path('profits/chart-data/', views.profit_chart_data, name='profit_chart_data'),
]