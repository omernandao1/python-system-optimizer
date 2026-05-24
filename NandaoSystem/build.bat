@echo off
chcp 65001 >nul 2>&1
title NandaoSystem EXE Builder
color 0A
cd /d "%~dp0"

echo ============================================================
echo   NandaoSystem EXE Builder
echo   Dizin: %cd%
echo ============================================================
echo.

if not exist "main.py" (echo [!] main.py bulunamadi! & pause & exit /b 1)
if not exist "core" (echo [!] core klasoru bulunamadi! & pause & exit /b 1)

echo [1/4] Temizlik...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
if exist "__pycache__" rmdir /s /q "__pycache__"
if exist "core\__pycache__" rmdir /s /q "core\__pycache__"
echo [✓] Temizlendi
echo.

echo [2/4] Paketler yukleniyor...
pip install pyinstaller --upgrade --quiet
pip install psutil --upgrade --quiet
echo [✓] Yuklendi
echo.

echo [3/4] EXE derleniyor...
echo.

:: ═══════════════════════════════════════════════════════════
:: ONEMLI: core/ klasorunu --add-data ile VERI olarak ekle
:: main.py icinde importlib ile dosya yolundan yukleyecek
:: ═══════════════════════════════════════════════════════════

pyinstaller ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name NandaoSystem ^
    --paths "%cd%" ^
    --add-data "core;core" ^
    --add-data "config.py;." ^
    --hidden-import config ^
    --hidden-import psutil ^
    --hidden-import psutil._pswindows ^
    --hidden-import psutil._common ^
    --hidden-import tkinter ^
    --hidden-import tkinter.ttk ^
    --hidden-import tkinter.messagebox ^
    --hidden-import tkinter.scrolledtext ^
    --hidden-import _tkinter ^
    --hidden-import winreg ^
    --hidden-import ctypes ^
    --hidden-import ctypes.wintypes ^
    --hidden-import json ^
    --hidden-import hashlib ^
    --hidden-import uuid ^
    --hidden-import datetime ^
    --hidden-import threading ^
    --hidden-import subprocess ^
    --hidden-import shutil ^
    --hidden-import platform ^
    --hidden-import socket ^
    --hidden-import os ^
    --hidden-import time ^
    --hidden-import importlib ^
    --hidden-import importlib.util ^
    main.py

if %errorlevel% neq 0 (
    echo.
    echo [!] Derleme hatasi!
    pause
    exit /b 1
)

echo.
echo [4/4] Tamamlandi!
echo.
echo ============================================================
echo   ✓ EXE: %cd%\dist\NandaoSystem.exe
echo   ⚠ Yonetici olarak calistirin!
echo ============================================================
echo.

explorer dist

pause
