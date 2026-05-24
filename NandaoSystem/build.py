"""
NandaoSystem - EXE Build Scripti
"""

import subprocess
import sys
import os
import shutil

def clean_build():
    """Eski build dosyalarini temizle"""
    dirs_to_clean = ["build", "dist", "__pycache__"]
    files_to_clean = ["NandaoSystem.spec"]
    
    for d in dirs_to_clean:
        if os.path.exists(d):
            print(f"[~] Temizleniyor: {d}/")
            shutil.rmtree(d, ignore_errors=True)
    
    # core/__pycache__ temizle
    core_cache = os.path.join("core", "__pycache__")
    if os.path.exists(core_cache):
        print(f"[~] Temizleniyor: {core_cache}/")
        shutil.rmtree(core_cache, ignore_errors=True)

def install_deps():
    """Gerekli paketleri yukle"""
    print("[*] PyInstaller yukleniyor...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller", "--upgrade", "--quiet"])
    print("[*] psutil yukleniyor...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "psutil", "--upgrade", "--quiet"])
    print("[✓] Paketler yuklendi!\n")

def build_exe():
    """EXE dosyasini olusturur"""
    print("=" * 50)
    print("  NandaoSystem - EXE Derleme Basliyor")
    print("=" * 50)
    
    # Temizle
    clean_build()
    
    cmd = [
        "pyinstaller",
        "--onefile",
        "--windowed",
        "--name", "NandaoSystem",
        "--noconfirm",
        
        "--hidden-import", "psutil",
        "--hidden-import", "psutil._pswindows",
        "--hidden-import", "psutil._common",
        "--hidden-import", "tkinter",
        "--hidden-import", "tkinter.ttk",
        "--hidden-import", "tkinter.messagebox",
        "--hidden-import", "tkinter.scrolledtext",
        "--hidden-import", "_tkinter",
        "--hidden-import", "winreg",
        "--hidden-import", "ctypes",
        "--hidden-import", "ctypes.wintypes",
        "--hidden-import", "json",
        "--hidden-import", "hashlib",
        "--hidden-import", "uuid",
        
        # Core moduller
        "--hidden-import", "core",
        "--hidden-import", "core.system_utils",
        "--hidden-import", "core.scanner",
        "--hidden-import", "core.cleaner",
        "--hidden-import", "core.performance",
        "--hidden-import", "core.security",
        "--hidden-import", "core.updates",
        "--hidden-import", "core.tools",
        "--hidden-import", "core.sysinfo",
        
        # Collect all core submodules
        "--collect-submodules", "core",
        
        "main.py",
    ]
    
    print(f"\n[*] Derleme baslatiliyor... (birkaç dakika surebilir)\n")
    
    try:
        result = subprocess.run(cmd, check=True)
        print("\n" + "=" * 50)
        print("  ✓ DERLEME BASARILI!")
        print("=" * 50)
        
        exe_path = os.path.join("dist", "NandaoSystem.exe")
        if os.path.exists(exe_path):
            size_mb = os.path.getsize(exe_path) / (1024 * 1024)
            print(f"\n  📁 Cikti: {os.path.abspath(exe_path)}")
            print(f"  📦 Boyut: {size_mb:.1f} MB")
            print(f"\n  ⚠ Yonetici olarak calistirmayi unutma!")
            print(f"  💡 Ipucu: Sag tikla → Yonetici olarak calistir")
        else:
            print(f"\n  [!] Exe dosyasi bulunamadi!")
            
    except subprocess.CalledProcessError as e:
        print(f"\n[!] Derleme hatasi: {e}")
    except Exception as e:
        print(f"\n[!] Beklenmeyen hata: {e}")

def main():
    print("=" * 50)
    print("  NandaoSystem EXE Builder v2.0")
    print("=" * 50 + "\n")
    
    install_deps()
    build_exe()
    print("\n[*] Islem tamamlandi!")

if __name__ == "__main__":
    main()
