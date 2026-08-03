"""
واجهات المصادقة (تسجيل الدخول والخروج والملف الشخصي)
"""

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.utils import timezone
from django.http import JsonResponse


def login_view(request):
    """
    صفحة تسجيل الدخول
    """
    
    # إذا كان المستخدم مسجلاً دخوله بالفعل، انتقل إلى لوحة التحكم
    if request.user.is_authenticated:
        return redirect('/dashboard/')
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        # التحقق من إدخال البيانات
        if not username or not password:
            messages.error(request, 'الرجاء إدخال اسم المستخدم وكلمة المرور')
            return render(request, 'authentication/login.html')
        
        # المصادقة على المستخدم
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # التحقق من أن المستخدم نشط
            if not user.is_active_user:
                messages.error(request, 'هذا الحساب غير مفعل، يرجى التواصل مع المدير')
                return render(request, 'authentication/login.html')
            
            # تسجيل الدخول
            login(request, user)
            
            # تحديث آخر تسجيل دخول
            user.last_login = timezone.now()
            user.save(update_fields=['last_login'])
            
            # رسالة ترحيب حسب نوع المستخدم
            if user.user_type == 'admin':
                messages.success(request, f'مرحباً {user.get_full_name() or user.username} (مدير النظام)')
            else:
                messages.success(request, f'مرحباً {user.get_full_name() or user.username} (كاشير)')
            
            # التوجيه حسب نوع المستخدم
            return redirect('/dashboard/')
        else:
            messages.error(request, '❌ اسم المستخدم أو كلمة المرور غير صحيحة')
            return render(request, 'authentication/login.html')
    
    return render(request, 'authentication/login.html')


def logout_view(request):
    """
    تسجيل الخروج
    """
    logout(request)
    messages.success(request, '✅ تم تسجيل الخروج بنجاح')
    return redirect('/login/')


@login_required
def profile_view(request):
    """
    صفحة الملف الشخصي
    """
    return render(request, 'authentication/profile.html', {
        'user': request.user
    })


@login_required
def change_password_view(request):
    """
    تغيير كلمة المرور
    """
    if request.method == 'POST':
        old_password = request.POST.get('old_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        # التحقق من صحة كلمة المرور القديمة
        if not request.user.check_password(old_password):
            messages.error(request, '❌ كلمة المرور الحالية غير صحيحة')
            return render(request, 'authentication/change_password.html')
        
        # التحقق من تطابق كلمة المرور الجديدة
        if new_password != confirm_password:
            messages.error(request, '❌ كلمة المرور الجديدة وتأكيدها غير متطابقين')
            return render(request, 'authentication/change_password.html')
        
        # التحقق من طول كلمة المرور
        if len(new_password) < 8:
            messages.error(request, '❌ كلمة المرور يجب أن تكون 8 أحرف على الأقل')
            return render(request, 'authentication/change_password.html')
        
        # تغيير كلمة المرور
        request.user.set_password(new_password)
        request.user.save()
        
        # تسجيل الخروج وإعادة التوجيه لتسجيل الدخول مجدداً
        logout(request)
        messages.success(request, '✅ تم تغيير كلمة المرور بنجاح، يرجى تسجيل الدخول مجدداً')
        return redirect('/login/')
    
    return render(request, 'authentication/change_password.html')


@login_required
def user_list_view(request):
    """
    عرض قائمة المستخدمين (للمدير فقط)
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    # التحقق من صلاحية المدير
    if request.user.user_type != 'admin':
        messages.error(request, '⚠️ غير مصرح لك بالوصول إلى هذه الصفحة')
        return redirect('/dashboard/')
    
    users = User.objects.all().order_by('-date_joined')
    return render(request, 'authentication/user_list.html', {
        'users': users
    })


@login_required
def user_toggle_status_view(request, user_id):
    """
    تفعيل/تعطيل مستخدم (للمدير فقط)
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    if request.user.user_type != 'admin':
        return JsonResponse({'error': 'غير مصرح'}, status=403)
    
    try:
        user = User.objects.get(id=user_id)
        # منع تعطيل المدير نفسه
        if user.id == request.user.id:
            return JsonResponse({'error': 'لا يمكن تعطيل حسابك الخاص'}, status=400)
        
        user.is_active_user = not user.is_active_user
        user.save()
        
        return JsonResponse({
            'success': True,
            'is_active': user.is_active_user,
            'message': f'تم {"تفعيل" if user.is_active_user else "تعطيل"} المستخدم {user.username}'
        })
    except User.DoesNotExist:
        return JsonResponse({'error': 'المستخدم غير موجود'}, status=404)