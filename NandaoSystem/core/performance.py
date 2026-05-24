"""
NandaoSystem - Performans Optimizasyon Motoru (PARCA 2)
Oyun modu, RAM, DNS optimizasyonlari
"""

import os
import time
import ctypes
import winreg
import threading
import subprocess
import psutil

from config import DNS_SERVERS, RegistryPaths, ServiceGUIDs
from .system_utils import SystemUtils


class PerformanceEngine:
    def __init__(self):
        self.game_mode_active = False
        self._original_dns = None
        self._original_power_plan = None

    def enable_game_mode(self):
        results = {"applied": [], "failed": []}
        success = SystemUtils.set_registry_value(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\GameBar", "AutoGameModeEnabled", 1)
        (results["applied"] if success else results["failed"]).append("Windows Game Mode")
        game_dvr_settings = [
            (r"SOFTWARE\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", 0),
            (r"SOFTWARE\Microsoft\Windows\CurrentVersion\GameDVR", "HistoricalCaptureEnabled", 0),
            (r"System\GameConfigStore", "GameDVR_Enabled", 0),
        ]
        for path, name, value in game_dvr_settings:
            success = SystemUtils.set_registry_value(winreg.HKEY_CURRENT_USER, path, name, value)
            (results["applied"] if success else results["failed"]).append(f"GameDVR: {name}")
        success = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.NETWORK_THROTTLE, "NetworkThrottlingIndex", 0xFFFFFFFF)
        (results["applied"] if success else results["failed"]).append("Ag Throttling Kaldirma")
        success = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.NETWORK_THROTTLE, "SystemResponsiveness", 0)
        (results["applied"] if success else results["failed"]).append("Sistem Yanitliligi (Agresif)")
        try:
            success = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "HwSchMode", 2)
            (results["applied"] if success else results["failed"]).append("GPU Zamanlayici")
        except Exception:
            results["failed"].append("GPU Zamanlayici")
        self._set_high_performance_power()
        for svc in ["DiagTrack", "SysMain", "WSearch"]:
            success, _, _ = SystemUtils.run_command(f"net stop {svc}", timeout=10)
            if success:
                results["applied"].append(f"Servis durduruldu: {svc}")
        success = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\PriorityControl", "Win32PrioritySeparation", 38)
        (results["applied"] if success else results["failed"]).append("Foreground Oncelik")
        self.game_mode_active = True
        return results

    def disable_game_mode(self):
        results = {"restored": [], "failed": []}
        success = SystemUtils.set_registry_value(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", 1)
        (results["restored"] if success else results["failed"]).append("GameDVR")
        success = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.NETWORK_THROTTLE, "NetworkThrottlingIndex", 10)
        (results["restored"] if success else results["failed"]).append("Ag Throttling")
        success = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.NETWORK_THROTTLE, "SystemResponsiveness", 20)
        (results["restored"] if success else results["failed"]).append("Sistem Yanitliligi")
        self._set_balanced_power()
        for svc in ["DiagTrack", "SysMain", "WSearch"]:
            success, _, _ = SystemUtils.run_command(f"net start {svc}", timeout=10)
            if success:
                results["restored"].append(f"Servis baslatildi: {svc}")
        self.game_mode_active = False
        return results

    def optimize_ram(self):
        results = {"freed": 0, "actions": []}
        try:
            SystemUtils.run_powershell("[System.GC]::Collect(); [System.GC]::WaitForPendingFinalizers()")
            results["actions"].append("GC Collect calistirildi")
        except Exception:
            pass
        try:
            ctypes.windll.kernel32.SetSystemFileCacheSize(1024*1024, 1024*1024*2, 0)
            results["actions"].append("Dosya sistemi onbellegi temizlendi")
        except Exception:
            pass
        try:
            success, _, _ = SystemUtils.run_command("rundll32.exe advapi32.dll,ProcessIdleTasks", timeout=30)
            if success:
                results["actions"].append("Bosta gorevler islendi")
        except Exception:
            pass
        prefetch_path = os.path.expandvars(r"%SYSTEMROOT%\Prefetch")
        if os.path.exists(prefetch_path):
            try:
                files = os.listdir(prefetch_path)
                old_files = []
                now = time.time()
                for f in files:
                    fp = os.path.join(prefetch_path, f)
                    if now - os.path.getmtime(fp) > 30 * 86400:
                        old_files.append(fp)
                for fp in old_files:
                    try:
                        os.remove(fp)
                    except (PermissionError, OSError):
                        pass
                if old_files:
                    results["actions"].append(f"{len(old_files)} eski prefetch dosyasi temizlendi")
            except (PermissionError, OSError):
                pass
        mem = psutil.virtual_memory()
        results["total_ram"] = SystemUtils.format_size(mem.total)
        results["available_ram"] = SystemUtils.format_size(mem.available)
        results["percent_used"] = mem.percent
        return results

    def get_current_dns(self):
        try:
            success, stdout, _ = SystemUtils.run_powershell(
                "Get-DnsClientServerAddress | Where-Object {$_.ServerAddresses} | Select-Object -First 1 -ExpandProperty ServerAddresses"
            )
            if success and stdout:
                servers = [s.strip() for s in stdout.split("\n") if s.strip()]
                return {"servers": servers, "source": "Sistem"}
        except Exception:
            pass
        return {"servers": ["Otomatik"], "source": "Bilinmiyor"}

    def set_dns(self, provider, interface_name=None):
        if provider not in DNS_SERVERS:
            return {"success": False, "error": f"Bilinmeyen DNS saglayici: {provider}"}
        primary, secondary = DNS_SERVERS[provider]
        if not interface_name:
            interface_name = self._get_active_interface()
            if not interface_name:
                return {"success": False, "error": "Aktif ag adaptoru bulunamadi"}
        self._original_dns = self.get_current_dns()
        results = {"success": True, "applied": []}
        success, _, err = SystemUtils.run_command(f'netsh interface ip set dns "{interface_name}" static {primary}', timeout=15)
        if success:
            results["applied"].append(f"Birincil: {primary}")
        else:
            results["success"] = False
            results["error"] = err
            return results
        success, _, err = SystemUtils.run_command(f'netsh interface ip add dns "{interface_name}" {secondary} index=2', timeout=15)
        if success:
            results["applied"].append(f"Ikincil: {secondary}")
        SystemUtils.run_command("ipconfig /flushdns", timeout=10)
        results["applied"].append("DNS onbellegi temizlendi")
        return results

    def reset_dns(self):
        interface_name = self._get_active_interface()
        if not interface_name:
            return {"success": False, "error": "Aktif adaptor bulunamadi"}
        success, _, err = SystemUtils.run_command(f'netsh interface ip set dns "{interface_name}" dhcp', timeout=15)
        SystemUtils.run_command("ipconfig /flushdns", timeout=10)
        return {"success": success, "error": err if not success else "", "message": "DNS DHCP'ye sifirlandi" if success else "DNS sifirlama hatasi"}

    def test_dns_speed(self, provider=None):
        servers_to_test = {}
        if provider and provider in DNS_SERVERS:
            servers_to_test[provider] = DNS_SERVERS[provider]
        else:
            servers_to_test = DNS_SERVERS
        results = {}
        for name, (primary, _) in servers_to_test.items():
            times = []
            for _ in range(3):
                start = time.time()
                success, _, _ = SystemUtils.run_command(f"nslookup google.com {primary}", timeout=5)
                elapsed = (time.time() - start) * 1000
                if success:
                    times.append(elapsed)
            results[name] = round(sum(times) / len(times), 1) if times else 9999
        return dict(sorted(results.items(), key=lambda x: x[1]))

    def get_power_plans(self):
        plans = []
        success, stdout, _ = SystemUtils.run_powershell("powercfg /list | Select-String 'GUID'")
        if success:
            for line in stdout.split("\n"):
                line = line.strip()
                if "GUID" in line:
                    guid = ""
                    name = ""
                    for part in line.split():
                        if part.startswith("{") and part.endswith("}"):
                            guid = part.strip("{}")
                    if "(" in line and ")" in line:
                        name = line[line.index("(")+1:line.rindex(")")]
                    if guid:
                        active = "*" in line
                        plans.append({"guid": guid, "name": name, "active": active})
        return plans

    def set_power_plan(self, plan_type="high"):
        plan_guids = {
            "high": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
            "balanced": "381b4222-f694-41f0-9685-ff5bb260df2e",
            "saver": "a1841308-3541-4fab-bc81-f71556f20b4a",
        }
        guid = plan_guids.get(plan_type)
        if not guid:
            return False
        success, _, _ = SystemUtils.run_command(f"powercfg /setactive {guid}", timeout=10)
        return success

    def optimize_startup(self):
        results = {"disabled": [], "recommendations": []}
        safe_to_disable = ["OneDrive", "Spotify", "Discord", "Steam", "Epic Games", "uTorrent", "iTunes", "Adobe", "Skype", "Teams", "Cortana"]
        startups = SystemUtils.get_startup_programs()
        for s in startups:
            for keyword in safe_to_disable:
                if keyword.lower() in s["name"].lower():
                    results["recommendations"].append({"name": s["name"], "source": s["source"], "action": "Devre disi birakilabilir"})
        boot_opts = [
            (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters", "EnablePrefetcher", 3, "Prefetch Optimizasyonu"),
            (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Power", "HiberbootEnabled", 1, "Hizli Baslangic"),
        ]
        for hive, path, name, value, desc in boot_opts:
            success = SystemUtils.set_registry_value(hive, path, name, value)
            if success:
                results["disabled"].append(desc)
        return results

    def apply_tweaks(self, tweaks=None):
        available_tweaks = {
            "visual_effects": self._tweak_visual_effects,
            "disable_animations": self._tweak_disable_animations,
            "disable_telemetry": self._tweak_disable_telemetry,
            "disable_cortana": self._tweak_disable_cortana,
            "disable_tips": self._tweak_disable_tips,
            "disable_search_suggestions": self._tweak_disable_search_suggestions,
            "ntfs_tuning": self._tweak_ntfs,
            "disable_superfetch": self._tweak_disable_superfetch,
            "disable_search_indexer": self._tweak_disable_search_indexer,
            "network_optimization": self._tweak_network,
        }
        if tweaks is None:
            tweaks = list(available_tweaks.keys())
        results = {"applied": [], "failed": []}
        for tweak_name in tweaks:
            if tweak_name in available_tweaks:
                try:
                    success, desc = available_tweaks[tweak_name]()
                    (results["applied"] if success else results["failed"]).append(desc)
                except Exception as e:
                    results["failed"].append(f"{tweak_name}: {str(e)}")
        return results

    def _tweak_visual_effects(self):
        success = SystemUtils.set_registry_value(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting", 2)
        return success, "Gorsel efektler: Performans"

    def _tweak_disable_animations(self):
        settings = [
            (winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "UserPreferencesMask", b"\x90\x12\x03\x80\x10\x00\x00\x00", winreg.REG_BINARY),
            (winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "MenuShowDelay", "0", winreg.REG_SZ),
            (winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop\WindowMetrics", "MinAnimate", "0", winreg.REG_SZ),
        ]
        all_ok = True
        for hive, path, name, value, rtype in settings:
            ok = SystemUtils.set_registry_value(hive, path, name, value, rtype)
            if not ok:
                all_ok = False
        return all_ok, "Pencere animasyonlari kapatildi"

    def _tweak_disable_telemetry(self):
        ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.TELEMETRY, "AllowTelemetry", 0)
        ok2 = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.TELEMETRY, "MaxTelemetryAllowed", 0)
        return ok and ok2, "Windows Telemetry kapatildi"

    def _tweak_disable_cortana(self):
        ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.CORTANA, "AllowCortana", 0)
        return ok, "Cortana kapatildi"

    def _tweak_disable_tips(self):
        ok = SystemUtils.set_registry_value(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager", "SoftLandingEnabled", 0)
        return ok, "Windows Ipuclari kapatildi"

    def _tweak_disable_search_suggestions(self):
        ok = SystemUtils.set_registry_value(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Policies\Microsoft\Windows\Explorer", "DisableSearchBoxSuggestions", 1)
        return ok, "Arama onerileri kapatildi"

    def _tweak_ntfs(self):
        ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.NTFS_TUNING, "NtfsDisableLastAccessUpdate", 2147483649)
        return ok, "NTFS son erisim guncellemesi kapatildi"

    def _tweak_disable_superfetch(self):
        ok, _, _ = SystemUtils.run_command("sc stop SysMain", timeout=10)
        ok2, _, _ = SystemUtils.run_command("sc config SysMain start=disabled", timeout=10)
        return ok or ok2, "Superfetch (SysMain) devre disi"

    def _tweak_disable_search_indexer(self):
        ok, _, _ = SystemUtils.run_command("sc stop WSearch", timeout=10)
        ok2, _, _ = SystemUtils.run_command("sc config WSearch start=disabled", timeout=10)
        return ok or ok2, "Arama Indeksleyici devre disi"

    def _tweak_network(self):
        tweaks = [
            (RegistryPaths.NETWORK_THROTTLE, "NetworkThrottlingIndex", 0xFFFFFFFF),
            (RegistryPaths.NETWORK_THROTTLE, "SystemResponsiveness", 0),
        ]
        all_ok = True
        for path, name, value in tweaks:
            ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, path, name, value)
            if not ok:
                all_ok = False
        return all_ok, "Ag optimizasyonu uygulandi"

    def _set_high_performance_power(self):
        SystemUtils.run_command("powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c", timeout=10)

    def _set_balanced_power(self):
        SystemUtils.run_command("powercfg /setactive 381b4222-f694-41f0-9685-ff5bb260df2e", timeout=10)

    def _get_active_interface(self):
        success, stdout, _ = SystemUtils.run_powershell(
            "Get-NetAdapter | Where-Object {$_.Status -eq 'Up'} | Select-Object -First 1 -ExpandProperty Name"
        )
        if success and stdout:
            return stdout.strip()
        return "Ethernet"
