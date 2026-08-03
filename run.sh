#!/bin/bash

# ============================================================
# نظام إدارة محلات الأجهزة الذكية - النسخة العامة
# الإصدار 1.0.0
# ============================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

cd "$(dirname "$0")"

clear
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}   نظام إدارة محلات الأجهزة الذكية${NC}"
echo -e "${BLUE}   الإصدار 1.0.0${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# ============================================================
# 1. التحقق من وجود Python
# ============================================================
echo -e "${BLUE}🔍 التحقق من وجود Python...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ خطأ: لم يتم العثور على Python3${NC}"
    echo "يرجى تثبيت Python3: sudo apt install python3 python3-pip python3-venv"
    exit 1
fi
echo -e "${GREEN}✅ Python3 موجود${NC}"

# ============================================================
# 2. البيئة الافتراضية
# ============================================================
echo -e "${BLUE}📦 التحقق من البيئة الافتراضية...${NC}"
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}📦 إنشاء البيئة الافتراضية...${NC}"
    python3 -m venv venv
fi
echo -e "${GREEN}✅ البيئة الافتراضية جاهزة${NC}"

# ============================================================
# 3. تثبيت المتطلبات
# ============================================================
echo -e "${BLUE}📦 تثبيت المتطلبات...${NC}"
source venv/bin/activate
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt
echo -e "${GREEN}✅ تم تثبيت جميع المتطلبات${NC}"

# ============================================================
# 4. قاعدة البيانات
# ============================================================
echo -e "${BLUE}🔍 التحقق من قاعدة البيانات...${NC}"
if [ ! -f "db.sqlite3" ]; then
    echo -e "${YELLOW}📦 قاعدة البيانات غير موجودة، جاري إنشاؤها...${NC}"
    python manage.py makemigrations
    python manage.py migrate
else
    echo -e "${GREEN}✅ قاعدة البيانات موجودة${NC}"
    python manage.py makemigrations
    python manage.py migrate
fi

# ============================================================
# 5. إنشاء اختصار سطح المكتب (Linux)
# ============================================================
echo -e "${BLUE}🖥️  إنشاء اختصار سطح المكتب...${NC}"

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

echo -e "${GREEN}✅ تم إنشاء اختصار على سطح المكتب${NC}"

# ============================================================
# 6. تشغيل النظام
# ============================================================
echo -e "${BLUE}🚀 تشغيل النظام...${NC}"

IP=$(hostname -I | awk '{print $1}')
if [ -z "$IP" ]; then
    IP="127.0.0.1"
fi

echo ""
echo -e "${GREEN}📱 عنوان IP الخاص بالخادم: http://$IP:8000${NC}"
echo -e "${GREEN}📱 الدخول من نفس الجهاز: http://127.0.0.1:8000${NC}"
echo ""
echo -e "${YELLOW}📌 يمكن للكاشير الدخول من أي جهاز في الشبكة باستخدام:${NC}"
echo -e "${BLUE}   http://$IP:8000${NC}"
echo ""

# فتح المتصفح
if command -v xdg-open &> /dev/null; then
    xdg-open http://127.0.0.1:8000 &
elif command -v firefox &> /dev/null; then
    firefox http://127.0.0.1:8000 &
elif command -v chromium-browser &> /dev/null; then
    chromium-browser http://127.0.0.1:8000 &
else
    echo -e "${YELLOW}⚠️ لم يتم العثور على متصفح، افتح يدوياً: http://127.0.0.1:8000${NC}"
fi

echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}  ✅ النظام يعمل الآن!${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo -e "${YELLOW}🔹 أوقف الخادم: CTRL + C${NC}"
echo -e "${YELLOW}🔹 لتفعيل الترخيص: أدخل المفتاح في صفحة التفعيل${NC}"
echo ""

python manage.py runserver 0.0.0.0:8000