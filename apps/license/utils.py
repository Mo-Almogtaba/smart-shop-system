"""
أدوات مساعدة لنظام الترخيص
تشمل استخراج Hardware ID من الجهاز
"""

import hashlib
import platform
import subprocess
import uuid
import os

class HardwareID:
    """
    استخراج معرف فريد للجهاز
    يمنع نسخ النظام إلى أجهزة أخرى
    """
    
    @staticmethod
    def get_mac_address():
        """
        الحصول على عنوان MAC لبطاقة الشبكة
        MAC Address هو معرف فريد لكل جهاز
        """
        try:
            # استخدام uuid للحصول على MAC
            mac = uuid.getnode()
            # تحويل الرقم إلى صيغة MAC (XX:XX:XX:XX:XX:XX)
            mac_formatted = ':'.join(('%012X' % mac)[i:i+2] for i in range(0, 12, 2))
            return mac_formatted
        except:
            return "UNKNOWN_MAC"
    
    @staticmethod
    def get_disk_serial():
        """
        الحصول على الرقم التسلسلي للقرص الصلب
        """
        system = platform.system()
        
        if system == 'Linux':
            try:
                # محاولة الحصول من machine-id (فريد لكل تثبيت Linux)
                with open('/etc/machine-id', 'r') as f:
                    return f.read().strip()
            except:
                pass
            
            try:
                # محاولة الحصول من dmidecode
                result = subprocess.check_output(
                    ['sudo', 'dmidecode', '-s', 'system-serial-number'],
                    stderr=subprocess.DEVNULL
                ).decode().strip()
                if result and result != 'Not Settable':
                    return result
            except:
                pass
        
        elif system == 'Windows':
            try:
                # محاولة الحصول من wmic
                result = subprocess.check_output(
                    ['wmic', 'diskdrive', 'get', 'serialnumber'],
                    stderr=subprocess.DEVNULL
                ).decode().strip()
                lines = result.split('\n')
                if len(lines) > 1:
                    return lines[1].strip()
            except:
                pass
        
        return "UNKNOWN_DISK"
    
    @staticmethod
    def get_hostname():
        """
        الحصول على اسم الجهاز
        """
        return platform.node()
    
    @staticmethod
    def get_cpu_id():
        """
        الحصول على معرف المعالج (CPU)
        """
        system = platform.system()
        
        if system == 'Linux':
            try:
                with open('/proc/cpuinfo', 'r') as f:
                    for line in f:
                        if 'Serial' in line:
                            return line.split(':')[1].strip()
            except:
                pass
        
        elif system == 'Windows':
            try:
                result = subprocess.check_output(
                    ['wmic', 'cpu', 'get', 'processorid'],
                    stderr=subprocess.DEVNULL
                ).decode().strip()
                lines = result.split('\n')
                if len(lines) > 1:
                    return lines[1].strip()
            except:
                pass
        
        return "UNKNOWN_CPU"
    
    @staticmethod
    def generate():
        """
        توليد معرف فريد للجهاز
        يجمع عدة معلومات ويشفرها
        """
        # جمع معلومات الجهاز
        components = [
            HardwareID.get_mac_address(),
            HardwareID.get_disk_serial(),
            HardwareID.get_hostname(),
            HardwareID.get_cpu_id(),
        ]
        
        # دمج المعلومات
        combined = ''.join(components)
        
        # تشفيرها باستخدام SHA256
        hardware_id = hashlib.sha256(combined.encode()).hexdigest()
        
        return hardware_id
    
    @staticmethod
    def verify(hardware_id):
        """
        التحقق من أن الجهاز الحالي يطابق المعرف المخزن
        """
        current_id = HardwareID.generate()
        return current_id == hardware_id