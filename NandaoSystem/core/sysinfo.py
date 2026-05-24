"""
NandaoSystem - Detayli Sistem Bilgileri (PARCA 6)
"""

import os
import platform
import socket
import uuid
import json
import psutil
import datetime

from .system_utils import SystemUtils


class SysInfoEngine:
    @staticmethod
    def get_full_system_info():
        info = {
            "os": SysInfoEngine.get_os_info(),
            "cpu": SysInfoEngine.get_cpu_info(),
            "memory": SysInfoEngine.get_memory_info(),
            "disks": SysInfoEngine.get_disk_info(),
            "network": SysInfoEngine.get_network_info(),
            "gpu": SysInfoEngine.get_gpu_info(),
            "motherboard": SysInfoEngine.get_motherboard_info(),
            "bios": SysInfoEngine.get_bios_info(),
            "battery": SysInfoEngine.get_battery_info(),
            "users": SysInfoEngine.get_user_info(),
        }
        return info

    @staticmethod
    def get_os_info():
        info = {
            "system": platform.system(), "release": platform.release(), "version": platform.version(),
            "build": "", "edition": "", "architecture": platform.architecture()[0], "machine": platform.machine(),
            "hostname": socket.gethostname(), "username": os.getenv("USERNAME", "Bilinmiyor"),
            "computer_name": os.getenv("COMPUTERNAME", "Bilinmiyor"), "windows_dir": os.getenv("WINDIR", r"C:\Windows"),
        }
        try:
            success, stdout, _ = SystemUtils.run_powershell(
                "Get-CimInstance Win32_OperatingSystem | Select-Object Caption, BuildNumber, OSArchitecture, InstallDate, LastBootUpTime | ConvertTo-Json", timeout=15
            )
            if success and stdout.strip():
                wmi = json.loads(stdout)
                info["full_name"] = wmi.get("Caption", "")
                info["build"] = wmi.get("BuildNumber", "")
                info["install_date"] = wmi.get("InstallDate", "")
                info["last_boot"] = wmi.get("LastBootUpTime", "")
        except Exception:
            pass
        return info

    @staticmethod
    def get_cpu_info():
        info = {
            "name": platform.processor(), "physical_cores": psutil.cpu_count(logical=False) or 0,
            "logical_cores": psutil.cpu_count(logical=True) or 0, "max_freq_mhz": 0,
            "current_freq_mhz": 0, "usage_percent": psutil.cpu_percent(interval=1),
            "per_cpu_percent": psutil.cpu_percent(interval=0.5, percpu=True),
        }
        try:
            freq = psutil.cpu_freq()
            if freq:
                info["max_freq_mhz"] = round(freq.max, 0)
                info["current_freq_mhz"] = round(freq.current, 0)
                info["min_freq_mhz"] = round(freq.min, 0)
        except Exception:
            pass
        try:
            success, stdout, _ = SystemUtils.run_powershell(
                "Get-CimInstance Win32_Processor | Select-Object Name, Manufacturer, NumberOfCores, SocketDesignation | ConvertTo-Json", timeout=15
            )
            if success and stdout.strip():
                wmi = json.loads(stdout)
                if isinstance(wmi, dict):
                    info["manufacturer"] = wmi.get("Manufacturer", "")
                    info["socket"] = wmi.get("SocketDesignation", "")
                    info["name"] = wmi.get("Name", info["name"])
        except Exception:
            pass
        return info

    @staticmethod
    def get_memory_info():
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()
        info = {
            "total": mem.total, "available": mem.available, "used": mem.used, "percent": mem.percent,
            "total_formatted": SystemUtils.format_size(mem.total),
            "available_formatted": SystemUtils.format_size(mem.available),
            "used_formatted": SystemUtils.format_size(mem.used),
            "swap_total": swap.total, "swap_used": swap.used, "swap_percent": swap.percent,
            "swap_formatted": SystemUtils.format_size(swap.total),
        }
        try:
            success, stdout, _ = SystemUtils.run_powershell(
                "Get-CimInstance Win32_PhysicalMemory | Select-Object Manufacturer, Capacity, Speed, MemoryType, DeviceLocator, PartNumber | ConvertTo-Json -Depth 2", timeout=15
            )
            if success and stdout.strip():
                wmi = json.loads(stdout)
                if isinstance(wmi, dict):
                    wmi = [wmi]
                dimms = []
                for stick in wmi:
                    dimms.append({
                        "manufacturer": stick.get("Manufacturer", "Bilinmiyor"),
                        "capacity": SystemUtils.format_size(stick.get("Capacity", 0)),
                        "speed": f"{stick.get('Speed', 0)} MHz",
                        "type": stick.get("MemoryType", ""), "slot": stick.get("DeviceLocator", ""),
                        "part": stick.get("PartNumber", ""),
                    })
                info["dimms"] = dimms
                info["slot_count"] = len(dimms)
        except Exception:
            pass
        return info

    @staticmethod
    def get_disk_info():
        disks = []
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disk_info = {
                    "device": partition.device, "mountpoint": partition.mountpoint,
                    "fstype": partition.fstype, "opts": partition.opts,
                    "total": usage.total, "used": usage.used, "free": usage.free, "percent": usage.percent,
                    "total_formatted": SystemUtils.format_size(usage.total),
                    "used_formatted": SystemUtils.format_size(usage.used),
                    "free_formatted": SystemUtils.format_size(usage.free),
                }
                try:
                    success, stdout, _ = SystemUtils.run_powershell(
                        f"Get-CimInstance Win32_DiskDrive | Where-Object {{$_.DeviceID -like '*{partition.device.rstrip(chr(58))}*'}} | Select-Object Model, MediaType, Size | ConvertTo-Json", timeout=10
                    )
                    if success and stdout.strip():
                        wmi = json.loads(stdout)
                        if isinstance(wmi, dict):
                            disk_info["model"] = wmi.get("Model", "")
                            disk_info["media_type"] = wmi.get("MediaType", "")
                except Exception:
                    pass
                disks.append(disk_info)
            except (PermissionError, OSError):
                pass
        return disks

    @staticmethod
    def get_network_info():
        info = {"hostname": socket.gethostname(), "interfaces": [], "public_ip": "", "mac_address": ""}
        for iface_name, addrs in psutil.net_if_addrs().items():
            iface = {"name": iface_name, "addresses": [], "mac": ""}
            for addr in addrs:
                if addr.family == socket.AF_INET:
                    iface["addresses"].append({"type": "IPv4", "address": addr.address, "netmask": addr.netmask})
                elif addr.family == socket.AF_INET6:
                    iface["addresses"].append({"type": "IPv6", "address": addr.address})
                elif addr.family == psutil.AF_LINK:
                    iface["mac"] = addr.address
            if iface["addresses"]:
                info["interfaces"].append(iface)
        info["mac_address"] = ':'.join(format(s, '02x') for s in uuid.getnode().to_bytes(6, 'big'))
        try:
            net_io = psutil.net_io_counters()
            info["bytes_sent"] = SystemUtils.format_size(net_io.bytes_sent)
            info["bytes_recv"] = SystemUtils.format_size(net_io.bytes_recv)
            info["packets_sent"] = net_io.packets_sent
            info["packets_recv"] = net_io.packets_recv
        except Exception:
            pass
        return info

    @staticmethod
    def get_gpu_info():
        gpus = []
        try:
            success, stdout, _ = SystemUtils.run_powershell(
                "Get-CimInstance Win32_VideoController | Select-Object Name, AdapterRAM, DriverVersion, VideoProcessor, CurrentHorizontalResolution, CurrentVerticalResolution, CurrentRefreshRate | ConvertTo-Json -Depth 2", timeout=15
            )
            if success and stdout.strip():
                data = json.loads(stdout)
                if isinstance(data, dict):
                    data = [data]
                for gpu in data:
                    gpus.append({
                        "name": gpu.get("Name", "Bilinmiyor"),
                        "vram": SystemUtils.format_size(gpu.get("AdapterRAM", 0)),
                        "driver": gpu.get("DriverVersion", ""),
                        "processor": gpu.get("VideoProcessor", ""),
                        "resolution": f"{gpu.get('CurrentHorizontalResolution', '?')}x{gpu.get('CurrentVerticalResolution', '?')}",
                        "refresh_rate": gpu.get("CurrentRefreshRate", ""),
                    })
        except Exception:
            pass
        return gpus

    @staticmethod
    def get_motherboard_info():
        info = {"manufacturer": "", "model": "", "chipset": ""}
        try:
            success, stdout, _ = SystemUtils.run_powershell("Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer, Product, Version | ConvertTo-Json", timeout=10)
            if success and stdout.strip():
                wmi = json.loads(stdout)
                info["manufacturer"] = wmi.get("Manufacturer", "")
                info["model"] = wmi.get("Product", "")
                info["version"] = wmi.get("Version", "")
        except Exception:
            pass
        return info

    @staticmethod
    def get_bios_info():
        info = {"manufacturer": "", "version": "", "date": ""}
        try:
            success, stdout, _ = SystemUtils.run_powershell("Get-CimInstance Win32_BIOS | Select-Object Manufacturer, SMBIOSBIOSVersion, ReleaseDate | ConvertTo-Json", timeout=10)
            if success and stdout.strip():
                wmi = json.loads(stdout)
                info["manufacturer"] = wmi.get("Manufacturer", "")
                info["version"] = wmi.get("SMBIOSBIOSVersion", "")
                info["date"] = wmi.get("ReleaseDate", "")
        except Exception:
            pass
        return info

    @staticmethod
    def get_battery_info():
        battery = psutil.sensors_battery()
        if battery:
            return {
                "percent": battery.percent, "power_plugged": battery.power_plugged,
                "time_left": str(battery.secsleft) if battery.secsleft != psutil.POWER_TIME_UNLIMITED else "Sinirsiz",
                "charging": battery.power_plugged,
            }
        return {"available": False}

    @staticmethod
    def get_user_info():
        info = {}
        try:
            success, stdout, _ = SystemUtils.run_powershell(
                "Get-CimInstance Win32_UserAccount | Where-Object {$_.LocalAccount -eq $true} | Select-Object Name, FullName, Disabled, SID | ConvertTo-Json -Depth 2", timeout=15
            )
            if success and stdout.strip():
                data = json.loads(stdout)
                if isinstance(data, dict):
                    data = [data]
                info["local_users"] = data
        except Exception:
            pass
        info["current_user"] = os.getenv("USERNAME", "")
        info["is_admin"] = SystemUtils.is_admin()
        return info

    @staticmethod
    def get_running_processes(sort_by="memory", limit=30):
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'memory_info', 'status']):
            try:
                pinfo = proc.info
                processes.append({
                    "pid": pinfo["pid"], "name": pinfo["name"],
                    "cpu": pinfo["cpu_percent"] or 0,
                    "memory_percent": round(pinfo["memory_percent"] or 0, 1),
                    "memory_mb": round((pinfo["memory_info"].rss if pinfo["memory_info"] else 0) / (1024*1024), 1),
                    "status": pinfo["status"],
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        if sort_by == "memory":
            processes.sort(key=lambda x: x["memory_percent"], reverse=True)
        elif sort_by == "cpu":
            processes.sort(key=lambda x: x["cpu"], reverse=True)
        elif sort_by == "name":
            processes.sort(key=lambda x: x["name"].lower())
        return processes[:limit]

    @staticmethod
    def get_boot_time():
        boot_time = psutil.boot_time()
        boot_dt = datetime.datetime.fromtimestamp(boot_time)
        uptime = datetime.datetime.now() - boot_dt
        return {
            "boot_time": boot_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "uptime_seconds": uptime.total_seconds(),
            "uptime_formatted": str(uptime).split('.')[0],
            "days": uptime.days, "hours": uptime.seconds // 3600,
            "minutes": (uptime.seconds % 3600) // 60,
        }

    @staticmethod
    def get_realtime_metrics():
        return {
            "cpu_percent": psutil.cpu_percent(interval=0.5),
            "cpu_per_core": psutil.cpu_percent(interval=0.3, percpu=True),
            "memory_percent": psutil.virtual_memory().percent,
            "memory_used_gb": round(psutil.virtual_memory().used / (1024**3), 2),
            "memory_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
            "process_count": len(psutil.pids()),
        }

    @staticmethod
    def get_power_info():
        info = {}
        try:
            success, stdout, _ = SystemUtils.run_powershell("powercfg /getactivescheme", timeout=10)
            if success:
                info["active_plan"] = stdout.strip()
        except Exception:
            pass
        battery = psutil.sensors_battery()
        if battery:
            info["battery_percent"] = battery.percent
            info["plugged_in"] = battery.power_plugged
        return info
