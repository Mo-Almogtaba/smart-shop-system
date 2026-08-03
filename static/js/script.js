// ============================================================
// دوال عامة - نظام إدارة المحلات
// ============================================================

// ============================================================
// تأكيد الحذف
// ============================================================
function confirmDelete(message) {
    return confirm(message || 'هل أنت متأكد من حذف هذا العنصر؟');
}

// ============================================================
// إخفاء الرسائل بعد 5 ثواني
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    const messages = document.querySelectorAll('.messages');
    messages.forEach(function(msg) {
        setTimeout(function() {
            msg.style.transition = 'opacity 0.5s';
            msg.style.opacity = '0';
            setTimeout(function() {
                msg.style.display = 'none';
            }, 500);
        }, 5000);
    });
});

// ============================================================
// تنسيق الأرقام
// ============================================================
function formatNumber(num) {
    return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

// ============================================================
// تنسيق العملة (جنيه سوداني)
// ============================================================
function formatCurrency(amount) {
    return formatNumber(amount) + ' ج.س';
}

// ============================================================
// البحث المباشر في الجداول
// ============================================================
function filterTable(inputId, tableId) {
    const input = document.getElementById(inputId);
    const table = document.getElementById(tableId);
    
    if (!input || !table) return;
    
    input.addEventListener('keyup', function() {
        const filter = this.value.toLowerCase();
        const rows = table.getElementsByTagName('tr');
        
        for (let i = 1; i < rows.length; i++) {
            const cells = rows[i].getElementsByTagName('td');
            let found = false;
            
            for (let j = 0; j < cells.length; j++) {
                if (cells[j]) {
                    const text = cells[j].textContent.toLowerCase();
                    if (text.indexOf(filter) > -1) {
                        found = true;
                        break;
                    }
                }
            }
            
            rows[i].style.display = found ? '' : 'none';
        }
    });
}

// ============================================================
// اختيار الكل / إلغاء اختيار الكل
// ============================================================
function toggleAllCheckboxes(selectAllId, checkboxClass) {
    const selectAll = document.getElementById(selectAllId);
    const checkboxes = document.querySelectorAll('.' + checkboxClass);
    
    if (!selectAll) return;
    
    selectAll.addEventListener('change', function() {
        checkboxes.forEach(function(cb) {
            cb.checked = selectAll.checked;
        });
    });
}

// ============================================================
// منع إعادة إرسال النموذج
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    const forms = document.querySelectorAll('form');
    forms.forEach(function(form) {
        form.addEventListener('submit', function() {
            const buttons = this.querySelectorAll('button[type="submit"]');
            buttons.forEach(function(btn) {
                btn.disabled = true;
                btn.textContent = '⏳ جاري...';
            });
        });
    });
});

// ============================================================
// معاينة الصورة قبل الرفع
// ============================================================
function previewImage(inputId, previewId) {
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);
    
    if (!input || !preview) return;
    
    input.addEventListener('change', function() {
        const file = this.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = function(e) {
                preview.src = e.target.result;
                preview.style.display = 'block';
            };
            reader.readAsDataURL(file);
        }
    });
}