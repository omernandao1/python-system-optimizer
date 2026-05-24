"""
PyInstaller hook for core package
This tells PyInstaller exactly how to find and include the core package
"""
from PyInstaller.utils.hooks import collect_submodules, collect_data_files
import os

# Collect all submodules of core
hiddenimports = collect_submodules('core')

# Also add the config module
hiddenimports += ['config']

# Print for debugging
print(f"[hook-core] hiddenimports: {hiddenimports}")
