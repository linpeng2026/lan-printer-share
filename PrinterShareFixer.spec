# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller 打包配置

用法（在仓库根目录执行）:
    python -m PyInstaller PrinterShareFixer.spec --clean --noconfirm

说明:
- 生成单文件 GUI 程序 dist/打印机共享修复工具.exe，自动请求管理员权限 (UAC)。
- 如果仓库根目录存在 redist/ 目录，其中的 VC++ 运行时 DLL 会被一并打包，
  用于在缺少运行库的旧系统（如 Windows 7）上运行；没有该目录也能正常打包。
"""

import os
import sys

SPEC_DIR = SPECPATH  # noqa: F821 - PyInstaller 注入的全局变量


def _collect_dlls(folder):
    """收集目录下的所有 DLL，返回 [(源文件, 目标目录), ...]。"""
    result = []
    if not folder or not os.path.isdir(folder):
        return result
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if os.path.isfile(path) and name.lower().endswith(".dll"):
            result.append((path, "."))
    return result


# -----------------------------------------------------------
# 收集关键运行时 DLL（redist/ 为可选目录，用于 Win7 兼容）
# -----------------------------------------------------------
redist_binaries = _collect_dlls(os.path.join(SPEC_DIR, "redist"))
redist_names = {os.path.basename(src).lower() for src, _ in redist_binaries}

# 收集 Python 安装目录下的 DLL（redist 中已有的同名 DLL 优先）
python_dll_binaries = []
for dll_dir in (sys.prefix, os.path.join(sys.prefix, "DLLs")):
    for src, dest in _collect_dlls(dll_dir):
        if os.path.basename(src).lower() not in redist_names:
            python_dll_binaries.append((src, dest))

all_binaries = redist_binaries + python_dll_binaries

# -----------------------------------------------------------
# 关键隐藏导入
# -----------------------------------------------------------
hiddenimports = [
    "tkinter",
    "tkinter.ttk",
    "tkinter.scrolledtext",
    "tkinter.font",
    "tkinter.filedialog",
    "tkinter.messagebox",
    "tkinter.constants",
    "tkinter.commondialog",
    "_tkinter",
    "encodings.utf_8",
    "encodings.gbk",
    "encodings.ascii",
    "encodings.mbcs",
    "encodings.aliases",
]

# -----------------------------------------------------------
# Analysis
# -----------------------------------------------------------
a = Analysis(
    [os.path.join(SPEC_DIR, "PrinterShareFixer.py")],
    pathex=[SPEC_DIR],
    binaries=all_binaries,
    datas=[(os.path.join(SPEC_DIR, "assets", "icon.ico"), "assets")],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter.test",
        "unittest",
        "pydoc",
        "distutils",
        "setuptools",
        "pip",
        "lib2to3",
        "test",
        "xmlrpc",
        "pytest",
        "ruff",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="打印机共享修复工具",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir="打印机共享修复_临时文件",
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
    icon=os.path.join(SPEC_DIR, "assets", "icon.ico"),
    version=os.path.join(SPEC_DIR, "version_info.txt"),
)
