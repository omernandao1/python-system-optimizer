"""
NandaoSystem - Gizlilik ve Guvenlik Araclari (PARCA 3)
"""

import os
import winreg
import threading

from config import TELEMETRY_HOSTS, RegistryPaths, ServiceGUIDs
from .system_utils import SystemUtils


class SecurityEngine:
    def __init__(self):
        self._hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
        self._original_hosts_content = None

    def block_telemetry_hosts(self):
        results = {"blocked": 0, "already_blocked": 0, "errors": []}
        try:
            with open(self._hosts_path, "r", encoding="utf-8", errors="ignore") as f:
                existing = f.read()
            if not self._original_hosts_content:
                self._original_hosts_content = existing
            new_entries = []
            for host in TELEMETRY_HOSTS:
                if host in existing:
                    results["already_blocked"] += 1
                else:
                    new_entries.append(f"0.0.0.0 {host}  # NandaoSystem Block")
                    results["blocked"] += 1
            if new_entries:
                with open(self._hosts_path, "a", encoding="utf-8") as f:
                    f.write("\n\n# === NandaoSystem Telemetri Engelleme ===\n")
                    for entry in new_entries:
                        f.write(entry + "\n")
                    f.write("# === NandaoSystem Sonu ===\n")
            SystemUtils.run_command("ipconfig /flushdns", timeout=10)
        except PermissionError:
            results["errors"].append("Yonetici haklari gerekli")
        except Exception as e:
            results["errors"].append(str(e))
        return results

    def unblock_telemetry_hosts(self):
        results = {"removed": 0, "errors": []}
        try:
            with open(self._hosts_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            new_lines = []
            in_block = False
            for line in lines:
                if "NandaoSystem Telemetri Engelleme" in line:
                    in_block = True
                    continue
                if "NandaoSystem Sonu" in line:
                    in_block = False
                    results["removed"] += 1
                    continue
                if in_block and "NandaoSystem Block" in line:
                    results["removed"] += 1
                    continue
                new_lines.append(line)
            with open(self._hosts_path, "w", encoding="utf-8") as f:
                f.writelines(new_lines)
            SystemUtils.run_command("ipconfig /flushdns", timeout=10)
        except PermissionError:
            results["errors"].append("Yonetici haklari gerekli")
        except Exception as e:
            results["errors"].append(str(e))
        return results

    def disable_telemetry_services(self):
        results = {"disabled": [], "failed": []}
        telemetry_services = [
            (ServiceGUIDs.DIAGNOSTICS, "Connected User Experiences and Telemetry"),
            (ServiceGUIDs.SYSPMAIN, "SysMain (Superfetch)"),
            "Dmwappushservice",
            "diagnosticshub.standardcollector.service",
        ]
        for svc in telemetry_services:
            svc_name = svc[0] if isinstance(svc, tuple) else svc
            svc_desc = svc[1] if isinstance(svc, tuple) else svc
            SystemUtils.run_command(f"sc stop {svc_name}", timeout=10)
            success, _, _ = SystemUtils.run_command(f"sc config {svc_name} start=disabled", timeout=10)
            if success:
                results["disabled"].append(svc_desc)
            else:
                results["failed"].append(svc_desc)
        return results

    def disable_telemetry_registry(self):
        results = {"applied": [], "failed": []}
        tweaks = [
            (winreg.HKEY_LOCAL_MACHINE, RegistryPaths.TELEMETRY, "AllowTelemetry", 0),
            (winreg.HKEY_LOCAL_MACHINE, RegistryPaths.TELEMETRY, "MaxTelemetryAllowed", 0),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\DataCollection", "AllowTelemetry", 0),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\AppCompat", "AITEnable", 0),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Diagnostics\DiagTrack", "ShowedToastAtLevel", 0),
        ]
        for hive, path, name, value in tweaks:
            success = SystemUtils.set_registry_value(hive, path, name, value)
            (results["applied"] if success else results["failed"]).append(f"{path}\\{name}")
        return results

    def get_privacy_status(self):
        status = {}
        cam = SystemUtils.get_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.PRIVACY_CAMERA, "Value", "Allow")
        status["camera"] = "Izinli" if cam == "Allow" else "Engelli"
        mic = SystemUtils.get_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.PRIVACY_MIC, "Value", "Allow")
        status["microphone"] = "Izinli" if mic == "Allow" else "Engelli"
        loc = SystemUtils.get_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\location", "Value", "Allow")
        status["location"] = "Izinli" if loc == "Allow" else "Engelli"
        ad_id = SystemUtils.get_registry_value(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", 1)
        status["advertising_id"] = "Aktif" if ad_id == 1 else "Kapali"
        activity = SystemUtils.get_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\System", "EnableActivityFeed", 1)
        status["activity_history"] = "Aktif" if activity == 1 else "Kapali"
        telemetry = SystemUtils.get_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.TELEMETRY, "AllowTelemetry", 1)
        levels = {0: "Guvenlik", 1: "Temel", 2: "Gelismis", 3: "Tam"}
        status["telemetry_level"] = levels.get(telemetry, "Bilinmiyor")
        return status

    def apply_privacy_settings(self, settings):
        results = {"applied": [], "failed": []}
        if "camera" in settings:
            value = "Deny" if settings["camera"] == "deny" else "Allow"
            ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.PRIVACY_CAMERA, "Value", value, winreg.REG_SZ)
            (results["applied"] if ok else results["failed"]).append("Kamera")
        if "microphone" in settings:
            value = "Deny" if settings["microphone"] == "deny" else "Allow"
            ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.PRIVACY_MIC, "Value", value, winreg.REG_SZ)
            (results["applied"] if ok else results["failed"]).append("Mikrofon")
        if "advertising_id" in settings:
            value = 0 if settings["advertising_id"] == "disable" else 1
            ok = SystemUtils.set_registry_value(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", value)
            (results["applied"] if ok else results["failed"]).append("Reklam Kimligi")
        if "activity_history" in settings:
            value = 0 if settings["activity_history"] == "disable" else 1
            ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\System", "EnableActivityFeed", value)
            (results["applied"] if ok else results["failed"]).append("Aktivite Gecmisi")
        if "location" in settings:
            value = "Deny" if settings["location"] == "deny" else "Allow"
            ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\location", "Value", value, winreg.REG_SZ)
            (results["applied"] if ok else results["failed"]).append("Konum")
        return results

    def disable_cortana(self):
        return SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.CORTANA, "AllowCortana", 0)

    def disable_activity_history(self):
        results = []
        settings = [
            (r"SOFTWARE\Policies\Microsoft\Windows\System", "EnableActivityFeed", 0),
            (r"SOFTWARE\Policies\Microsoft\Windows\System", "PublishUserActivities", 0),
            (r"SOFTWARE\Policies\Microsoft\Windows\System", "UploadUserActivities", 0),
        ]
        for path, name, value in settings:
            ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, path, name, value)
            results.append(ok)
        return all(results)

    def get_firewall_status(self):
        status = {}
        success, stdout, _ = SystemUtils.run_command("netsh advfirewall show allprofiles state")
        if success:
            for line in stdout.split("\n"):
                line = line.strip()
                if "Domain Profile" in line:
                    status["domain"] = "ACIK" if "ON" in line.upper() else "KAPALI"
                elif "Private Profile" in line:
                    status["private"] = "ACIK" if "ON" in line.upper() else "KAPALI"
                elif "Public Profile" in line:
                    status["public"] = "ACIK" if "ON" in line.upper() else "KAPALI"
        return status

    def enable_firewall(self):
        success, _, _ = SystemUtils.run_command("netsh advfirewall set allprofiles state on", timeout=15)
        return success

    def disable_firewall(self):
        success, _, _ = SystemUtils.run_command("netsh advfirewall set allprofiles state off", timeout=15)
        return success

    def get_defender_status(self):
        status = {}
        try:
            success, stdout, _ = SystemUtils.run_powershell("Get-MpComputerStatus | ConvertTo-Json -Depth 2", timeout=20)
            if success:
                import json
                data = json.loads(stdout)
                status["antivirus_enabled"] = data.get("AntivirusEnabled", False)
                status["realtime_protection"] = data.get("RealTimeProtectionEnabled", False)
                status["definitions_up_to_date"] = data.get("AntivirusSignatureLastUpdated", "")
                status["full_scan_age"] = data.get("FullScanAge", "N/A")
                status["quick_scan_age"] = data.get("QuickScanAge", "N/A")
        except Exception as e:
            status["error"] = str(e)
        return status

    def run_defender_quick_scan(self):
        success, _, _ = SystemUtils.run_powershell("Start-MpScan -ScanType QuickScan", timeout=300)
        return success

    def update_defender_definitions(self):
        success, _, _ = SystemUtils.run_powershell("Update-MpSignature", timeout=300)
        return success

    def full_security_audit(self):
        audit = {"score": 100, "issues": [], "recommendations": []}
        defender = self.get_defender_status()
        if not defender.get("antivirus_enabled", True):
            audit["score"] -= 30
            audit["issues"].append("Windows Defender devre disi!")
            audit["recommendations"].append("Windows Defender'i etkinlestirin")
        fw = self.get_firewall_status()
        for profile, state in fw.items():
            if "KAPALI" in state:
                audit["score"] -= 20
                audit["issues"].append(f"Guvenlik Duvari ({profile}): KAPALI")
                audit["recommendations"].append(f"{profile} guvenlik duvarini acin")
        uac = SystemUtils.get_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", "EnableLUA", 1)
        if uac == 0:
            audit["score"] -= 25
            audit["issues"].append("UAC devre disi")
            audit["recommendations"].append("Kullanici Hesabi Denetimi'ni etkinlestirin")
        telemetry = SystemUtils.get_registry_value(winreg.HKEY_LOCAL_MACHINE, RegistryPaths.TELEMETRY, "AllowTelemetry", 1)
        if telemetry and telemetry > 0:
            audit["score"] -= 5
            audit["issues"].append("Telemetry aktif")
        success, stdout, _ = SystemUtils.run_powershell(
            "Get-BitLockerVolume -MountPoint C: -ErrorAction SilentlyContinue | Select-Object -ExpandProperty ProtectionStatus"
        )
        if not success or "On" not in stdout:
            audit["score"] -= 10
            audit["issues"].append("C: surucusu BitLocker ile sifrelenmemis")
        audit["score"] = max(0, min(100, audit["score"]))
        if audit["score"] >= 80:
            audit["rating"] = "IYI"
            audit["rating_color"] = "green"
        elif audit["score"] >= 50:
            audit["rating"] = "ORTA"
            audit["rating_color"] = "orange"
        else:
            audit["rating"] = "RISKLI"
            audit["rating_color"] = "red"
        return audit

    def apply_aggressive_privacy(self):
        results = {"total_applied": 0, "total_failed": 0, "details": []}
        r = self.disable_telemetry_registry()
        results["total_applied"] += len(r["applied"])
        results["total_failed"] += len(r["failed"])
        r = self.disable_telemetry_services()
        results["total_applied"] += len(r["disabled"])
        results["total_failed"] += len(r["failed"])
        r = self.block_telemetry_hosts()
        results["total_applied"] += r["blocked"]
        if self.disable_cortana():
            results["total_applied"] += 1
        if self.disable_activity_history():
            results["total_applied"] += 1
        ok = SystemUtils.set_registry_value(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", 0)
        if ok:
            results["total_applied"] += 1
        ok = SystemUtils.set_registry_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\LocationAndSensors", "DisableLocation", 1)
        if ok:
            results["total_applied"] += 1
        return results
