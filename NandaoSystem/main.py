"""
NandaoSystem - Ana Program ve GUI
Sistem Iyilestirici ve Hizlandirici
"""

import os
import sys
import threading
import time
import importlib
import importlib.util

# ═══════════════════════════════════════════════════════
# PYINSTALLER UYUMLU YOL AYARI
# ═══════════════════════════════════════════════════════
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
    if hasattr(sys, '_MEIPASS'):
        BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


def load_module(name, filepath):
    """Modulu dosya yolundan yukle - PyInstaller uyumlu"""
    spec = importlib.util.spec_from_file_location(name, filepath)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# ═══════════════════════════════════════════════════════
# MODULLERI YUKLE
# ═══════════════════════════════════════════════════════

# config
config_path = os.path.join(BASE_DIR, "config.py")
if not os.path.exists(config_path):
    # PyInstaller bazen _internal klasorune koyar
    alt = os.path.join(BASE_DIR, "_internal", "config.py")
    if os.path.exists(alt):
        config_path = alt

config_mod = load_module("config", config_path)
APP_NAME = config_mod.APP_NAME
APP_VERSION = config_mod.APP_VERSION
APP_AUTHOR = config_mod.APP_AUTHOR
APP_WIDTH = config_mod.APP_WIDTH
APP_HEIGHT = config_mod.APP_HEIGHT
Colors = config_mod.Colors
Fonts = config_mod.Fonts
PAGES = config_mod.PAGES
DNS_SERVERS = config_mod.DNS_SERVERS

# core modulleri
core_dir = os.path.join(BASE_DIR, "core")
if not os.path.isdir(core_dir):
    alt_core = os.path.join(BASE_DIR, "_internal", "core")
    if os.path.isdir(alt_core):
        core_dir = alt_core

# core paketi olarak yukle
core_init = os.path.join(core_dir, "__init__.py")
if os.path.exists(core_init):
    load_module("core", core_init)

system_utils_mod = load_module("core.system_utils", os.path.join(core_dir, "system_utils.py"))
scanner_mod = load_module("core.scanner", os.path.join(core_dir, "scanner.py"))
cleaner_mod = load_module("core.cleaner", os.path.join(core_dir, "cleaner.py"))
performance_mod = load_module("core.performance", os.path.join(core_dir, "performance.py"))
security_mod = load_module("core.security", os.path.join(core_dir, "security.py"))
updates_mod = load_module("core.updates", os.path.join(core_dir, "updates.py"))
tools_mod = load_module("core.tools", os.path.join(core_dir, "tools.py"))
sysinfo_mod = load_module("core.sysinfo", os.path.join(core_dir, "sysinfo.py"))

SystemUtils = system_utils_mod.SystemUtils
ScannerEngine = scanner_mod.ScannerEngine
CleanerEngine = cleaner_mod.CleanerEngine
PerformanceEngine = performance_mod.PerformanceEngine
SecurityEngine = security_mod.SecurityEngine
UpdatesEngine = updates_mod.UpdatesEngine
ToolsEngine = tools_mod.ToolsEngine
SysInfoEngine = sysinfo_mod.SysInfoEngine

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import psutil


