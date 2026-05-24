"""
NandaoSystem - Windows Guncelleme Yonetimi (PARCA 4)
"""

import os
import json
import time
import winreg

from config import ServiceGUIDs
from .system_utils import SystemUtils


class UpdatesEngine:
    def __init__(self):
        self._wu_session = None

    def get_update_status(self):
        status = {"auto_update": True, "pending_count": 0, "installed_count": 0, "last_check": "Bilinmiyor", "last_install": "Bilinmiyor", "wu_service_running": False}
        success, stdout, _ = SystemUtils.run_command('sc query wuauserv | findstr STATE', timeout=10)
        if success:
            status["wu_service_running"] = "RUNNING" in stdout.upper()
        au_value = SystemUtils.get_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "NoAutoUpdate", 0)
        status["auto_update"] = (au_value != 1)
        try:
            success, stdout, _ = SystemUtils.run_powershell("(New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher().Search('IsInstalled=0').Updates.Count", timeout=60)
            if success and stdout.strip().isdigit():
                status["pending_count"] = int(stdout.strip())
        except Exception:
            pass
        try:
            success, stdout, _ = SystemUtils.run_powershell("Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 1 -ExpandProperty InstalledOn", timeout=30)
            if success and stdout.strip():
                status["last_install"] = stdout.strip()
        except Exception:
            pass
        return status

    def get_pending_updates(self):
        updates = []
        try:
            ps_script = r"$session = New-Object -ComObject Microsoft.Update.Session; $searcher = $session.CreateUpdateSearcher(); $result = $searcher.Search('IsInstalled=0'); foreach ($update in $result.Updates) { [PSCustomObject]@{Title=$update.Title;Severity=$update.MsrcSeverity;Size=[math]::Round($update.MaxDownloadSize/1MB,2);KBArticleIDs=($update.KBArticleIDs -join ', ')} } | ConvertTo-Json -Depth 2"
            success, stdout, _ = SystemUtils.run_powershell(ps_script, timeout=120)
            if success and stdout.strip():
                data = json.loads(stdout)
                if isinstance(data, list):
                    updates = data
                elif isinstance(data, dict):
                    updates = [data]
        except Exception:
            pass
        return updates

    def get_installed_updates(self, count=20):
        updates = []
        try:
            success, stdout, _ = SystemUtils.run_powershell(f"Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First {count} HotFixID, Description, InstalledOn | ConvertTo-Json -Depth 2", timeout=60)
            if success and stdout.strip():
                data = json.loads(stdout)
                if isinstance(data, list):
                    updates = data
                elif isinstance(data, dict):
                    updates = [data]
        except Exception:
            pass
        return updates

    def check_for_updates(self):
        result = {"success": False, "count": 0, "message": ""}
        try:
            success, stdout, err = SystemUtils.run_powershell("$s=(New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher(); $r=$s.Search('IsInstalled=0'); $r.Updates.Count", timeout=180)
            if success and stdout.strip().isdigit():
                result["success"] = True
                result["count"] = int(stdout.strip())
                result["message"] = f"{result['count']} guncelleme bulundu"
            else:
                result["message"] = err or "Guncelleme kontrolu basarisiz"
        except Exception as e:
            result["message"] = str(e)
        return result

    def install_updates(self, auto_reboot=False):
        result = {"success": False, "installed": 0, "reboot_required": False, "message": ""}
        ps_script = r"$session=New-Object -ComObject Microsoft.Update.Session; $searcher=$session.CreateUpdateSearcher(); $searchResult=$searcher.Search('IsInstalled=0'); if($searchResult.Updates.Count -eq 0){Write-Output 'NO_UPDATES'; exit}; $u=New-Object -ComObject Microsoft.Update.UpdateColl; foreach($up in $searchResult.Updates){$u.Add($up)|Out-Null}; $inst=$session.CreateUpdateInstaller(); $inst.Updates=$u; $r=$inst.Install(); Write-Output \"$($r.ResultCode)|$($u.Count)|$($r.RebootRequired)\""
        try:
            success, stdout, err = SystemUtils.run_powershell(ps_script, timeout=1800)
            if success:
                if "NO_UPDATES" in stdout:
                    result["message"] = "Bekleyen guncelleme yok"
                    result["success"] = True
                else:
                    parts = stdout.strip().split("|")
                    if len(parts) >= 3:
                        result["installed"] = int(parts[1]) if parts[1].isdigit() else 0
                        result["reboot_required"] = parts[2].strip().lower() == "true"
                        result["success"] = True
                        result["message"] = f"{result['installed']} guncelleme yuklendi"
            else:
                result["message"] = err
        except Exception as e:
            result["message"] = str(e)
        return result

    def set_auto_update(self, enabled):
        value = 0 if enabled else 1
        ok1 = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "NoAutoUpdate", value)
        if enabled:
            SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "AUOptions", 4)
        return ok1

    def set_update_deferral(self, feature_days=0, quality_days=0):
        results = {"applied": [], "failed": []}
        ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate", "DeferFeatureUpdates", 1)
        if ok:
            ok2 = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate", "DeferFeatureUpdatesPeriodInDays", feature_days)
            (results["applied"] if ok2 else results["failed"]).append(f"Feature Updates: {feature_days} gun ertelendi")
        ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate", "DeferQualityUpdates", 1)
        if ok:
            ok2 = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate", "DeferQualityUpdatesPeriodInDays", quality_days)
            (results["applied"] if ok2 else results["failed"]).append(f"Quality Updates: {quality_days} gun ertelendi")
        return results

    def disable_auto_restart(self):
        ok1 = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "NoAutoRebootWithLoggedOnUsers", 1)
        SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\WindowsUpdate\UX\Settings", "ActiveHoursStart", 0)
        SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\WindowsUpdate\UX\Settings", "ActiveHoursEnd", 23)
        return ok1

    def set_active_hours(self, start=8, end=22):
        ok1 = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\WindowsUpdate\UX\Settings", "ActiveHoursStart", start)
        ok2 = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\WindowsUpdate\UX\Settings", "ActiveHoursEnd", end)
        return ok1 and ok2

    def start_update_service(self):
        ok1, _, _ = SystemUtils.run_command("sc config wuauserv start=auto", timeout=10)
        ok2, _, _ = SystemUtils.run_command("net start wuauserv", timeout=15)
        return ok1 and ok2

    def stop_update_service(self):
        ok, _, _ = SystemUtils.run_command("net stop wuauserv", timeout=15)
        return ok

    def clear_update_cache(self):
        result = {"success": False, "freed": 0, "message": ""}
        self.stop_update_service()
        time.sleep(2)
        cache_path = os.path.expandvars(r"%SYSTEMROOT%\SoftwareDistribution\Download")
        if os.path.exists(cache_path):
            size = SystemUtils.get_path_size(cache_path)
            success, freed, error = SystemUtils.safe_delete_path(cache_path)
            if success:
                result["success"] = True
                result["freed"] = freed
                result["message"] = f"{SystemUtils.format_size(freed)} temizlendi"
            else:
                result["message"] = error
        self.start_update_service()
        return result

    def disable_all_updates(self):
        results = {"disabled": [], "failed": []}
        ok, _, _ = SystemUtils.run_command("net stop wuauserv", timeout=15)
        ok2, _, _ = SystemUtils.run_command("sc config wuauserv start=disabled", timeout=10)
        if ok or ok2:
            results["disabled"].append("Windows Update Servisi")
        ok, _, _ = SystemUtils.run_command("net stop BITS", timeout=10)
        ok2, _, _ = SystemUtils.run_command("sc config BITS start=disabled", timeout=10)
        if ok or ok2:
            results["disabled"].append("BITS Servisi")
        reg_settings = [
            (r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "NoAutoUpdate", 1),
            (r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "AUOptions", 1),
            (r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate", "DisableWindowsUpdateAccess", 1),
            (r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate", "DoNotConnectToWindowsUpdateInternetLocations", 1),
        ]
        for path, name, value in reg_settings:
            ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, path, name, value)
            if ok:
                results["disabled"].append(f"{path}\\{name}")
            else:
                results["failed"].append(f"{path}\\{name}")
        return results

    def enable_all_updates(self):
        results = {"enabled": [], "failed": []}
        ok, _, _ = SystemUtils.run_command("sc config wuauserv start=auto", timeout=10)
        ok2, _, _ = SystemUtils.run_command("net start wuauserv", timeout=15)
        if ok or ok2:
            results["enabled"].append("Windows Update Servisi")
        ok, _, _ = SystemUtils.run_command("sc config BITS start=auto", timeout=10)
        ok2, _, _ = SystemUtils.run_command("net start BITS", timeout=15)
        if ok or ok2:
            results["enabled"].append("BITS Servisi")
        reg_cleanups = [
            (r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "NoAutoUpdate"),
            (r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU", "AUOptions"),
            (r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate", "DisableWindowsUpdateAccess"),
            (r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate", "DoNotConnectToWindowsUpdateInternetLocations"),
        ]
        for path, name in reg_cleanups:
            ok = SystemUtils.delete_registry_value(winreg.HKEY_LOCAL_MACHINE, path, name)
            if ok:
                results["enabled"].append(f"{path}\\{name}")
        return results
