"""
NandaoSystem - Registry ve Servis Yonetim Araclari (PARCA 5)
"""

import os
import winreg
import time
import subprocess

from config import ServiceGUIDs, RegistryPaths
from .system_utils import SystemUtils


class ToolsEngine:
    @staticmethod
    def get_all_services():
        services = []
        try:
            success, stdout, _ = SystemUtils.run_powershell(
                "Get-Service | Select-Object Name, DisplayName, Status, StartType | ConvertTo-Json -Depth 2", timeout=30
            )
            if success and stdout.strip():
                import json
                data = json.loads(stdout)
                services = data if isinstance(data, list) else [data]
        except Exception:
            pass
        return services

    @staticmethod
    def get_service_status(service_name):
        try:
            success, stdout, _ = SystemUtils.run_powershell(
                f"Get-Service -Name '{service_name}' | Select-Object Name, DisplayName, Status, StartType | ConvertTo-Json", timeout=15
            )
            if success and stdout.strip():
                import json
                return json.loads(stdout)
        except Exception:
            pass
        return {"name": service_name, "status": "Bulunamadi"}

    @staticmethod
    def start_service(service_name):
        success, _, _ = SystemUtils.run_command(f"net start {service_name}", timeout=15)
        return success

    @staticmethod
    def stop_service(service_name):
        success, _, _ = SystemUtils.run_command(f"net stop {service_name}", timeout=15)
        return success

    @staticmethod
    def set_service_startup(service_name, startup_type):
        success, _, _ = SystemUtils.run_command(f"sc config {service_name} start={startup_type}", timeout=10)
        return success

    @staticmethod
    def disable_unnecessary_services():
        results = {"disabled": [], "failed": []}
        unnecessary_services = [
            (ServiceGUIDs.DIAGNOSTICS, "Telemetry (DiagTrack)"),
            (ServiceGUIDs.SYSPMAIN, "Superfetch (SysMain)"),
            ("Dmwappushservice", "WAP Push"),
            ("RetailDemo", "Perakende Demo"),
            (ServiceGUIDs.FAX, "Faks"),
            ("MapsBroker", "Haritalar Yoneticisi"),
            ("lfsvc", "Cografi Konum"),
            ("SharedAccess", "Internet Baglantilisi Paylasimi"),
            ("RemoteRegistry", "Uzak Kayit Defteri"),
            ("WMPNetworkSvc", "Windows Medya Paylasimi"),
            ("XblAuthManager", "Xbox Live Auth"),
            ("XblGameSave", "Xbox Live Game Save"),
            ("XboxGipSvc", "Xbox Aksesuar Yonetimi"),
            ("XboxNetApiSvc", "Xbox Live Ag"),
        ]
        for svc_name, display_name in unnecessary_services:
            SystemUtils.run_command(f"net stop {svc_name}", timeout=10)
            success, _, _ = SystemUtils.run_command(f"sc config {svc_name} start=disabled", timeout=10)
            if success:
                results["disabled"].append(display_name)
            else:
                results["failed"].append(display_name)
        return results

    @staticmethod
    def optimize_services():
        results = {"optimized": [], "failed": []}
        manual_services = [
            (ServiceGUIDs.PRINT_SPOOLER, "Yazdirma Yoneticisi"),
            (ServiceGUIDs.BLUETOOTH, "Bluetooth"),
            (ServiceGUIDs.TOUCH_KEYBOARD, "Dokunmatik Klavye"),
            ("WbioSrvc", "Biyometrik Servis"),
            ("TabletInputService", "Tablet Girisi"),
        ]
        for svc_name, display in manual_services:
            success, _, _ = SystemUtils.run_command(f"sc config {svc_name} start=demand", timeout=10)
            (results["optimized"] if success else results["failed"]).append(display)
        return results

    @staticmethod
    def browse_registry(hive, path=""):
        hive_map = {"HKLM": winreg.HKEY_LOCAL_MACHINE, "HKCU": winreg.HKEY_CURRENT_USER, "HKCR": winreg.HKEY_CLASSES_ROOT, "HKU": winreg.HKEY_USERS}
        hive_key = hive_map.get(hive.upper(), winreg.HKEY_CURRENT_USER)
        result = {"keys": [], "values": [], "error": ""}
        try:
            key = winreg.OpenKey(hive_key, path, 0, winreg.KEY_READ)
            i = 0
            while True:
                try:
                    subkey = winreg.EnumKey(key, i)
                    result["keys"].append(subkey)
                    i += 1
                except OSError:
                    break
            i = 0
            while True:
                try:
                    name, value, reg_type = winreg.EnumValue(key, i)
                    type_names = {winreg.REG_SZ: "SZ", winreg.REG_EXPAND_SZ: "EXPAND_SZ", winreg.REG_BINARY: "BINARY", winreg.REG_DWORD: "DWORD", winreg.REG_QWORD: "QWORD", winreg.REG_MULTI_SZ: "MULTI_SZ"}
                    result["values"].append({"name": name if name else "(Varsayilan)", "value": str(value) if not isinstance(value, bytes) else value.hex(), "type": type_names.get(reg_type, f"UNKNOWN({reg_type})")})
                    i += 1
                except OSError:
                    break
            winreg.CloseKey(key)
        except FileNotFoundError:
            result["error"] = "Anahtar bulunamadi"
        except PermissionError:
            result["error"] = "Erisim engellendi"
        except Exception as e:
            result["error"] = str(e)
        return result

    @staticmethod
    def set_registry_value_manual(hive, path, name, value, value_type):
        hive_map = {"HKLM": winreg.HKEY_LOCAL_MACHINE, "HKCU": winreg.HKEY_CURRENT_USER, "HKCR": winreg.HKEY_CLASSES_ROOT, "HKU": winreg.HKEY_USERS}
        type_map = {"SZ": winreg.REG_SZ, "DWORD": winreg.REG_DWORD, "QWORD": winreg.REG_QWORD, "EXPAND_SZ": winreg.REG_EXPAND_SZ, "MULTI_SZ": winreg.REG_MULTI_SZ}
        hive_key = hive_map.get(hive.upper(), winreg.HKEY_CURRENT_USER)
        reg_type = type_map.get(value_type.upper(), winreg.REG_SZ)
        if reg_type == winreg.REG_DWORD:
            try:
                final_value = int(value, 16) if value.startswith("0x") else int(value)
            except ValueError:
                return {"success": False, "error": "Gecersiz DWORD degeri"}
        elif reg_type == winreg.REG_QWORD:
            try:
                final_value = int(value)
            except ValueError:
                return {"success": False, "error": "Gecersiz QWORD degeri"}
        else:
            final_value = value
        success = SystemUtils.set_registry_value(hive_key, path, name, final_value, reg_type)
        return {"success": success, "message": f"{path}\\{name} = {value}" if success else "Yazma hatasi"}

    @staticmethod
    def export_registry(path, output_file):
        success, _, err = SystemUtils.run_command(f'reg export "{path}" "{output_file}" /y', timeout=30)
        return {"success": success, "error": err}

    @staticmethod
    def get_startup_programs_detailed():
        programs = []
        reg_paths = [
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "HKCU"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "HKLM"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce", "HKCU-Once"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce", "HKLM-Once"),
        ]
        for hive, path, source in reg_paths:
            try:
                key = winreg.OpenKey(hive, path, 0, winreg.KEY_READ)
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                        exe_path = value.split('"')[1] if '"' in value else value.split()[0] if value else ""
                        exists = os.path.exists(exe_path) if exe_path else False
                        programs.append({"name": name, "command": value, "source": source, "path_exists": exists, "enabled": True})
                        i += 1
                    except OSError:
                        break
                winreg.CloseKey(key)
            except (FileNotFoundError, OSError):
                pass
        return programs

    @staticmethod
    def disable_startup_program(name, source):
        hive_map = {"HKCU": winreg.HKEY_CURRENT_USER, "HKLM": winreg.HKEY_LOCAL_MACHINE, "HKCU-Once": winreg.HKEY_CURRENT_USER, "HKLM-Once": winreg.HKEY_LOCAL_MACHINE}
        path_map = {"HKCU": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "HKLM": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "HKCU-Once": r"SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce", "HKLM-Once": r"SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce"}
        hive = hive_map.get(source)
        path = path_map.get(source)
        if hive and path:
            return SystemUtils.delete_registry_value(hive, path, name)
        return False

    @staticmethod
    def enable_startup_program(name, command, source):
        hive_map = {"HKCU": winreg.HKEY_CURRENT_USER, "HKLM": winreg.HKEY_LOCAL_MACHINE}
        path_map = {"HKCU": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "HKLM": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"}
        hive = hive_map.get(source.split("-")[0])
        path = path_map.get(source.split("-")[0])
        if hive and path:
            return SystemUtils.set_registry_value(hive, path, name, command, winreg.REG_SZ)
        return False

    @staticmethod
    def get_installed_apps():
        return SystemUtils.get_installed_programs()

    @staticmethod
    def uninstall_program(display_name):
        programs = SystemUtils.get_installed_programs()
        for prog in programs:
            if prog["name"] == display_name:
                uninstall_paths = [r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"]
                for base_path in uninstall_paths:
                    for hive in [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]:
                        try:
                            key = winreg.OpenKey(hive, base_path, 0, winreg.KEY_READ)
                            i = 0
                            while True:
                                try:
                                    subkey_name = winreg.EnumKey(key, i)
                                    subkey = winreg.OpenKey(key, subkey_name)
                                    try:
                                        name = winreg.QueryValueEx(subkey, "DisplayName")[0]
                                        if name == display_name:
                                            try:
                                                uninstall_str = winreg.QueryValueEx(subkey, "UninstallString")[0]
                                                winreg.CloseKey(subkey)
                                                winreg.CloseKey(key)
                                                success, _, err = SystemUtils.run_command(uninstall_str, timeout=300)
                                                return {"success": success, "message": err if not success else "Kaldirma baslatildi"}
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
        return {"success": False, "message": "Program bulunamadi veya kaldirma komutu yok"}

    @staticmethod
    def get_folder_size_report(root_path=None):
        if root_path is None:
            root_path = os.path.expandvars(r"%USERPROFILE%")
        report = []
        try:
            for item in os.listdir(root_path):
                full_path = os.path.join(root_path, item)
                if os.path.isdir(full_path):
                    size = SystemUtils.get_path_size(full_path)
                    report.append({"name": item, "path": full_path, "size": size, "size_formatted": SystemUtils.format_size(size)})
        except (PermissionError, OSError):
            pass
        return sorted(report, key=lambda x: x["size"], reverse=True)

    @staticmethod
    def find_large_files(root_path=None, min_size_mb=100, max_results=50):
        if root_path is None:
            root_path = os.path.expandvars(r"%USERPROFILE%")
        min_size = min_size_mb * 1024 * 1024
        large_files = []
        try:
            for dirpath, dirs, files in os.walk(root_path):
                depth = dirpath.replace(root_path, "").count(os.sep)
                if depth > 4:
                    dirs.clear()
                    continue
                dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('node_modules', '.git', 'AppData', 'Windows', '$Recycle.Bin')]
                for f in files:
                    fp = os.path.join(dirpath, f)
                    try:
                        size = os.path.getsize(fp)
                        if size >= min_size:
                            large_files.append({"name": f, "path": fp, "size": size, "size_formatted": SystemUtils.format_size(size), "modified": time.ctime(os.path.getmtime(fp))})
                    except (OSError, PermissionError):
                        pass
        except (PermissionError, OSError):
            pass
        return sorted(large_files, key=lambda x: x["size"], reverse=True)[:max_results]

    @staticmethod
    def system_restart(delay=0):
        success, _, _ = SystemUtils.run_command(f"shutdown /r /t {delay}", timeout=10)
        return success

    @staticmethod
    def system_shutdown(delay=0):
        success, _, _ = SystemUtils.run_command(f"shutdown /s /t {delay}", timeout=10)
        return success

    @staticmethod
    def system_sleep():
        success, _, _ = SystemUtils.run_command("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", timeout=10)
        return success

    @staticmethod
    def system_logoff():
        success, _, _ = SystemUtils.run_command("shutdown /l", timeout=10)
        return success

    @staticmethod
    def cancel_shutdown():
        success, _, _ = SystemUtils.run_command("shutdown /a", timeout=10)
        return success
