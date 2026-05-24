"""
NandaoSystem - Yapılandırma Dosyası
Renkler, sabitler, ayarlar ve GUID'ler
"""

import os
import sys

# ─────────────────────────────────────────────
# UYGULAMA BİLGİLERİ
# ─────────────────────────────────────────────
APP_NAME = "NandaoSystem"
APP_VERSION = "2.0.0"
APP_AUTHOR = "Nandao"
APP_WIDTH = 1100
APP_HEIGHT = 720

# ─────────────────────────────────────────────
# RENK PALETİ (Koyu Tema)
# ─────────────────────────────────────────────
class Colors:
    # Ana arka plan
    BG_DARK       = "#0a0a0f"
    BG_MAIN       = "#0f1117"
    BG_CARD       = "#161923"
    BG_CARD_HOVER = "#1c2030"
    BG_INPUT      = "#1a1e2e"

    # Kenarlıklar
    BORDER        = "#2a2e3e"
    BORDER_LIGHT  = "#3a3f55"

    # Ana renkler (Accent)
    ACCENT        = "#6c5ce7"
    ACCENT_LIGHT  = "#a29bfe"
    ACCENT_DARK   = "#4834d4"
    ACCENT_GLOW   = "#6c5ce722"

    # Durum renkleri
    SUCCESS       = "#00d2a0"
    SUCCESS_BG    = "#00d2a015"
    WARNING       = "#feca57"
    WARNING_BG    = "#feca5715"
    DANGER        = "#ff6b6b"
    DANGER_BG     = "#ff6b6b15"
    INFO          = "#48dbfb"
    INFO_BG       = "#48dbfb15"

    # Metin renkleri
    TEXT          = "#e8e8ef"
    TEXT_SECONDARY= "#8b8fa3"
    TEXT_DIM      = "#555873"
    TEXT_WHITE    = "#ffffff"

    # Sidebar
    SIDEBAR       = "#0c0e14"
    SIDEBAR_ACTIVE= "#161923"
    SIDEBAR_HOVER = "#111420"

    # Progress Bar
    PROGRESS_BG   = "#1e2235"
    PROGRESS_FG   = "#6c5ce7"

    # Grafik
    CHART_1       = "#6c5ce7"
    CHART_2       = "#00d2a0"
    CHART_3       = "#ff6b6b"
    CHART_4       = "#feca57"

# ─────────────────────────────────────────────
# FONT AYARLARI
# ─────────────────────────────────────────────
class Fonts:
    FAMILY = "Segoe UI"
    FAMILY_MONO = "Consolas"
    SIZE_TITLE    = 18
    SIZE_HEADING  = 14
    SIZE_NORMAL   = 11
    SIZE_SMALL    = 9
    SIZE_ICON     = 16
    SIZE_BIG_ICON = 28

# ─────────────────────────────────────────────
# TEMİZLEME HEDEFLERİ - Dosya Uzantıları
# ─────────────────────────────────────────────
JUNK_EXTENSIONS = [
    ".tmp", ".log", ".bak", ".old", ".dmp",
    ".cache", ".chk", ".gid", ".wbk", ".xlk",
    ".thumbs.db", ".ds_store"
]

BROWSER_CACHE_PATHS = {
    "Chrome":  os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Cache"),
    "Edge":    os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Cache"),
    "Firefox": os.path.expandvars(r"%LOCALAPPDATA%\Mozilla\Firefox\Profiles"),
    "Opera":   os.path.expandvars(r"%APPDATA%\Opera Software\Opera Stable\Cache"),
}

# ─────────────────────────────────────────────
# WINDOWS TEMİZLEME HEDEFLERİ
# ─────────────────────────────────────────────
WINDOWS_TEMP_PATHS = [
    os.path.expandvars(r"%TEMP%"),
    os.path.expandvars(r"%SYSTEMROOT%\Temp"),
    os.path.expandvars(r"%SYSTEMROOT%\Prefetch"),
    os.path.expandvars(r"%LOCALAPPDATA%\Temp"),
]

WINDOWS_UPDATE_CLEANUP = [
    os.path.expandvars(r"%SYSTEMROOT%\SoftwareDistribution\Download"),
    os.path.expandvars(r"%SYSTEMROOT%\SoftwareDistribution\DataStore\Logs"),
]

RECYCLE_BIN_GUID = "::{645FF040-5081-101B-9F08-00AA002F954E}"

