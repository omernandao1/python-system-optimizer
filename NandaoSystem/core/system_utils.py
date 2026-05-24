"""
NandaoSystem - Sistem Yardımcı Araçları
Yönetici kontrolü, boyut hesaplama, genel yardımcı fonksiyonlar
"""

import os
import sys
import ctypes
import shutil
import subprocess
import winreg
import time
import hashlib
from datetime import datetime
from pathlib import Path


class SystemUtils:
    """Genel sistem yardımcı fonksiyonları"""

    @staticmethod
    def is_admin() -> bool:
        """Yönetici (Admin) haklarıyla çalışıp çalışmadığını kontrol eder"""
        try:
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False

    @staticmethod
    def request_admin():
        """Programı yönetici haklarıyla yeniden başlatır"""
        if not SystemUtils.is_admin():
            try:
                ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", sys.executable, " ".join(sys.argv), None, 1
                )
                sys.exit(0)
            except Exception:
                pass

    @staticmethod
    def get_path_size(path: str) -> int:
        """Verilen yolun toplam boyutunu byte cinsinden hesaplar"""
        total = 0
        try:
            if os.path.isfile(path):
                return os.path.getsize(path)
            for dirpath, dirnames, filenames in os.walk(path):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    try:
                        total += os.path.getsize(fp)
                    except (OSError, PermissionError):
                        pass
        except (OSError, PermissionError):
            pass
        return total

    @staticmethod
    def format_size(bytes_size: int) -> str:
        """Byte cinsinden boyutu insan-okunabilir formata çevirir"""
        if bytes_size == 0:
            return "0 B"
        units = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        size = float(bytes_size)
        while size >= 1024.0 and i < len(units) - 1:
            size /= 1024.0
            i += 1
        return f"{size:.2f} {units[i]}"

    @staticmethod
    def format_duration(seconds: float) -> str:
        """Saniye cinsinden süreyi okunabilir formata çevirir"""
        if seconds < 60:
            return f"{seconds:.1f} saniye"
        elif seconds < 3600:
            m = int(seconds // 60)
            s = int(seconds % 60)
            return f"{m} dk {s} sn"
        else:
            h = int(seconds // 3600)
            m = int((seconds % 3600) // 60)
            return f"{h} saat {m} dk"

    @staticmethod
    def get_disk_usage(path: str = "C:\\") -> dict:
        """Disk kullanım bilgisini döndürür"""
        try:
            total, used, free = shutil.disk_usage(path)
            return {
                "total": total,
                "used": used,
                "free": free,
                "percent": round((used / total) * 100, 1),
            }
        except Exception:
            return {"total": 0, "used": 0, "free": 0, "percent": 0}

    @staticmethod
    def run_command(cmd: str, timeout: int = 30, shell: bool = True) -> tuple:
        """
        Komut çalıştırır. (success: bool, stdout: str, stderr: str) döndürür
        """
        try:
            result = subprocess.run(
                cmd,
                shell=shell,
                capture_output=True,
                text=True,
                timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            return result.returncode == 0, result.stdout.strip(), result.stderr.strip()
        except subprocess.TimeoutExpired:
            return False, "", "Zaman aşımı"
        except Exception as e:
            return False, "", str(e)

    @staticmethod
    def run_powershell(cmd: str, timeout: int = 60) -> tuple:
        """PowerShell komutu çalıştırır"""
        ps_cmd = f'powershell -NoProfile -ExecutionPolicy Bypass -Command "{cmd}"'
        return SystemUtils.run_command(ps_cmd, timeout=timeout)

    @staticmethod
    def get_registry_value(hive: int, path: str, name: str, default=None):
        """Registry'den değer okur"""
        try:
            key = winreg.OpenKey(hive, path, 0, winreg.KEY_READ)
            value, _ = winreg.QueryValueEx(key, name)
            winreg.CloseKey(key)
            return value
        except (FileNotFoundError, OSError):
            return default

    @staticmethod
    def set_registry_value(hive: int, path: str, name: str, value, reg_type=winreg.REG_DWORD):
        """Registry'ye değer yazar"""
        try:
            key = winreg.CreateKeyEx(hive, path, 0, winreg.KEY_SET_VALUE)
            winreg.SetValueEx(key, name, 0, reg_type, value)
            winreg.CloseKey(key)
            return True
        except (OSError, PermissionError):
            return False

    @staticmethod
    def delete_registry_value(hive: int, path: str, name: str) -> bool:
        """Registry'den değer siler"""
        try:
            key = winreg.OpenKey(hive, path, 0, winreg.KEY_SET_VALUE)
            winreg.DeleteValue(key, name)
            winreg.CloseKey(key)
            return True
        except (FileNotFoundError, OSError):
            return False

    @staticmethod
    def get_startup_programs() -> list:
        """Başlangıç programlarını listeler"""
        startups = []
        reg_paths = [
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
        ]
        for hive, path in reg_paths:
            try:
                key = winreg.OpenKey(hive, path, 0, winreg.KEY_READ)
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                        source = "HKCU" if hive == winreg.HKEY_CURRENT_USER else "HKLM"
                        startups.append({"name": name, "path": value, "source": source})
                        i += 1
                    except OSError:
                        break
                winreg.CloseKey(key)
            except (FileNotFoundError, OSError):
                pass
        return startups

    @staticmethod
    def get_installed_programs() -> list:
        """Yüklü programları listeler"""
        programs = []
        reg_paths = [
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
            r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
        ]
        for path in reg_paths:
            for hive in [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]:
                try:
                    key = winreg.OpenKey(hive, path, 0, winreg.KEY_READ)
                    i = 0
                    while True:
                        try:
                            subkey_name = winreg.EnumKey(key, i)
                            subkey = winreg.OpenKey(key, subkey_name)
                            try:
                                name = winreg.QueryValueEx(subkey, "DisplayName")[0]
                                version = ""
                                install_size = ""
                                try:
                                    version = winreg.QueryValueEx(subkey, "DisplayVersion")[0]
                                except FileNotFoundError:
                                    pass
                                try:
                                    install_size = winreg.QueryValueEx(subkey, "EstimatedSize")[0]
                                except FileNotFoundError:
                                    pass
                                programs.append({
                                    "name": name,
                                    "version": version,
                                    "size_kb": install_size,
                                })
                            except FileNotFoundError:
                                pass
                            winreg.CloseKey(subkey)
                            i += 1
                        except OSError:
                            break
                    winreg.CloseKey(key)
                except (FileNotFoundError, OSError):
                    pass
        return sorted(programs, key=lambda x: x["name"].lower())

    @staticmethod
    def safe_delete_path(path: str) -> tuple:
        """
        Güvenli dosya/klasör silme.
        (success: bool, freed_bytes: int, error: str) döndürür
        """
        try:
            if not os.path.exists(path):
                return True, 0, ""
            size = SystemUtils.get_path_size(path)
            if os.path.isfile(path):
                os.remove(path)
            elif os.path.isdir(path):
                shutil.rmtree(path, ignore_errors=True)
            return True, size, ""
        except PermissionError:
            return False, 0, "Erişim engellendi"
        except Exception as e:
            return False, 0, str(e)

    @staticmethod
    def get_system_uptime() -> str:
        """Sistem çalışma süresini döndürür"""
        try:
            result = subprocess.run(
                ["net", "stats", "workstation"],
                capture_output=True, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            for line in result.stdout.split("\n"):
                if "Statistics since" in line or "İstatistik başlangıcı" in line:
                    return line.strip()
        except Exception:
            pass
        return "Bilinmiyor"

    @staticmethod
    def get_file_hash(filepath: str, algorithm: str = "md5") -> str:
        """Dosya hash hesaplar"""
        try:
            h = hashlib.new(algorithm)
            with open(filepath, "rb") as f:
                while chunk := f.read(8192):
                    h.update(chunk)
            return h.hexdigest()
        except Exception:
            return ""
