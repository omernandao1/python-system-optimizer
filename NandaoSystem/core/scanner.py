"""
NandaoSystem - Mega Tarama Motoru (PARÇA 1)
Kapsamlı sistem taraması: gereksiz dosyalar, kayıt defteri, güvenlik açıkları
"""

import os
import time
import winreg
import threading
from datetime import datetime
from pathlib import Path

from config import (
    JUNK_EXTENSIONS, WINDOWS_TEMP_PATHS, WINDOWS_UPDATE_CLEANUP,
    BROWSER_CACHE_PATHS, RegistryPaths
)
from .system_utils import SystemUtils


class ScanResult:
    """Tarama sonuçlarını tutan veri sınıfı"""
    def __init__(self):
        self.items = []
        self.total_size = 0
        self.total_count = 0
        self.categories = {}
        self.start_time = time.time()
        self.end_time = None
        self.status = "running"

    def add_item(self, category: str, path: str, size: int, risk: str = "low", description: str = ""):
        item = {
            "category": category,
            "path": path,
            "size": size,
            "risk": risk,
            "description": description,
            "selected": True,
        }
        self.items.append(item)
        self.total_size += size
        self.total_count += 1

        if category not in self.categories:
            self.categories[category] = {"count": 0, "size": 0}
        self.categories[category]["count"] += 1
        self.categories[category]["size"] += size

    def finish(self):
        self.end_time = time.time()
        self.status = "completed"

    @property
    def duration(self):
        end = self.end_time or time.time()
        return end - self.start_time


