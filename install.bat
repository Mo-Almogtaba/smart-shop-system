@echo off
title تثبيت نظام إدارة محلات الأجهزة الذكية
color 0A

echo ============================================================
echo   تثبيت نظام إدارة محلات الأجهزة الذكية
echo ============================================================
echo.

cd /d "%~dp0"

:: ============================================================
:: 1. منح الصلاحيات
:: ============================================================
echo [1/6] منح الصلاحيات للملفات...
icacls run.bat /grant Users:F >nul 2>nul
icacls manage.py /grant Users:F >nul 2>nul
if exist db.sqlite3 icacls db.sqlite3 /grant Users:F >nul 2>nul
if not exist media mkdir media
icacls media /grant Users:F /T >nul 2>nul
echo ✅ تم منح الصلاحيات

:: ============================================================
:: 2. التحقق من Python
:: ============================================================
echo [2/6] التحقق من وجود Python...
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [خطأ] لم يتم العثور على Python
    echo يرجى تثبيت Python من python.org
    pause
    exit /b
)
echo ✅ Python موجود

:: ============================================================
:: 3. البيئة الافتراضية
:: ============================================================
echo [3/6] إنشاء البيئة الافتراضية...
if not exist venv (
    python -m venv venv
)
echo ✅ البيئة الافتراضية جاهزة

:: ============================================================
:: 4. تثبيت المتطلبات
:: ============================================================
echo [4/6] تثبيت المتطلبات...
call venv\Scripts\activate
pip install --upgrade pip >nul
pip install -r requirements.txt
echo ✅ تم تثبيت جميع المتطلبات

:: ============================================================
:: 5. إنشاء قاعدة البيانات
:: ============================================================
echo [5/6] إنشاء قاعدة البيانات...
if not exist db.sqlite3 (
    python manage.py makemigrations
    python manage.py migrate
) else (
    echo [✅] قاعدة البيانات موجودة
    python manage.py makemigrations
    python manage.py migrate
)
echo ✅ تم إنشاء قاعدة البيانات

:: ============================================================
:: 6. إنشاء اختصار سطح المكتب
:: ============================================================
echo [6/6] إنشاء اختصار سطح المكتب...

powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%userprofile%\Desktop\نظام إدارة المحلات.lnk'); $Shortcut.TargetPath = '%cd%\run.bat'; $Shortcut.IconLocation = 'shell32.dll, 167'; $Shortcut.Description = 'نظام إدارة محلات الأجهزة الذكية'; $Shortcut.Save()"

echo ✅ تم إنشاء اختصار على سطح المكتب

:: ============================================================
:: 7. إنشاء ملف public_version
:: ============================================================
echo. > .public_version

echo.
echo ============================================================
echo   ✅ تم التثبيت بنجاح!
echo ============================================================
echo.
echo 📌 لتشغيل النظام: انقر على run.bat
echo 📌 أو انقر على الاختصار على سطح المكتب
echo.

pause