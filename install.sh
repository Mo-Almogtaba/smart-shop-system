#!/bin/bash

# ============================================================
# تثبيت نظام إدارة محلات الأجهزة الذكية
# ============================================================

echo "========================================"
echo "  تثبيت نظام إدارة محلات الأجهزة الذكية"
echo "========================================"
echo ""

cd "$(dirname "$0")"

# منح الصلاحيات
echo "[1/6] منح الصلاحيات..."
chmod +x run.sh
chmod +x manage.py
chmod +x *.sh 2>/dev/null || true
echo "✅ تم منح الصلاحيات"

# التحقق من Python
echo "[2/6] التحقق من وجود Python..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 غير مثبت"
    echo "يرجى تثبيته: sudo apt install python3 python3-pip python3-venv"
    exit 1
fi
echo "✅ Python3 موجود"

# البيئة الافتراضية
echo "[3/6] إنشاء البيئة الافتراضية..."
python3 -m venv venv
source venv/bin/activate
echo "✅ البيئة الافتراضية جاهزة"

# تثبيت المتطلبات
echo "[4/6] تثبيت المتطلبات..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✅ تم تثبيت جميع المتطلبات"

# قاعدة البيانات
echo "[5/6] إنشاء قاعدة البيانات..."
python manage.py makemigrations
python manage.py migrate
echo "✅ تم إنشاء قاعدة البيانات"

# اختصار سطح المكتب
echo "[6/6] إنشاء اختصار سطح المكتب..."
mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/smart_shop.desktop << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=🏪 نظام إدارة المحلات
Comment=نظام إدارة محلات الأجهزة الذكية
Exec=$(pwd)/run.sh
Icon=applications-system
Terminal=true
Categories=Office;Business;
StartupNotify=true
EOF

chmod +x ~/.local/share/applications/smart_shop.desktop
update-desktop-database ~/.local/share/applications/ 2>/dev/null
echo "✅ تم إنشاء اختصار على سطح المكتب"

# إنشاء ملف public_version
touch .public_version

echo ""
echo "========================================"
echo "✅  تم التثبيت بنجاح!"
echo "========================================"
echo ""
echo "📌  لتشغيل النظام: ./run.sh"
echo "📌  أو انقر على الاختصار على سطح المكتب"
echo ""