class ScannerEngine:
    """Mega Tarama Motoru - Kapsamlı sistem taraması"""

    def __init__(self):
        self.is_scanning = False
        self.current_scan = None
        self._cancel_event = threading.Event()
        self._progress_callback = None
        self._result_callback = None

    def set_callbacks(self, progress_cb=None, result_cb=None):
        self._progress_callback = progress_cb
        self._result_callback = result_cb

    def cancel_scan(self):
        self._cancel_event.set()

    def full_scan(self, callback=None) -> ScanResult:
        """Tam sistem taraması başlatır"""
        self.is_scanning = True
        self._cancel_event.clear()
        result = ScanResult()
        self.current_scan = result

        scan_steps = [
            ("Geçici dosyalar taranıyor...", self._scan_temp_files),
            ("Tarayıcı önbellekleri taranıyor...", self._scan_browser_caches),
            ("Gereksiz dosya uzantıları taranıyor...", self._scan_junk_extensions),
            ("Windows güncelleme kalıntıları taranıyor...", self._scan_windows_update),
            ("Çöp kutusu kontrol ediliyor...", self._scan_recycle_bin),
            ("Kayıt defteri taranıyor...", self._scan_registry),
            ("Başlangıç programları analiz ediliyor...", self._scan_startup),
            ("Bozuk kısayollar taranıyor...", self._scan_broken_shortcuts),
            ("Büyük dosyalar analiz ediliyor...", self._scan_large_files),
            ("Güvenlik açıkları kontrol ediliyor...", self._scan_security_issues),
        ]

        total_steps = len(scan_steps)
        for i, (description, scan_func) in enumerate(scan_steps):
            if self._cancel_event.is_set():
                result.status = "cancelled"
                break

            if self._progress_callback:
                self._progress_callback(i + 1, total_steps, description)

            try:
                scan_func(result)
            except Exception as e:
                result.add_item("Hata", f"Tarama hatası: {str(e)}", 0, "info")

        result.finish()
        self.is_scanning = False
        if self._result_callback:
            self._result_callback(result)
        return result

    def quick_scan(self, callback=None) -> ScanResult:
        """Hızlı tarama - sadece temel kontroller"""
        self.is_scanning = True
        self._cancel_event.clear()
        result = ScanResult()

        steps = [
            ("Geçici dosyalar taranıyor...", self._scan_temp_files),
            ("Çöp kutusu kontrol ediliyor...", self._scan_recycle_bin),
            ("Kayıt defteri taranıyor...", self._scan_registry),
        ]

        total = len(steps)
        for i, (desc, func) in enumerate(steps):
            if self._cancel_event.is_set():
                result.status = "cancelled"
                break
            if self._progress_callback:
                self._progress_callback(i + 1, total, desc)
            try:
                func(result)
            except Exception:
                pass

        result.finish()
        self.is_scanning = False
        if self._result_callback:
            self._result_callback(result)
        return result

    # --- Tarama Alt Fonksiyonlari ---

    def _scan_temp_files(self, result: ScanResult):
        for temp_path in WINDOWS_TEMP_PATHS:
            if self._cancel_event.is_set():
                return
            if os.path.exists(temp_path):
                try:
                    for item in os.listdir(temp_path):
                        full_path = os.path.join(temp_path, item)
                        try:
                            size = SystemUtils.get_path_size(full_path)
                            if size > 0:
                                result.add_item("Gecici Dosyalar", full_path, size, "low", "Windows gecici dosyasi")
                        except (PermissionError, OSError):
                            pass
                except (PermissionError, OSError):
                    pass

    def _scan_browser_caches(self, result: ScanResult):
        for browser, cache_path in BROWSER_CACHE_PATHS.items():
            if self._cancel_event.is_set():
                return
            if os.path.exists(cache_path):
                size = SystemUtils.get_path_size(cache_path)
                if size > 0:
                    result.add_item("Tarayici Onbellegi", cache_path, size, "low", f"{browser} onbellegi")

    def _scan_junk_extensions(self, result: ScanResult):
        scan_roots = [
            os.path.expandvars(r"%USERPROFILE%"),
            os.path.expandvars(r"%TEMP%"),
        ]
        for root in scan_roots:
            if self._cancel_event.is_set():
                return
            try:
                for dirpath, dirs, files in os.walk(root):
                    if self._cancel_event.is_set():
                        return
                    depth = dirpath.replace(root, "").count(os.sep)
                    if depth > 3:
                        dirs.clear()
                        continue
                    for f in files:
                        if any(f.lower().endswith(ext) for ext in JUNK_EXTENSIONS):
                            fp = os.path.join(dirpath, f)
                            try:
                                size = os.path.getsize(fp)
                                result.add_item("Gereksiz Dosyalar", fp, size, "low",
                                                 f"Gereksiz uzanti: {os.path.splitext(f)[1]}")
                            except (OSError, PermissionError):
                                pass
            except (PermissionError, OSError):
                pass

    def _scan_windows_update(self, result: ScanResult):
        for path in WINDOWS_UPDATE_CLEANUP:
            if self._cancel_event.is_set():
                return
            if os.path.exists(path):
                size = SystemUtils.get_path_size(path)
                if size > 0:
                    result.add_item("Guncelleme Kalintilari", path, size, "medium", "Windows Update kalinti dosyalari")

    def _scan_recycle_bin(self, result: ScanResult):
        recycle_paths = [os.path.expandvars(r"C:\$Recycle.Bin")]
        for rb_path in recycle_paths:
            if self._cancel_event.is_set():
                return
            if os.path.exists(rb_path):
                size = SystemUtils.get_path_size(rb_path)
                if size > 0:
                    result.add_item("Cop Kutusu", rb_path, size, "low", "Cop kutusundaki dosyalar")

    def _scan_registry(self, result: ScanResult):
        orphaned = []
        uninstall_paths = [
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
            r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
        ]
        for path in uninstall_paths:
            if self._cancel_event.is_set():
                return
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
                                try:
                                    install_loc = winreg.QueryValueEx(subkey, "InstallLocation")[0]
                                    if install_loc and not os.path.exists(install_loc):
                                        orphaned.append(name)
                                except FileNotFoundError:
                                    pass
                            except FileNotFoundError:
                                pass
                            winreg.CloseKey(subkey)
                            i += 1
                        except OSError:
                            break
                    winreg.CloseKey(key)
                except (FileNotFoundError, OSError):
                    pass

        for name in orphaned:
            result.add_item("Kayit Defteri", name, 0, "medium", f"Artik kayit: {name}")

        startups = SystemUtils.get_startup_programs()
        for s in startups:
            if self._cancel_event.is_set():
                return
            exe_path = s["path"].split('"')[0].strip() if '"' in s["path"] else s["path"].split()[0] if s["path"] else ""
            if exe_path and not os.path.exists(exe_path):
                result.add_item("Kayit Defteri", f"Baslangic: {s['name']}", 0, "medium",
                                 f"Gecersiz baslangic kaydi: {exe_path}")

    def _scan_startup(self, result: ScanResult):
        startups = SystemUtils.get_startup_programs()
        if len(startups) > 8:
            result.add_item("Baslangic", f"{len(startups)} baslangic programi bulundu", 0, "info",
                             "Cok sayida baslangic programi acilma suresini uzatabilir")

    def _scan_broken_shortcuts(self, result: ScanResult):
        shortcut_dirs = [
            os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu"),
            os.path.expandvars(r"%USERPROFILE%\Desktop"),
        ]
        for directory in shortcut_dirs:
            if self._cancel_event.is_set():
                return
            if not os.path.exists(directory):
                continue
            try:
                for dirpath, dirs, files in os.walk(directory):
                    for f in files:
                        if f.lower().endswith(".lnk"):
                            fp = os.path.join(dirpath, f)
                            try:
                                if os.path.getsize(fp) < 100:
                                    result.add_item("Bozuk Kisaollar", fp, 0, "low", f"Kisayol: {f}")
                            except (OSError, PermissionError):
                                pass
            except (PermissionError, OSError):
                pass

    def _scan_large_files(self, result: ScanResult):
        large_threshold = 100 * 1024 * 1024
        scan_paths = [os.path.expandvars(r"%USERPROFILE%\Downloads")]
        for root in scan_paths:
            if self._cancel_event.is_set():
                return
            if not os.path.exists(root):
                continue
            try:
                for dirpath, dirs, files in os.walk(root):
                    if self._cancel_event.is_set():
                        return
                    depth = dirpath.replace(root, "").count(os.sep)
                    if depth > 2:
                        dirs.clear()
                        continue
                    for f in files:
                        fp = os.path.join(dirpath, f)
                        try:
                            size = os.path.getsize(fp)
                            if size > large_threshold:
                                result.add_item("Buyuk Dosyalar", fp, size, "info",
                                                 f"Buyuk dosya: {SystemUtils.format_size(size)}")
                        except (OSError, PermissionError):
                            pass
            except (PermissionError, OSError):
                pass

    def _scan_security_issues(self, result: ScanResult):
        success, stdout, _ = SystemUtils.run_powershell(
            "Get-MpComputerStatus | Select-Object -ExpandProperty AntivirusEnabled"
        )
        if success and stdout.lower().strip() == "false":
            result.add_item("Guvenlik", "Windows Defender devre disi", 0, "critical", "Antivirus korumasi kapali!")

        success, stdout, _ = SystemUtils.run_command('netsh advfirewall show allprofiles state')
        if success and "OFF" in stdout.upper():
            result.add_item("Guvenlik", "Guvenlik Duvari kapali", 0, "critical",
                             "Bir veya daha fazla guvenlik duvari profili kapali")

        uac = SystemUtils.get_registry_value(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System",
            "EnableLUA", 1
        )
        if uac == 0:
            result.add_item("Guvenlik", "UAC devre disi", 0, "critical", "Kullanici Hesabi Denetimi kapali")