# ─────────────────────────────────────────────
# WINDOWS SERVİS GUID'LERİ
# ─────────────────────────────────────────────
class ServiceGUIDs:
    """Yaygın Windows servis GUID ve isimleri"""
    WINDOWS_UPDATE    = "wuauserv"
    WINDOWS_SEARCH    = "WSearch"
    WINDOWS_DEFENDER  = "WinDefend"
    SYSPMAIN          = "SysMain"       # Superfetch
    DIAGNOSTICS       = "DiagTrack"     # Telemetry
    PRINT_SPOOLER     = "Spooler"
    BLUETOOTH         = "bthserv"
    WINDOWS_FIREWALL  = "mpssvc"
    BITS              = "BITS"
    WINDOWS_ERROR_REP = "WerSvc"
    TOUCH_KEYBOARD    = "TabletInputService"
    FAX               = "Fax"
    XBOX_LIVE_AUTH    = "XblAuthManager"
    XBOX_LIVE_NET     = "XblGameSave"
    XBOX_ACCESS       = "XboxGipSvc"
    ONE_SYNC          = "OneSyncSvc"
    CONTACTS          = "PimIndexMaintenanceSvc"

# ─────────────────────────────────────────────
# REGISTRY YOLLARI
# ─────────────────────────────────────────────
class RegistryPaths:
    WINDOWS_EXPLORER  = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects"
    TELEMETRY         = r"SOFTWARE\Policies\Microsoft\Windows\DataCollection"
    CORTANA           = r"SOFTWARE\Policies\Microsoft\Windows\Windows Search"
    GAME_BAR          = r"SOFTWARE\Microsoft\Windows\CurrentVersion\GameDVR"
    GAME_MODE         = r"SOFTWARE\Microsoft\GameBar"
    POWER_PLAN        = r"SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes"
    STARTUP_RUN       = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
    STARTUP_RUNONCE   = r"SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce"
    UNINSTALL         = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    NETWORK_THROTTLE  = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
    NTFS_TUNING       = r"SYSTEM\CurrentControlSet\Control\FileSystem"
    PRIVACY_CAMERA    = r"SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\webcam"
    PRIVACY_MIC       = r"SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"
    WINDOWS_DEFENDER_POL = r"SOFTWARE\Policies\Microsoft\Windows Defender"

# ─────────────────────────────────────────────
# DNS SUNUCULARI
# ─────────────────────────────────────────────
DNS_SERVERS = {
    "Cloudflare":  ("1.1.1.1", "1.0.0.1"),
    "Google":      ("8.8.8.8", "8.8.4.4"),
    "OpenDNS":     ("208.67.222.222", "208.67.220.220"),
    "Quad9":       ("9.9.9.9", "149.112.112.112"),
    "AdGuard":     ("94.140.14.14", "94.140.15.15"),
    "Yandex":      ("77.88.8.8", "77.88.8.1"),
    "Türk Telekom":("195.175.39.39", "195.175.39.40"),
}

# ─────────────────────────────────────────────
# GÜVENLİK - ENGELLENECEK TELEMETRİ HOSTLARI
# ─────────────────────────────────────────────
TELEMETRY_HOSTS = [
    "vortex.data.microsoft.com",
    "vortex-win.data.microsoft.com",
    "telecommand.telemetry.microsoft.com",
    "telemetry.microsoft.com",
    "oca.telemetry.microsoft.com",
    "sqm.telemetry.microsoft.com",
    "watson.telemetry.microsoft.com",
    "settings-sandbox.data.microsoft.com",
    "survey.watson.microsoft.com",
    "watson.live.com",
    "statsfe2.ws.microsoft.com",
    "corpext.msitadfs.glbdns2.microsoft.com",
    "compatexchange.cloudapp.net",
    "cs1.wpc.v0cdn.net",
    "diagnostics.support.microsoft.com",
    "feedback.microsoft-hohm.com",
    "feedback.search.microsoft.com",
    "feedback.windows.com",
    "redir.metaservices.microsoft.com",
    "services.wes.df.telemetry.microsoft.com",
    "settings.data.microsoft.com",
    "spynet2.microsoft.com",
    "spynetalt.microsoft.com",
]

# ─────────────────────────────────────────────
# SAYFA / SEKME İSİMLERİ
# ─────────────────────────────────────────────
PAGES = {
    "dashboard":  "Kontrol Paneli",
    "scanner":    "Sistem Tarama",
    "cleaner":    "Dosya Temizleme",
    "performance":"Performans",
    "security":   "Güvenlik",
    "updates":    "Güncellemeler",
    "tools":      "Araçlar",
    "sysinfo":    "Sistem Bilgisi",
    "settings":   "Ayarlar",
}

# ─────────────────────────────────────────────
# DASHBOARD METRİK RENK EŞİKLERİ
# ─────────────────────────────────────────────
METRIC_THRESHOLDS = {
    "cpu":    {"good": 40, "warn": 70, "crit": 90},
    "ram":    {"good": 50, "warn": 75, "crit": 90},
    "disk":   {"good": 60, "warn": 80, "crit": 95},
    "temp":   {"good": 55, "warn": 75, "crit": 90},
}