class NandaoApp:
    """Ana Uygulama Sinifi"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title(f"{APP_NAME} v{APP_VERSION}")
        self.root.geometry(f"{APP_WIDTH}x{APP_HEIGHT}")
        self.root.configure(bg=Colors.BG_DARK)
        self.root.resizable(True, True)
        self.root.minsize(900, 600)

        self.scanner = ScannerEngine()
        self.cleaner = CleanerEngine()
        self.performance = PerformanceEngine()
        self.security = SecurityEngine()
        self.updates = UpdatesEngine()
        self.tools = ToolsEngine()
        self.sysinfo = SysInfoEngine()

        self.current_page = "dashboard"
        self.sidebar_buttons = {}
        self.page_frames = {}

        self._setup_styles()
        self._create_layout()
        self._build_sidebar()
        self._build_pages()
        self._show_page("dashboard")
        self.root.after(500, self._init_dashboard)

    def run(self):
        self.root.mainloop()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Custom.Horizontal.TProgressbar",
                         background=Colors.ACCENT, troughcolor=Colors.PROGRESS_BG,
                         borderwidth=0, lightcolor=Colors.ACCENT, darkcolor=Colors.ACCENT)
        style.configure("Custom.Treeview",
                         background=Colors.BG_CARD, foreground=Colors.TEXT,
                         fieldbackground=Colors.BG_CARD, borderwidth=0,
                         rowheight=28, font=(Fonts.FAMILY, Fonts.SIZE_SMALL))
        style.configure("Custom.Treeview.Heading",
                         background=Colors.BG_CARD_HOVER, foreground=Colors.TEXT_SECONDARY,
                         borderwidth=0, font=(Fonts.FAMILY, Fonts.SIZE_SMALL, "bold"))
        style.map("Custom.Treeview",
                   background=[("selected", Colors.ACCENT_DARK)],
                   foreground=[("selected", Colors.TEXT_WHITE)])

    def _create_layout(self):
        self.sidebar = tk.Frame(self.root, bg=Colors.SIDEBAR, width=220)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        self.content_area = tk.Frame(self.root, bg=Colors.BG_MAIN)
        self.content_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.topbar = tk.Frame(self.content_area, bg=Colors.BG_DARK, height=50)
        self.topbar.pack(fill=tk.X)
        self.topbar.pack_propagate(False)

        self.page_title = tk.Label(self.topbar, text="Kontrol Paneli",
                                    bg=Colors.BG_DARK, fg=Colors.TEXT,
                                    font=(Fonts.FAMILY, Fonts.SIZE_HEADING, "bold"))
        self.page_title.pack(side=tk.LEFT, padx=20, pady=10)

        admin_text = "Yonetici" if SystemUtils.is_admin() else "Standart Kullanici"
        admin_color = Colors.SUCCESS if SystemUtils.is_admin() else Colors.WARNING
        tk.Label(self.topbar, text=admin_text, bg=Colors.BG_DARK, fg=admin_color,
                 font=(Fonts.FAMILY, Fonts.SIZE_SMALL)).pack(side=tk.RIGHT, padx=20)
        tk.Label(self.topbar, text=f"v{APP_VERSION}", bg=Colors.BG_DARK, fg=Colors.TEXT_DIM,
                 font=(Fonts.FAMILY_MONO, Fonts.SIZE_SMALL)).pack(side=tk.RIGHT, padx=5)

        self.pages_container = tk.Frame(self.content_area, bg=Colors.BG_MAIN)
        self.pages_container.pack(fill=tk.BOTH, expand=True)

    def _build_sidebar(self):
        logo_frame = tk.Frame(self.sidebar, bg=Colors.SIDEBAR, height=80)
        logo_frame.pack(fill=tk.X, pady=(10, 20))
        logo_frame.pack_propagate(False)
        tk.Label(logo_frame, text="NandaoSystem", bg=Colors.SIDEBAR, fg=Colors.ACCENT_LIGHT,
                 font=(Fonts.FAMILY, 16, "bold")).pack(pady=(15, 0))
        tk.Label(logo_frame, text="Sistem Iyilestirici", bg=Colors.SIDEBAR, fg=Colors.TEXT_DIM,
                 font=(Fonts.FAMILY, Fonts.SIZE_SMALL)).pack()
        tk.Frame(self.sidebar, bg=Colors.BORDER, height=1).pack(fill=tk.X, padx=15, pady=5)

        menu_items = [
            ("dashboard",   "📊", "Kontrol Paneli"),
            ("scanner",     "🔍", "Sistem Tarama"),
            ("cleaner",     "🗑️", "Dosya Temizleme"),
            ("performance", "⚡", "Performans"),
            ("security",    "🛡", "Guvenlik"),
            ("updates",     "🔄", "Guncellemeler"),
            ("tools",       "🔧", "Araclar"),
            ("sysinfo",     "💻", "Sistem Bilgisi"),
        ]

        for page_id, icon, label in menu_items:
            btn_frame = tk.Frame(self.sidebar, bg=Colors.SIDEBAR, cursor="hand2")
            btn_frame.pack(fill=tk.X, padx=8, pady=1)
            indicator = tk.Frame(btn_frame, bg=Colors.SIDEBAR, width=3)
            indicator.pack(side=tk.LEFT, fill=tk.Y)
            inner = tk.Frame(btn_frame, bg=Colors.SIDEBAR)
            inner.pack(fill=tk.X, padx=5, pady=6)
            icon_label = tk.Label(inner, text=icon, bg=Colors.SIDEBAR, fg=Colors.TEXT_SECONDARY,
                                   font=(Fonts.FAMILY, Fonts.SIZE_ICON), width=2)
            icon_label.pack(side=tk.LEFT, padx=(5, 8))
            text_label = tk.Label(inner, text=label, bg=Colors.SIDEBAR, fg=Colors.TEXT_SECONDARY,
                                   font=(Fonts.FAMILY, Fonts.SIZE_NORMAL), anchor="w")
            text_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

            widgets = [btn_frame, inner, icon_label, text_label]
            for w in widgets:
                w.bind("<Button-1>", lambda e, p=page_id: self._show_page(p))
                w.bind("<Enter>", lambda e, w=widgets: self._sidebar_hover(w, True))
                w.bind("<Leave>", lambda e, w=widgets, p=page_id: self._sidebar_hover(w, False, p))
            self.sidebar_buttons[page_id] = {"frame": btn_frame, "indicator": indicator,
                                              "inner": inner, "icon": icon_label, "text": text_label}

    def _sidebar_hover(self, widgets, entering, page_id=None):
        if page_id and page_id == self.current_page:
            return
        bg = Colors.SIDEBAR_HOVER if entering else Colors.SIDEBAR
        fg = Colors.TEXT if entering else Colors.TEXT_SECONDARY
        widgets[0].configure(bg=bg)
        widgets[1].configure(bg=bg)
        widgets[2].configure(bg=bg, fg=fg if entering else Colors.TEXT_SECONDARY)
        widgets[3].configure(bg=bg, fg=fg if entering else Colors.TEXT_SECONDARY)

    def _update_sidebar_selection(self):
        for pid, widgets in self.sidebar_buttons.items():
            if pid == self.current_page:
                widgets["indicator"].configure(bg=Colors.ACCENT)
                widgets["frame"].configure(bg=Colors.SIDEBAR_ACTIVE)
                widgets["inner"].configure(bg=Colors.SIDEBAR_ACTIVE)
                widgets["icon"].configure(bg=Colors.SIDEBAR_ACTIVE, fg=Colors.ACCENT_LIGHT)
                widgets["text"].configure(bg=Colors.SIDEBAR_ACTIVE, fg=Colors.TEXT_WHITE)
            else:
                widgets["indicator"].configure(bg=Colors.SIDEBAR)
                widgets["frame"].configure(bg=Colors.SIDEBAR)
                widgets["inner"].configure(bg=Colors.SIDEBAR)
                widgets["icon"].configure(bg=Colors.SIDEBAR, fg=Colors.TEXT_SECONDARY)
                widgets["text"].configure(bg=Colors.SIDEBAR, fg=Colors.TEXT_SECONDARY)

    def _show_page(self, page_id):
        self.current_page = page_id
        self._update_sidebar_selection()
        self.page_title.configure(text=PAGES.get(page_id, page_id))
        for frame in self.page_frames.values():
            frame.pack_forget()
        if page_id in self.page_frames:
            self.page_frames[page_id].pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

    def _build_pages(self):
        self._build_dashboard_page()
        self._build_scanner_page()
        self._build_cleaner_page()
        self._build_performance_page()
        self._build_security_page()
        self._build_updates_page()
        self._build_tools_page()
        self._build_sysinfo_page()

    def _card(self, parent, title="", **kwargs):
        frame = tk.Frame(parent, bg=Colors.BG_CARD, highlightbackground=Colors.BORDER, highlightthickness=1, **kwargs)
        if title:
            tk.Label(frame, text=title, bg=Colors.BG_CARD, fg=Colors.TEXT,
                     font=(Fonts.FAMILY, Fonts.SIZE_NORMAL, "bold"), anchor="w").pack(fill=tk.X, padx=15, pady=(12, 5))
        return frame

    def _metric_card(self, parent, title, value="--", color=Colors.ACCENT):
        frame = tk.Frame(parent, bg=Colors.BG_CARD, highlightbackground=Colors.BORDER, highlightthickness=1)
        tk.Label(frame, text=title, bg=Colors.BG_CARD, fg=Colors.TEXT_SECONDARY,
                 font=(Fonts.FAMILY, Fonts.SIZE_SMALL)).pack(pady=(10, 0))
        tk.Label(frame, text=value, bg=Colors.BG_CARD, fg=color,
                 font=(Fonts.FAMILY, 22, "bold")).pack(pady=(0, 10))
        return frame

    def _action_button(self, parent, text, command, color=Colors.ACCENT, **kwargs):
        return tk.Button(parent, text=text, command=command, bg=color, fg=Colors.TEXT_WHITE,
                          font=(Fonts.FAMILY, Fonts.SIZE_NORMAL, "bold"), relief=tk.FLAT, cursor="hand2",
                          activebackground=Colors.ACCENT_LIGHT, activeforeground=Colors.TEXT_WHITE,
                          padx=20, pady=8, **kwargs)

    # ─── DASHBOARD ─────────────────────────────────────

    def _build_dashboard_page(self):
        page = tk.Frame(self.pages_container, bg=Colors.BG_MAIN)
        self.page_frames["dashboard"] = page

        metrics_frame = tk.Frame(page, bg=Colors.BG_MAIN)
        metrics_frame.pack(fill=tk.X, pady=(0, 10))
        self.dash_cpu = self._metric_card(metrics_frame, "CPU", "--%", Colors.CHART_1)
        self.dash_cpu.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        self.dash_ram = self._metric_card(metrics_frame, "RAM", "--%", Colors.CHART_2)
        self.dash_ram.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        self.dash_disk = self._metric_card(metrics_frame, "Disk", "--%", Colors.CHART_3)
        self.dash_disk.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        self.dash_process = self._metric_card(metrics_frame, "Islemler", "--", Colors.CHART_4)
        self.dash_process.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))

        actions_card = self._card(page, "Hizli Aksiyonlar")
        actions_card.pack(fill=tk.X, pady=(0, 10))
        actions_inner = tk.Frame(actions_card, bg=Colors.BG_CARD)
        actions_inner.pack(fill=tk.X, padx=15, pady=(0, 15))
        for text, cmd, color in [("Hizli Tarama", self._quick_scan, Colors.ACCENT),
                                   ("Hizli Temizlik", self._quick_clean, Colors.SUCCESS),
                                   ("Oyun Modu", self._toggle_game_mode, Colors.WARNING),
                                   ("RAM Optimizasyon", self._optimize_ram, Colors.INFO)]:
            self._action_button(actions_inner, text, cmd, color).pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)

        log_card = self._card(page, "Sistem Gunlugu")
        log_card.pack(fill=tk.BOTH, expand=True)
        self.dash_log = scrolledtext.ScrolledText(log_card, bg=Colors.BG_INPUT, fg=Colors.TEXT,
                                                    font=(Fonts.FAMILY_MONO, Fonts.SIZE_SMALL),
                                                    relief=tk.FLAT, height=10, wrap=tk.WORD, insertbackground=Colors.ACCENT)
        self.dash_log.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        self.dash_log.configure(state=tk.DISABLED)

    def _init_dashboard(self):
        self._log_dashboard(f"[{APP_NAME} v{APP_VERSION}] Uygulama baslatildi")
        self._log_dashboard(f"Yetki: {'Yonetici' if SystemUtils.is_admin() else 'Standart'}")
        self._update_dashboard_metrics()
        boot = SysInfoEngine.get_boot_time()
        self._log_dashboard(f"Acilis: {boot['boot_time']} | Sure: {boot['uptime_formatted']}")

    def _update_dashboard_metrics(self):
        try:
            cpu = psutil.cpu_percent(interval=0.3)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage("C:\\")
            procs = len(psutil.pids())
            self.dash_cpu.winfo_children()[1].configure(text=f"%{cpu:.0f}")
            self.dash_ram.winfo_children()[1].configure(text=f"%{mem.percent:.0f}")
            self.dash_disk.winfo_children()[1].configure(text=f"%{disk.percent:.0f}")
            self.dash_process.winfo_children()[1].configure(text=str(procs))
        except Exception:
            pass
        self.root.after(2000, self._update_dashboard_metrics)

    def _log_dashboard(self, message):
        self.dash_log.configure(state=tk.NORMAL)
        self.dash_log.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {message}\n")
        self.dash_log.see(tk.END)
        self.dash_log.configure(state=tk.DISABLED)

    def _quick_scan(self):
        self._show_page("scanner")

    def _quick_clean(self):
        def _run():
            result = self.cleaner.clean_temp_files()
            self.root.after(0, lambda: messagebox.showinfo("Tamamlandi", result.summary))
        threading.Thread(target=_run, daemon=True).start()
        self._log_dashboard("Hizli temizlik baslatildi")

    def _toggle_game_mode(self):
        if not self.performance.game_mode_active:
            def _run():
                result = self.performance.enable_game_mode()
                self.root.after(0, lambda: self._log_dashboard(f"Oyun modu acildi: {len(result['applied'])} ayar"))
            threading.Thread(target=_run, daemon=True).start()
        else:
            def _run():
                self.performance.disable_game_mode()
                self.root.after(0, lambda: self._log_dashboard("Oyun modu kapatildi"))
            threading.Thread(target=_run, daemon=True).start()

    def _optimize_ram(self):
        def _run():
            result = self.performance.optimize_ram()
            self.root.after(0, lambda: self._log_dashboard(f"RAM: {result['available_formatted']} bos / %{result['percent_used']}"))
        threading.Thread(target=_run, daemon=True).start()

    # ─── SCANNER ───────────────────────────────────────

    def _build_scanner_page(self):
        page = tk.Frame(self.pages_container, bg=Colors.BG_MAIN)
        self.page_frames["scanner"] = page
        btn_frame = tk.Frame(page, bg=Colors.BG_MAIN)
        btn_frame.pack(fill=tk.X, pady=(0, 10))
        self._action_button(btn_frame, "Tam Tarama", self._start_full_scan, Colors.ACCENT).pack(side=tk.LEFT, padx=5)
        self._action_button(btn_frame, "Hizli Tarama", self._quick_scan_action, Colors.INFO).pack(side=tk.LEFT, padx=5)
        self._action_button(btn_frame, "Durdur", self._cancel_scan, Colors.DANGER).pack(side=tk.LEFT, padx=5)

        progress_frame = tk.Frame(page, bg=Colors.BG_CARD, highlightbackground=Colors.BORDER, highlightthickness=1)
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        self.scan_progress_label = tk.Label(progress_frame, text="Tarama bekleniyor...", bg=Colors.BG_CARD,
                                              fg=Colors.TEXT_SECONDARY, font=(Fonts.FAMILY, Fonts.SIZE_SMALL), anchor="w")
        self.scan_progress_label.pack(fill=tk.X, padx=15, pady=(10, 5))
        self.scan_progress = ttk.Progressbar(progress_frame, style="Custom.Horizontal.TProgressbar", mode="determinate")
        self.scan_progress.pack(fill=tk.X, padx=15, pady=(0, 10))

        result_card = self._card(page, "Tarama Sonuclari")
        result_card.pack(fill=tk.BOTH, expand=True)
        self.scan_tree = ttk.Treeview(result_card, columns=("category", "size", "risk", "description"),
                                        show="tree headings", style="Custom.Treeview", height=15)
        self.scan_tree.heading("#0", text="Dosya/Yol")
        self.scan_tree.heading("category", text="Kategori")
        self.scan_tree.heading("size", text="Boyut")
        self.scan_tree.heading("risk", text="Risk")
        self.scan_tree.heading("description", text="Aciklama")
        self.scan_tree.column("#0", width=300)
        self.scan_tree.column("category", width=120)
        self.scan_tree.column("size", width=100)
        self.scan_tree.column("risk", width=80)
        self.scan_tree.column("description", width=200)
        scrollbar = ttk.Scrollbar(result_card, orient=tk.VERTICAL, command=self.scan_tree.yview)
        self.scan_tree.configure(yscrollcommand=scrollbar.set)
        self.scan_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 15), pady=(0, 15))
        self._action_button(page, "Secilenleri Temizle", self._clean_scan_results, Colors.SUCCESS).pack(fill=tk.X, pady=(5, 0))

    def _start_full_scan(self):
        for item in self.scan_tree.get_children():
            self.scan_tree.delete(item)
        def progress_cb(current, total, desc):
            self.root.after(0, lambda: self.scan_progress_label.configure(text=desc))
            self.root.after(0, lambda: self.scan_progress.configure(value=(current / total) * 100))
        def scan_thread():
            self.scanner.set_callbacks(progress_cb=progress_cb)
            result = self.scanner.full_scan()
            self.root.after(0, lambda: self._display_scan_results(result))
        threading.Thread(target=scan_thread, daemon=True).start()
        self._log_dashboard("Tam tarama baslatildi")

    def _quick_scan_action(self):
        for item in self.scan_tree.get_children():
            self.scan_tree.delete(item)
        def scan_thread():
            result = self.scanner.quick_scan()
            self.root.after(0, lambda: self._display_scan_results(result))
        threading.Thread(target=scan_thread, daemon=True).start()

    def _cancel_scan(self):
        self.scanner.cancel_scan()

    def _display_scan_results(self, result):
        for item in self.scan_tree.get_children():
            self.scan_tree.delete(item)
        for item in result.items:
            filename = os.path.basename(item["path"]) if os.path.exists(item["path"]) else item["path"]
            self.scan_tree.insert("", tk.END, text=filename,
                                    values=(item["category"], SystemUtils.format_size(item["size"]), item["risk"], item["description"]))
        self.scan_progress_label.configure(text=f"Tamamlandi: {result.total_count} oge | {SystemUtils.format_size(result.total_size)} | {result.duration:.1f}s")
        self.scan_progress.configure(value=100)
        self._log_dashboard(f"Tarama: {result.total_count} oge, {SystemUtils.format_size(result.total_size)}")

    def _clean_scan_results(self):
        selected = self.scan_tree.selection()
        if not selected:
            messagebox.showinfo("Bilgi", "Lutfen oge secin")
            return
        items = [{"path": self.scan_tree.item(s, "text"), "category": self.scan_tree.item(s, "values")[0]} for s in selected]
        if messagebox.askyesno("Onay", f"{len(items)} oge temizlenecek?"):
            def _run():
                result = self.cleaner.clean_selected_items(items)
                self.root.after(0, lambda: messagebox.showinfo("Tamamlandi", result.summary))
            threading.Thread(target=_run, daemon=True).start()

    # ─── CLEANER ───────────────────────────────────────

    def _build_cleaner_page(self):
        page = tk.Frame(self.pages_container, bg=Colors.BG_MAIN)
        self.page_frames["cleaner"] = page
        for title, desc, cmd in [("Gecici Dosyalar", "Windows temp", self._clean_temp),
                                   ("Tarayici Onbellegi", "Chrome, Edge, Firefox", self._clean_browser),
                                   ("Cop Kutusu", "Geri donusum kutusu", self._clean_recycle),
                                   ("Windows Update", "Guncelleme kalintilari", self._clean_wupdate)]:
            card = self._card(page)
            card.pack(fill=tk.X, pady=3)
            inner = tk.Frame(card, bg=Colors.BG_CARD)
            inner.pack(fill=tk.X, padx=15, pady=10)
            info = tk.Frame(inner, bg=Colors.BG_CARD)
            info.pack(side=tk.LEFT, fill=tk.X, expand=True)
            tk.Label(info, text=title, bg=Colors.BG_CARD, fg=Colors.TEXT, font=(Fonts.FAMILY, Fonts.SIZE_NORMAL, "bold")).pack(anchor="w")
            tk.Label(info, text=desc, bg=Colors.BG_CARD, fg=Colors.TEXT_SECONDARY, font=(Fonts.FAMILY, Fonts.SIZE_SMALL)).pack(anchor="w")
            self._action_button(inner, "Temizle", cmd, Colors.DANGER).pack(side=tk.RIGHT, padx=5)

        manual_card = self._card(page, "Manuel Temizlik")
        manual_card.pack(fill=tk.X, pady=(15, 5))
        manual_inner = tk.Frame(manual_card, bg=Colors.BG_CARD)
        manual_inner.pack(fill=tk.X, padx=15, pady=(0, 15))
        self.cleaner_path_var = tk.StringVar()
        tk.Entry(manual_inner, textvariable=self.cleaner_path_var, bg=Colors.BG_INPUT, fg=Colors.TEXT,
                 insertbackground=Colors.ACCENT, font=(Fonts.FAMILY_MONO, Fonts.SIZE_SMALL), relief=tk.FLAT).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=5)
        self._action_button(manual_inner, "Temizle", self._clean_manual_path, Colors.WARNING).pack(side=tk.RIGHT)

        log_card = self._card(page, "Gunluk")
        log_card.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        self.cleaner_log = scrolledtext.ScrolledText(log_card, bg=Colors.BG_INPUT, fg=Colors.TEXT,
                                                       font=(Fonts.FAMILY_MONO, Fonts.SIZE_SMALL), relief=tk.FLAT, height=8, wrap=tk.WORD)
        self.cleaner_log.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        self.cleaner_log.configure(state=tk.DISABLED)

    def _log_cleaner(self, msg):
        self.cleaner_log.configure(state=tk.NORMAL)
        self.cleaner_log.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {msg}\n")
        self.cleaner_log.see(tk.END)
        self.cleaner_log.configure(state=tk.DISABLED)

    def _clean_temp(self):
        def _run():
            self._log_cleaner("Temizleniyor...")
            result = self.cleaner.clean_temp_files()
            self.root.after(0, lambda: self._log_cleaner(result.summary))
            self.root.after(0, lambda: messagebox.showinfo("Tamamlandi", result.summary))
        threading.Thread(target=_run, daemon=True).start()

    def _clean_browser(self):
        def _run():
            self._log_cleaner("Tarayici temizleniyor...")
            result = self.cleaner.clean_browser_caches()
            self.root.after(0, lambda: self._log_cleaner(result.summary))
            self.root.after(0, lambda: messagebox.showinfo("Tamamlandi", result.summary))
        threading.Thread(target=_run, daemon=True).start()

    def _clean_recycle(self):
        def _run():
            result = self.cleaner.clean_recycle_bin()
            self.root.after(0, lambda: messagebox.showinfo("Tamamlandi", result.summary))
        threading.Thread(target=_run, daemon=True).start()

    def _clean_wupdate(self):
        def _run():
            result = self.cleaner.clean_windows_update_cache()
            self.root.after(0, lambda: messagebox.showinfo("Tamamlandi", result.summary))
        threading.Thread(target=_run, daemon=True).start()

    def _clean_manual_path(self):
        path = self.cleaner_path_var.get().strip()
        if not path or not os.path.exists(path):
            messagebox.showerror("Hata", "Gecersiz yol")
            return
        if messagebox.askyesno("Onay", f"'{path}' temizlenecek?"):
            def _run():
                result = self.cleaner.clean_specific_path(path)
                self.root.after(0, lambda: self._log_cleaner(result.summary))
            threading.Thread(target=_run, daemon=True).start()

    # ─── PERFORMANCE ───────────────────────────────────

    def _build_performance_page(self):
        page = tk.Frame(self.pages_container, bg=Colors.BG_MAIN)
        self.page_frames["performance"] = page

        game_card = self._card(page, "Oyun Modu")
        game_card.pack(fill=tk.X, pady=(0, 10))
        game_inner = tk.Frame(game_card, bg=Colors.BG_CARD)
        game_inner.pack(fill=tk.X, padx=15, pady=(0, 15))
        self._action_button(game_inner, "Oyun Modu Ac", self._enable_game_mode, Colors.SUCCESS).pack(side=tk.LEFT, padx=5)
        self._action_button(game_inner, "Oyun Modu Kapat", self._disable_game_mode, Colors.DANGER).pack(side=tk.LEFT, padx=5)
        self.game_mode_status = tk.Label(game_inner, text="Kapali", bg=Colors.BG_CARD, fg=Colors.TEXT_SECONDARY, font=(Fonts.FAMILY, Fonts.SIZE_SMALL))
        self.game_mode_status.pack(side=tk.RIGHT, padx=10)

        ram_card = self._card(page, "RAM Optimizasyonu")
        ram_card.pack(fill=tk.X, pady=(0, 10))
        ram_inner = tk.Frame(ram_card, bg=Colors.BG_CARD)
        ram_inner.pack(fill=tk.X, padx=15, pady=(0, 15))
        self._action_button(ram_inner, "RAM Temizle", self._optimize_ram_page, Colors.INFO).pack(side=tk.LEFT, padx=5)
        self.ram_status = tk.Label(ram_inner, text="", bg=Colors.BG_CARD, fg=Colors.TEXT_SECONDARY, font=(Fonts.FAMILY, Fonts.SIZE_SMALL))
        self.ram_status.pack(side=tk.RIGHT, padx=10)

        dns_card = self._card(page, "DNS Ayarlari")
        dns_card.pack(fill=tk.X, pady=(0, 10))
        dns_inner = tk.Frame(dns_card, bg=Colors.BG_CARD)
        dns_inner.pack(fill=tk.X, padx=15, pady=(0, 10))
        tk.Label(dns_inner, text="DNS:", bg=Colors.BG_CARD, fg=Colors.TEXT, font=(Fonts.FAMILY, Fonts.SIZE_SMALL)).pack(side=tk.LEFT, padx=(0, 10))
        self.dns_var = tk.StringVar(value="Cloudflare")
        ttk.Combobox(dns_inner, textvariable=self.dns_var, values=list(DNS_SERVERS.keys()), state="readonly", width=15).pack(side=tk.LEFT, padx=(0, 10))
        self._action_button(dns_inner, "Uygula", self._apply_dns, Colors.ACCENT).pack(side=tk.LEFT, padx=5)
        self._action_button(dns_inner, "Sifirla", self._reset_dns, Colors.TEXT_DIM).pack(side=tk.LEFT, padx=5)
        self.dns_status = tk.Label(dns_card, text="", bg=Colors.BG_CARD, fg=Colors.TEXT_SECONDARY, font=(Fonts.FAMILY, Fonts.SIZE_SMALL))
        self.dns_status.pack(fill=tk.X, padx=15, pady=(0, 10))

        tweaks_card = self._card(page, "Optimizasyonlar")
        tweaks_card.pack(fill=tk.BOTH, expand=True)
        tweaks_inner = tk.Frame(tweaks_card, bg=Colors.BG_CARD)
        tweaks_inner.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        self.tweak_vars = {}
        for label, key in [("Gorsel efektleri kapat", "visual_effects"), ("Animasyonlari kapat", "disable_animations"),
                            ("Telemetry kapat", "disable_telemetry"), ("Cortana kapat", "disable_cortana"),
                            ("Superfetch kapat", "disable_superfetch"), ("Arama indeksleyici kapat", "disable_search_indexer"),
                            ("NTFS optimizasyonu", "ntfs_tuning"), ("Ag optimizasyonu", "network_optimization")]:
            var = tk.BooleanVar(value=True)
            self.tweak_vars[key] = var
            tk.Checkbutton(tweaks_inner, text=label, variable=var, bg=Colors.BG_CARD, fg=Colors.TEXT,
                            selectcolor=Colors.BG_INPUT, activebackground=Colors.BG_CARD, font=(Fonts.FAMILY, Fonts.SIZE_SMALL)).pack(anchor="w", pady=2)
        self._action_button(tweaks_card, "Uygula", self._apply_tweaks, Colors.ACCENT).pack(fill=tk.X, padx=15, pady=(0, 15))

    def _enable_game_mode(self):
        def _run():
            result = self.performance.enable_game_mode()
            self.root.after(0, lambda: self.game_mode_status.configure(text=f"Aktif ({len(result['applied'])} ayar)", fg=Colors.SUCCESS))
            self.root.after(0, lambda: self._log_dashboard(f"Oyun modu acildi"))
        threading.Thread(target=_run, daemon=True).start()

    def _disable_game_mode(self):
        def _run():
            self.performance.disable_game_mode()
            self.root.after(0, lambda: self.game_mode_status.configure(text="Kapali", fg=Colors.TEXT_SECONDARY))
        threading.Thread(target=_run, daemon=True).start()

    def _optimize_ram_page(self):
        def _run():
            result = self.performance.optimize_ram()
            self.root.after(0, lambda: self.ram_status.configure(text=f"RAM: %{result['percent_used']} kullanimda"))
        threading.Thread(target=_run, daemon=True).start()

    def _apply_dns(self):
        def _run():
            result = self.performance.set_dns(self.dns_var.get())
            msg = f"DNS degistirildi" if result.get("success") else f"Hata: {result.get('error','')}"
            self.root.after(0, lambda: self.dns_status.configure(text=msg))
        threading.Thread(target=_run, daemon=True).start()

    def _reset_dns(self):
        def _run():
            self.performance.reset_dns()
            self.root.after(0, lambda: self.dns_status.configure(text="DNS sifirlandi"))
        threading.Thread(target=_run, daemon=True).start()

    def _apply_tweaks(self):
        selected = [k for k, v in self.tweak_vars.items() if v.get()]
        if not selected:
            return
        def _run():
            result = self.performance.apply_tweaks(selected)
            self.root.after(0, lambda: messagebox.showinfo("Tamamlandi", f"Uygulanan: {len(result['applied'])}"))
        threading.Thread(target=_run, daemon=True).start()

    # ─── SECURITY ──────────────────────────────────────

    def _build_security_page(self):
        page = tk.Frame(self.pages_container, bg=Colors.BG_MAIN)
        self.page_frames["security"] = page

        score_card = self._card(page, "Guvenlik Denetimi")
        score_card.pack(fill=tk.X, pady=(0, 10))
        score_inner = tk.Frame(score_card, bg=Colors.BG_CARD)
        score_inner.pack(fill=tk.X, padx=15, pady=(0, 15))
        self._action_button(score_inner, "Denetim Baslat", self._run_security_audit, Colors.ACCENT).pack(side=tk.LEFT, padx=5)
        self.security_score_label = tk.Label(score_inner, text="", bg=Colors.BG_CARD, fg=Colors.TEXT, font=(Fonts.FAMILY, 16, "bold"))
        self.security_score_label.pack(side=tk.RIGHT, padx=10)
        self.security_issues = scrolledtext.ScrolledText(score_card, bg=Colors.BG_INPUT, fg=Colors.TEXT,
                                                            font=(Fonts.FAMILY_MONO, Fonts.SIZE_SMALL), relief=tk.FLAT, height=6, wrap=tk.WORD)
        self.security_issues.pack(fill=tk.X, padx=15, pady=(0, 15))

        privacy_card = self._card(page, "Gizlilik ve Telemetri")
        privacy_card.pack(fill=tk.BOTH, expand=True)
        priv_inner = tk.Frame(privacy_card, bg=Colors.BG_CARD)
        priv_inner.pack(fill=tk.X, padx=15, pady=(0, 15))
        self._action_button(priv_inner, "Agresif Gizlilik Paketi", self._apply_aggressive_privacy, Colors.DANGER).pack(side=tk.LEFT, padx=5)
        self._action_button(priv_inner, "Gizlilik Durumu", self._check_privacy, Colors.INFO).pack(side=tk.LEFT, padx=5)
        self._action_button(priv_inner, "Telemetry Engelle", self._block_telemetry, Colors.WARNING).pack(side=tk.LEFT, padx=5)
        self._action_button(priv_inner, "Engeli Kaldir", self._unblock_telemetry, Colors.TEXT_DIM).pack(side=tk.LEFT, padx=5)

    def _run_security_audit(self):
        def _run():
            audit = self.security.full_security_audit()
            self.root.after(0, lambda: self.security_score_label.configure(text=f"{audit['score']}/100 ({audit['rating']})"))
            self.root.after(0, lambda: self.security_issues.delete("1.0", tk.END))
            self.root.after(0, lambda: self.security_issues.insert("1.0", "\n".join(audit["issues"]) if audit["issues"] else "Sorun bulunamadi"))
        threading.Thread(target=_run, daemon=True).start()

    def _apply_aggressive_privacy(self):
        if messagebox.askyesno("Onay", "Agresif gizlilik paketi uygulanacak. Devam?"):
            def _run():
                result = self.security.apply_aggressive_privacy()
                self.root.after(0, lambda: messagebox.showinfo("Tamamlandi", f"Uygulanan: {result['total_applied']}"))
            threading.Thread(target=_run, daemon=True).start()

    def _check_privacy(self):
        def _run():
            status = self.security.get_privacy_status()
            text = "\n".join(f"  {k}: {v}" for k, v in status.items())
            self.root.after(0, lambda: self.security_issues.delete("1.0", tk.END))
            self.root.after(0, lambda: self.security_issues.insert("1.0", text))
        threading.Thread(target=_run, daemon=True).start()

    def _block_telemetry(self):
        def _run():
            r = self.security.block_telemetry_hosts()
            self.root.after(0, lambda: messagebox.showinfo("Telemetry", f"Engellenen: {r['blocked']}"))
        threading.Thread(target=_run, daemon=True).start()

    def _unblock_telemetry(self):
        def _run():
            r = self.security.unblock_telemetry_hosts()
            self.root.after(0, lambda: self._log_dashboard(f"Telemetry engel kaldirildi: {r['removed']}"))
        threading.Thread(target=_run, daemon=True).start()

    # ─── UPDATES ───────────────────────────────────────

    def _build_updates_page(self):
        page = tk.Frame(self.pages_container, bg=Colors.BG_MAIN)
        self.page_frames["updates"] = page

        status_card = self._card(page, "Guncelleme Durumu")
        status_card.pack(fill=tk.X, pady=(0, 10))
        self.update_status_text = scrolledtext.ScrolledText(status_card, bg=Colors.BG_INPUT, fg=Colors.TEXT,
                                                              font=(Fonts.FAMILY_MONO, Fonts.SIZE_SMALL), relief=tk.FLAT, height=5, wrap=tk.WORD)
        self.update_status_text.pack(fill=tk.X, padx=15, pady=(0, 10))
        self.update_status_text.configure(state=tk.DISABLED)

        actions_card = self._card(page, "Islemler")
        actions_card.pack(fill=tk.X, pady=(0, 10))
        btn_row = tk.Frame(actions_card, bg=Colors.BG_CARD)
        btn_row.pack(fill=tk.X, padx=15, pady=(0, 15))
        self._action_button(btn_row, "Kontrol Et", self._check_updates, Colors.INFO).pack(side=tk.LEFT, padx=5)
        self._action_button(btn_row, "Yukle", self._install_updates, Colors.SUCCESS).pack(side=tk.LEFT, padx=5)
        self._action_button(btn_row, "Cache Temizle", self._clean_update_cache, Colors.WARNING).pack(side=tk.LEFT, padx=5)
        self._action_button(btn_row, "Otomatik Ac", lambda: self._toggle_auto(True), Colors.ACCENT).pack(side=tk.LEFT, padx=5)
        self._action_button(btn_row, "Otomatik Kapat", lambda: self._toggle_auto(False), Colors.DANGER).pack(side=tk.LEFT, padx=5)

        installed_card = self._card(page, "Yuklenen Guncellemeler")
        installed_card.pack(fill=tk.BOTH, expand=True)
        self.update_tree = ttk.Treeview(installed_card, columns=("desc", "date"), show="tree headings", style="Custom.Treeview")
        self.update_tree.heading("#0", text="KB")
        self.update_tree.heading("desc", text="Aciklama")
        self.update_tree.heading("date", text="Tarih")
        scrollbar = ttk.Scrollbar(installed_card, orient=tk.VERTICAL, command=self.update_tree.yview)
        self.update_tree.configure(yscrollcommand=scrollbar.set)
        self.update_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 15), pady=(0, 15))
        self._load_installed_updates()

    def _load_installed_updates(self):
        def _run():
            updates = self.updates.get_installed_updates(15)
            self.root.after(0, lambda: self._populate_update_tree(updates))
        threading.Thread(target=_run, daemon=True).start()

    def _populate_update_tree(self, updates):
        for item in self.update_tree.get_children():
            self.update_tree.delete(item)
        for u in updates:
            self.update_tree.insert("", tk.END, text=u.get("HotFixID", ""),
                                      values=(u.get("Description", ""), str(u.get("InstalledOn", ""))[:10]))

    def _check_updates(self):
        def _run():
            status = self.updates.get_update_status()
            text = f"Servis: {'Calisiyor' if status['wu_service_running'] else 'Durdu'}\nOtomatik: {'Acik' if status['auto_update'] else 'Kapali'}\nBekleyen: {status['pending_count']}"
            self.root.after(0, lambda: self._set_update_status(text))
        threading.Thread(target=_run, daemon=True).start()

    def _install_updates(self):
        if messagebox.askyesno("Onay", "Guncellemeler yuklenecek?"):
            def _run():
                self.root.after(0, lambda: self._set_update_status("Yukleniyor..."))
                result = self.updates.install_updates(auto_reboot=False)
                self.root.after(0, lambda: self._set_update_status(result["message"]))
            threading.Thread(target=_run, daemon=True).start()

    def _clean_update_cache(self):
        def _run():
            result = self.updates.clear_update_cache()
            self.root.after(0, lambda: self._set_update_status(result["message"]))
        threading.Thread(target=_run, daemon=True).start()

    def _toggle_auto(self, enabled):
        self.updates.set_auto_update(enabled)
        self._log_dashboard(f"Otomatik guncelleme {'acildi' if enabled else 'kapatildi'}")

    def _set_update_status(self, text):
        self.update_status_text.configure(state=tk.NORMAL)
        self.update_status_text.delete("1.0", tk.END)
        self.update_status_text.insert("1.0", text)
        self.update_status_text.configure(state=tk.DISABLED)

    # ─── TOOLS ─────────────────────────────────────────

    def _build_tools_page(self):
        page = tk.Frame(self.pages_container, bg=Colors.BG_MAIN)
        self.page_frames["tools"] = page

        svc_card = self._card(page, "Servis Yonetimi")
        svc_card.pack(fill=tk.X, pady=(0, 10))
        svc_inner = tk.Frame(svc_card, bg=Colors.BG_CARD)
        svc_inner.pack(fill=tk.X, padx=15, pady=(0, 15))
        self._action_button(svc_inner, "Gereksiz Servisleri Kapat", self._disable_services, Colors.DANGER).pack(side=tk.LEFT, padx=5)
        self._action_button(svc_inner, "Servisleri Optimize Et", self._optimize_services, Colors.WARNING).pack(side=tk.LEFT, padx=5)

        startup_card = self._card(page, "Baslangic Yonetimi")
        startup_card.pack(fill=tk.X, pady=(0, 10))
        self.startup_tree = ttk.Treeview(startup_card, columns=("command", "source", "status"),
                                           show="tree headings", style="Custom.Treeview", height=8)
        self.startup_tree.heading("#0", text="Isim")
        self.startup_tree.heading("command", text="Komut")
        self.startup_tree.heading("source", text="Kaynak")
        self.startup_tree.heading("status", text="Durum")
        scrollbar = ttk.Scrollbar(startup_card, orient=tk.VERTICAL, command=self.startup_tree.yview)
        self.startup_tree.configure(yscrollcommand=scrollbar.set)
        self.startup_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15, pady=(0, 5))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 15), pady=(0, 5))
        btn_frame = tk.Frame(startup_card, bg=Colors.BG_CARD)
        btn_frame.pack(fill=tk.X, padx=15, pady=(0, 15))
        self._action_button(btn_frame, "Yenile", self._refresh_startup, Colors.INFO).pack(side=tk.LEFT, padx=5)
        self._action_button(btn_frame, "Secili Kapat", self._disable_startup, Colors.DANGER).pack(side=tk.LEFT, padx=5)

        sys_card = self._card(page, "Sistem Komutlari")
        sys_card.pack(fill=tk.BOTH, expand=True)
        sys_inner = tk.Frame(sys_card, bg=Colors.BG_CARD)
        sys_inner.pack(fill=tk.X, padx=15, pady=(0, 15))
        for text, cmd, color in [("Yeniden Baslat", lambda: self._sys_action("restart"), Colors.WARNING),
                                   ("Kapat", lambda: self._sys_action("shutdown"), Colors.DANGER),
                                   ("Uyku", lambda: self._sys_action("sleep"), Colors.INFO),
                                   ("Oturumu Kapat", lambda: self._sys_action("logoff"), Colors.TEXT_DIM),
                                   ("Iptal", lambda: self._sys_action("cancel"), Colors.ACCENT)]:
            self._action_button(sys_inner, text, cmd, color).pack(side=tk.LEFT, padx=5, pady=5)
        self._refresh_startup()

    def _disable_services(self):
        if messagebox.askyesno("Onay", "Gereksiz servisler kapatilacak?"):
            def _run():
                result = self.tools.disable_unnecessary_services()
                self.root.after(0, lambda: messagebox.showinfo("Tamamlandi", f"Kapatilan: {len(result['disabled'])}"))
            threading.Thread(target=_run, daemon=True).start()

    def _optimize_services(self):
        def _run():
            result = self.tools.optimize_services()
            self.root.after(0, lambda: self._log_dashboard(f"Optimize: {len(result['optimized'])}"))
        threading.Thread(target=_run, daemon=True).start()

    def _refresh_startup(self):
        for item in self.startup_tree.get_children():
            self.startup_tree.delete(item)
        for p in self.tools.get_startup_programs_detailed():
            self.startup_tree.insert("", tk.END, text=p["name"],
                                      values=(p["command"][:60], p["source"], "Var" if p["path_exists"] else "Yok"))

    def _disable_startup(self):
        selected = self.startup_tree.selection()
        if not selected:
            return
        for sel in selected:
            name = self.startup_tree.item(sel, "text")
            source = self.startup_tree.item(sel, "values")[1] if len(self.startup_tree.item(sel, "values")) > 1 else "HKCU"
            if self.tools.disable_startup_program(name, source):
                self._log_dashboard(f"Kapatildi: {name}")
        self._refresh_startup()

    def _sys_action(self, action):
        if action == "cancel":
            self.tools.cancel_shutdown()
            return
        msgs = {"restart": "Yeniden baslatilacak?", "shutdown": "Kapatilacak?", "sleep": "Uyku moduna alinacak?", "logoff": "Oturum kapatilacak?"}
        funcs = {"restart": self.tools.system_restart, "shutdown": self.tools.system_shutdown, "sleep": self.tools.system_sleep, "logoff": self.tools.system_logoff}
        if messagebox.askyesno("Onay", msgs.get(action, "")):
            funcs[action]()

    # ─── SYSINFO ───────────────────────────────────────

    def _build_sysinfo_page(self):
        page = tk.Frame(self.pages_container, bg=Colors.BG_MAIN)
        self.page_frames["sysinfo"] = page
        self._action_button(page, "Yenile", self._refresh_sysinfo, Colors.INFO).pack(anchor="w", pady=(0, 10))
        self.sysinfo_text = scrolledtext.ScrolledText(page, bg=Colors.BG_CARD, fg=Colors.TEXT,
                                                        font=(Fonts.FAMILY_MONO, 10), relief=tk.FLAT, wrap=tk.WORD, insertbackground=Colors.ACCENT)
        self.sysinfo_text.pack(fill=tk.BOTH, expand=True)
        self.sysinfo_text.configure(state=tk.DISABLED)
        self._refresh_sysinfo()

    def _refresh_sysinfo(self):
        self.sysinfo_text.configure(state=tk.NORMAL)
        self.sysinfo_text.delete("1.0", tk.END)
        self.sysinfo_text.insert(tk.END, "Yukleniyor...\n")
        def _load():
            try:
                info = SysInfoEngine.get_full_system_info()
                lines = ["=" * 60, f"  {APP_NAME} v{APP_VERSION} - Sistem Bilgi Raporu", "=" * 60]
                for section, data in [("ISLETIM SISTEMI", info.get("os", {})), ("ISLEMCI", info.get("cpu", {})),
                                        ("BELLEK", info.get("memory", {})), ("AG", info.get("network", {}))]:
                    lines.append(f"\n{section}")
                    lines.append("-" * 40)
                    for k, v in data.items():
                        if k != "per_cpu_percent":
                            lines.append(f"  {k}: {v}")
                for d in info.get("disks", []):
                    lines.append(f"\nDISK: {d['device']} Toplam:{d['total_formatted']} Bos:{d['free_formatted']} %{d['percent']}")
                for g in info.get("gpu", []):
                    lines.append(f"\nGPU: {g.get('name','?')} VRAM:{g.get('vram','?')}")
                mb = info.get("motherboard", {})
                lines.append(f"\nANAKART: {mb.get('manufacturer','')} {mb.get('model','')}")
                boot = SysInfoEngine.get_boot_time()
                lines.append(f"\nACILIS: {boot['boot_time']} SURE: {boot['uptime_formatted']}")
                lines.append("\n" + "=" * 60)
                text = "\n".join(lines)
            except Exception as e:
                text = f"Hata: {str(e)}"
            self.root.after(0, lambda: self._set_sysinfo(text))
        threading.Thread(target=_load, daemon=True).start()

    def _set_sysinfo(self, text):
        self.sysinfo_text.configure(state=tk.NORMAL)
        self.sysinfo_text.delete("1.0", tk.END)
        self.sysinfo_text.insert("1.0", text)
        self.sysinfo_text.configure(state=tk.DISABLED)


def main():
    if not SystemUtils.is_admin():
        print("[!] Yonetici olarak calistirin!")
    try:
        app = NandaoApp()
        app.run()
    except Exception as e:
        messagebox.showerror("Hata", str(e))
        sys.exit(1)

if __name__ == "__main__":
    main()
