"""
روابط المصادقة
"""

from django.urls import path
from . import views

app_name = 'authentication'

urlpatterns = [
    # تسجيل الدخول والخروج
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # الملف الشخصي
    path('profile/', views.profile_view, name='profile'),
    path('profile/change-password/', views.change_password_view, name='change_password'),
    
    # إدارة المستخدمين (للمدير فقط)
    path('users/', views.user_list_view, name='user_list'),
    path('users/toggle/<int:user_id>/', views.user_toggle_status_view, name='user_toggle'),
]