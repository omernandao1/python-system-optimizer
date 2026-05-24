"""
NandaoSystem - Dosya Temizleme Motoru
Dosya silme ve temizleme mantigi
"""

import os
import shutil
import time
import threading
import subprocess
from datetime import datetime

from config import WINDOWS_TEMP_PATHS, WINDOWS_UPDATE_CLEANUP, BROWSER_CACHE_PATHS
from .system_utils import SystemUtils


class CleanResult:
    def __init__(self):
        self.cleaned_items = []
        self.failed_items = []
        self.total_freed = 0
        self.total_cleaned = 0
        self.start_time = time.time()
        self.end_time = None

    def add_success(self, path, size, category):
        self.cleaned_items.append({"path": path, "size": size, "category": category})
        self.total_freed += size
        self.total_cleaned += 1

    def add_failure(self, path, error, category):
        self.failed_items.append({"path": path, "error": error, "category": category})

    def finish(self):
        self.end_time = time.time()

    @property
    def duration(self):
        end = self.end_time or time.time()
        return end - self.start_time

    @property
    def summary(self):
        return (
            f"Temizlenen: {self.total_cleaned} oge | "
            f"Kurtarilan: {SystemUtils.format_size(self.total_freed)} | "
            f"Basarisiz: {len(self.failed_items)} | "
            f"Sure: {self.duration:.1f}s"
        )


class CleanerEngine:
    def __init__(self):
        self.is_cleaning = False
        self._cancel_event = threading.Event()
        self._progress_callback = None

    def set_progress_callback(self, callback):
        self._progress_callback = callback

    def cancel_clean(self):
        self._cancel_event.set()

    def clean_temp_files(self, items=None):
        self.is_cleaning = True
        self._cancel_event.clear()
        result = CleanResult()
        targets = items if items else WINDOWS_TEMP_PATHS
        for i, path in enumerate(targets):
            if self._cancel_event.is_set():
                break
            if os.path.exists(path):
                self._clean_directory(path, "Gecici Dosyalar", result)
        result.finish()
        self.is_cleaning = False
        return result

    def clean_browser_caches(self, browsers=None):
        self.is_cleaning = True
        self._cancel_event.clear()
        result = CleanResult()
        targets = {}
        if browsers:
            for b in browsers:
                if b in BROWSER_CACHE_PATHS:
                    targets[b] = BROWSER_CACHE_PATHS[b]
        else:
            targets = BROWSER_CACHE_PATHS
        for i, (browser, path) in enumerate(targets.items()):
            if self._cancel_event.is_set():
                break
            if os.path.exists(path):
                self._clean_directory(path, f"Tarayici ({browser})", result)
        result.finish()
        self.is_cleaning = False
        return result

    def clean_windows_update_cache(self):
        self.is_cleaning = True
        result = CleanResult()
        SystemUtils.run_command("net stop wuauserv", timeout=15)
        time.sleep(1)
        for path in WINDOWS_UPDATE_CLEANUP:
            if os.path.exists(path):
                self._clean_directory(path, "Windows Update", result)
        SystemUtils.run_command("net start wuauserv", timeout=15)
        result.finish()
        self.is_cleaning = False
        return result

    def clean_recycle_bin(self):
        result = CleanResult()
        try:
            success, _, err = SystemUtils.run_powershell("Clear-RecycleBin -Force -ErrorAction SilentlyContinue")
            if success:
                size = SystemUtils.get_path_size(r"C:\$Recycle.Bin")
                result.add_success("Cop Kutusu", size, "Cop Kutusu")
            else:
                result.add_failure("Cop Kutusu", err, "Cop Kutusu")
        except Exception as e:
            result.add_failure("Cop Kutusu", str(e), "Cop Kutusu")
        result.finish()
        return result

    def clean_selected_items(self, items):
        self.is_cleaning = True
        self._cancel_event.clear()
        result = CleanResult()
        for i, item in enumerate(items):
            if self._cancel_event.is_set():
                break
            path = item.get("path", "")
            category = item.get("category", "Bilinmiyor")
            if not path or not os.path.exists(path):
                continue
            success, freed, error = SystemUtils.safe_delete_path(path)
            if success:
                result.add_success(path, freed, category)
            else:
                result.add_failure(path, error, category)
        result.finish()
        self.is_cleaning = False
        return result

    def clean_specific_path(self, path):
        result = CleanResult()
        if os.path.exists(path):
            size = SystemUtils.get_path_size(path)
            success, freed, error = SystemUtils.safe_delete_path(path)
            if success:
                result.add_success(path, freed, "Ozel Temizlik")
            else:
                result.add_failure(path, error, "Ozel Temizlik")
        result.finish()
        return result

    def _clean_directory(self, directory, category, result):
        try:
            for item in os.listdir(directory):
                if self._cancel_event.is_set():
                    return
                full_path = os.path.join(directory, item)
                try:
                    size = SystemUtils.get_path_size(full_path)
                    success, freed, error = SystemUtils.safe_delete_path(full_path)
                    if success:
                        result.add_success(full_path, freed, category)
                    else:
                        result.add_failure(full_path, error, category)
                except Exception as e:
                    result.add_failure(full_path, str(e), category)
        except (PermissionError, OSError) as e:
            result.add_failure(directory, str(e), category)

    @staticmethod
    def get_temp_size():
        total = 0
        for path in WINDOWS_TEMP_PATHS:
            if os.path.exists(path):
                total += SystemUtils.get_path_size(path)
        return total

    @staticmethod
    def get_browser_cache_size():
        sizes = {}
        for browser, path in BROWSER_CACHE_PATHS.items():
            if os.path.exists(path):
                sizes[browser] = SystemUtils.get_path_size(path)
            else:
                sizes[browser] = 0
        return sizes

    @staticmethod
    def get_recycle_bin_size():
        rb_path = r"C:\$Recycle.Bin"
        if os.path.exists(rb_path):
            return SystemUtils.get_path_size(rb_path)
        return 0
