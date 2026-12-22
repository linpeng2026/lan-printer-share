"""
Windows 打印机共享修复工具 (GUI 版)

基于 WqlSoft 原版 BAT 脚本重写，使用 Python + tkinter 提供图形界面。
一键修复 Windows 10/11 局域网打印机共享问题，涵盖注册表、防火墙、
系统服务、SMB、LPD 等 14 项修复功能。

原作者: WqlSoft（原版 BAT 脚本）
GUI 版: linpeng2026
许可证: MIT
"""

from __future__ import annotations

import ctypes
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

APP_NAME = "打印机共享修复工具"
__version__ = "2.1.0"

# ============================================================
# PyInstaller 单文件 DLL 搜索路径修复（必须在加载 GUI 之前执行）
# 解决部分电脑因临时目录 DLL 找不到而无法启动的问题
# ============================================================
_DLL_HANDLES: list = []


def _fix_dll_search_path() -> None:
    """将 PyInstaller 解压目录加入 DLL 搜索路径，确保 Windows 能找到所有依赖。"""
    if not getattr(sys, "frozen", False):
        return
    base_dir = getattr(sys, "_MEIPASS", None)
    if not base_dir:
        return

    # 方法1: os.add_dll_directory (Python 3.8+, Win8+)；句柄需要保持引用
    try:
        if hasattr(os, "add_dll_directory"):
            _DLL_HANDLES.append(os.add_dll_directory(base_dir))
            dlls_dir = os.path.join(base_dir, "DLLs")
            if os.path.isdir(dlls_dir):
                _DLL_HANDLES.append(os.add_dll_directory(dlls_dir))
    except Exception:
        pass

    # 方法2: SetDllDirectoryW (Win7 兼容)
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.SetDllDirectoryW(base_dir)
    except Exception:
        pass

    # 方法3: 追加 PATH 环境变量
    try:
        current_path = os.environ.get("PATH", "")
        if base_dir not in current_path.split(os.pathsep):
            os.environ["PATH"] = base_dir + os.pathsep + current_path
    except Exception:
        pass


_fix_dll_search_path()

if sys.platform == "win32":
    import winreg
else:  # pragma: no cover - 仅用于非 Windows 平台上的静态检查
    winreg = None  # type: ignore[assignment]

import tkinter as tk  # noqa: E402
from tkinter import messagebox, scrolledtext, ttk  # noqa: E402


def resource_path(relative_path: str) -> str:
    """获取资源文件在源码运行或 PyInstaller 打包后的绝对路径。"""
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, relative_path)


# ============================================================
# 管理员权限提升
# ============================================================
def is_admin() -> bool:
    """当前进程是否拥有管理员权限。"""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def run_as_admin() -> None:
    """重新以管理员权限启动自身。"""
    if is_admin():
        return
    # 冻结为 EXE 时 sys.argv[0] 是 EXE 本身，不需要重复传入
    args = sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv
    params = " ".join(f'"{arg}"' for arg in args)
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
    sys.exit(0)


# ============================================================
# 日志回调
# ============================================================
log_callback: Optional[Callable[[str], None]] = None


def log(msg: str) -> None:
    """输出日志到 GUI 与标准输出。"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    text = f"[{timestamp}] {msg}"
    if log_callback:
        log_callback(text + "\n")
    if sys.stdout is not None:
        try:
            print(text)
        except Exception:
            pass


# ============================================================
# 注册表与命令辅助函数
# ============================================================
_ROOT_ALIASES = {
    "HKEY_LOCAL_MACHINE": "HKEY_LOCAL_MACHINE",
    "HKLM": "HKEY_LOCAL_MACHINE",
    "HKEY_CURRENT_USER": "HKEY_CURRENT_USER",
    "HKCU": "HKEY_CURRENT_USER",
    "HKEY_CLASSES_ROOT": "HKEY_CLASSES_ROOT",
    "HKCR": "HKEY_CLASSES_ROOT",
    "HKEY_USERS": "HKEY_USERS",
    "HKU": "HKEY_USERS",
}


def split_reg_path(key_path: str):
    """将 ``HKLM\\Software\\...`` 形式的路径拆分为 (根键, 子键)。"""
    parts = key_path.split("\\", 1)
    root_name = _ROOT_ALIASES.get(parts[0].upper())
    if root_name is None:
        raise ValueError(f"不支持的注册表根键: {parts[0]}")
    root = getattr(winreg, root_name)
    sub_key = parts[1] if len(parts) > 1 else ""
    return root, sub_key


def _reg_set_value(key_path: str, value_name: str, value_type: int, data) -> bool:
    try:
        root, sub_key = split_reg_path(key_path)
        key = winreg.CreateKey(root, sub_key)
        try:
            winreg.SetValueEx(key, value_name, 0, value_type, data)
        finally:
            winreg.CloseKey(key)
        return True
    except Exception as e:
        log(f"  注册表设置失败 [{key_path}\\{value_name}]: {e}")
        return False


def reg_set_dword(key_path: str, value_name: str, data: int) -> bool:
    """设置注册表 DWORD 值。"""
    return _reg_set_value(key_path, value_name, winreg.REG_DWORD, data)


def reg_set_sz(key_path: str, value_name: str, data: str) -> bool:
    """设置注册表 SZ (字符串) 值。"""
    return _reg_set_value(key_path, value_name, winreg.REG_SZ, data)


def reg_delete(key_path: str, value_name: str) -> bool:
    """删除注册表值；值或键不存在时视为已删除。"""
    try:
        root, sub_key = split_reg_path(key_path)
        key = winreg.OpenKey(root, sub_key, 0, winreg.KEY_SET_VALUE)
        try:
            winreg.DeleteValue(key, value_name)
        finally:
            winreg.CloseKey(key)
        return True
    except FileNotFoundError:
        return True
    except Exception:
        return False


def run_cmd(cmd: str, suppress_error: bool = False):
    """运行系统命令并返回 CompletedProcess；失败时返回 None。"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode != 0 and not suppress_error:
            log(f"  命令执行出错 (退出码 {result.returncode}): {cmd[:80]}...")
        return result
    except Exception as e:
        log(f"  命令执行异常: {e}")
        return None


def get_windows_product_name() -> str:
    """读取系统产品名称；Windows 11 的注册表仍写作 Windows 10，这里做修正。"""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as key:
            name = str(winreg.QueryValueEx(key, "ProductName")[0])
            try:
                build = int(winreg.QueryValueEx(key, "CurrentBuildNumber")[0])
            except Exception:
                build = 0
            if build >= 22000 and name.startswith("Windows 10"):
                return name.replace("Windows 10", "Windows 11", 1)
            return name
    except Exception:
        return "Unknown"


# ============================================================
# 各项修复功能
# ============================================================
def fix_guest_account() -> None:
    """启用 Guest 账户。"""
    log("▶ 启用 Guest 账户...")
    run_cmd("net user guest /active:yes", suppress_error=True)
    run_cmd('net user guest ""', suppress_error=True)
    reg_set_dword(r"HKLM\SYSTEM\CurrentControlSet\Control\Lsa", "ForceGuest", 1)
    reg_set_dword(r"HKLM\SYSTEM\ControlSet001\Control\Lsa", "ForceGuest", 1)
    log("  Guest 账户已启用")


def fix_firewall_rules() -> None:
    """配置防火墙规则：允许文件和打印机共享、网络发现。"""
    log("▶ 配置防火墙规则 (允许文件和打印机共享、网络发现)...")
    # 同时尝试中英文规则组名，兼容不同语言的 Windows
    groups = [
        ("文件和打印机共享", "File and Printer Sharing"),
        ("网络发现", "Network Discovery"),
    ]
    for zh_name, en_name in groups:
        result = run_cmd(f'netsh advfirewall firewall set rule group="{zh_name}" new enable=yes', suppress_error=True)
        if result is None or result.returncode != 0:
            run_cmd(f'netsh advfirewall firewall set rule group="{en_name}" new enable=yes', suppress_error=True)
    log("  防火墙规则已配置")


def fix_firewall_ports() -> None:
    """开放 LPR/LPD 端口。"""
    log("▶ 开放 LPR/LPD 防火墙端口...")
    run_cmd(
        'netsh advfirewall firewall add rule name="LPR Port" dir=in action=allow protocol=TCP localport=515',
        suppress_error=True,
    )
    run_cmd(
        'netsh advfirewall firewall add rule name="LPD Port" dir=in action=allow protocol=TCP localport=721-731',
        suppress_error=True,
    )
    log("  LPR/LPD 端口已开放")


def fix_registry_security() -> None:
    """修复注册表安全相关设置（降低局域网访问限制）。"""
    log("▶ 配置注册表安全设置...")

    regs = [
        (r"HKLM\SYSTEM\ControlSet001\Control\Lsa", "LimitBlankPasswordUse", 0),
        (r"HKLM\SYSTEM\CurrentControlSet\Control\Lsa", "LimitBlankPasswordUse", 0),
        (r"HKLM\SYSTEM\CurrentControlSet\Control\Lsa", "ForceGuest", 1),
        # 解决 Win10 以上共享提示 0x80004005 错误：允许不安全的来宾登录
        (r"HKLM\SYSTEM\CurrentControlSet\Services\LanmanWorkstation\Parameters", "AllowInsecureGuestAuth", 1),
        (r"HKLM\SOFTWARE\Policies\Microsoft\Windows\LanmanWorkstation", "AllowInsecureGuestAuth", 1),
        (r"HKLM\SYSTEM\CurrentControlSet\Control\Lsa", "restrictanonymoussam", 0),
        (r"HKLM\SYSTEM\CurrentControlSet\Control\Lsa\MSV1_0", "LmCompatibilityLevel", 1),
        (r"HKLM\SYSTEM\CurrentControlSet\Control\Lsa", "everyoneincludesanonymous", 1),
        (r"HKLM\SYSTEM\CurrentControlSet\Control\Lsa", "NoLmHash", 0),
        # 解决部分环境下访问提示 0x80070043
        (r"HKLM\SYSTEM\CurrentControlSet\Services\WebClient\Parameters", "BasicAuthLevel", 2),
        (r"HKLM\SYSTEM\CurrentControlSet\Services\LanmanServer\Parameters", "restrictnullsessaccess", 0),
        # SMB 签名相关
        (r"HKLM\SYSTEM\CurrentControlSet\Services\LanmanWorkstation\Parameters", "RequireSecuritySignature", 0),
        (r"HKLM\SYSTEM\CurrentControlSet\Services\LanmanWorkstation\Parameters", "EnableForcedLogoff", 0),
        # Everyone 匿名访问
        (r"HKLM\SYSTEM\ControlSet001\Control\Lsa", "EveryoneIncludesAnonymous", 1),
        (r"HKLM\SYSTEM\ControlSet001\Control\Lsa", "RestrictAnonymousSAM", 0),
        (r"HKLM\SYSTEM\ControlSet001\Control\Lsa", "RestrictAnonymous", 0),
        # NTLM
        (r"HKLM\SYSTEM\ControlSet001\Control\Lsa\MSV1_0", "NtlmMinClientSec", 0),
        (r"HKLM\SYSTEM\ControlSet001\Control\Lsa\MSV1_0", "NtlmMinServerSec", 0),
        (r"HKLM\SYSTEM\ControlSet001\Control\Lsa\MSV1_0", "RestrictReceivingNTLMTraffic", 1),
        # NetBT
        (r"HKLM\SYSTEM\ControlSet001\Services\NetBT\Parameters", "UseNewSmb", 1),
        # 共享向导
        (r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "SharingWizardOn", 0),
        # LMHOSTS
        (r"HKLM\SYSTEM\CurrentControlSet\Services\NetBT\Parameters", "EnableLMHOSTS", 1),
    ]

    for path, name, val in regs:
        reg_set_dword(path, name, val)

    # SZ 类型
    reg_set_sz(r"HKLM\SYSTEM\ControlSet001\Services\NetBT\Parameters", "TransportBindName", "\\Device\\")

    log("  注册表安全设置完成")


def fix_print_registry() -> None:
    """修复打印机相关注册表。"""
    log("▶ 配置打印机注册表（RPC / Point and Print / 驱动搜索）...")

    regs = [
        # 解决 0x0000011b / 709 错误
        (r"HKLM\SYSTEM\CurrentControlSet\Control\Print", "RpcAuthnLevelPrivacyEnabled", 0),
        # Point and Print - 允许非管理员安装驱动
        (
            r"HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\PointAndPrint",
            "RestrictDriverInstallationToAdministrators",
            0,
        ),
        (r"HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\PointAndPrint", "NoWarningNoElevationOnInstall", 0),
        (r"HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\PointAndPrint", "UpdatePromptSettings", 0),
        # RPC 打印机协议
        (r"HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\RPC", "RpcUseNamedPipeProtocol", 1),
        (r"HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\RPC", "RpcProtocols", 0x7),
        (r"HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\RPC", "ForceKerberosForRpc", 1),
        # 驱动安装时不搜索 Windows Update
        (r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DriverSearching", "DriverUpdateWizardWuSearchEnabled", 0),
        (r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DriverSearching", "SearchOrderConfig", 0),
        (r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DriverSearching", "DontSearchWindowsUpdate", 1),
        (r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DriverSearching", "DontPromptForWindowsUpdate", 1),
        (
            r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching",
            "DriverUpdateWizardWuSearchEnabled",
            0,
        ),
        (r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching", "SearchOrderConfig", 0),
        (r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching", "DontSearchWindowsUpdate", 1),
        (r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching", "DontPromptForWindowsUpdate", 1),
    ]

    for path, name, val in regs:
        reg_set_dword(path, name, val)

    log("  打印机注册表配置完成")


def fix_disable_defender_firewall() -> None:
    """关闭 Windows Defender 防火墙（可选，存在安全风险）。"""
    log("▶ 关闭 Windows Defender 防火墙...")

    # 立即生效
    run_cmd("netsh advfirewall set allprofiles state off", suppress_error=True)

    regs = [
        (
            r"HKLM\SYSTEM\ControlSet001\Services\SharedAccess\Parameters\FirewallPolicy\StandardProfile",
            "EnableFirewall",
            0,
        ),
        (
            r"HKLM\SYSTEM\ControlSet001\Services\SharedAccess\Parameters\FirewallPolicy\StandardProfile",
            "DoNotAllowExceptions",
            0,
        ),
        (
            r"HKLM\SYSTEM\ControlSet001\Services\SharedAccess\Parameters\FirewallPolicy\StandardProfile",
            "DisableNotifications",
            0,
        ),
        (
            r"HKLM\SYSTEM\ControlSet001\Services\SharedAccess\Parameters\FirewallPolicy\PublicProfile",
            "EnableFirewall",
            0,
        ),
        (
            r"HKLM\SYSTEM\ControlSet001\Services\SharedAccess\Parameters\FirewallPolicy\PublicProfile",
            "DoNotAllowExceptions",
            0,
        ),
        (
            r"HKLM\SYSTEM\ControlSet001\Services\SharedAccess\Parameters\FirewallPolicy\PublicProfile",
            "DisableNotifications",
            0,
        ),
        (
            r"HKLM\SYSTEM\ControlSet001\Services\SharedAccess\Parameters\FirewallPolicy\DomainProfile",
            "EnableFirewall",
            0,
        ),
        (
            r"HKLM\SYSTEM\ControlSet001\Services\SharedAccess\Parameters\FirewallPolicy\DomainProfile",
            "DoNotAllowExceptions",
            0,
        ),
        (
            r"HKLM\SYSTEM\ControlSet001\Services\SharedAccess\Parameters\FirewallPolicy\DomainProfile",
            "DisableNotifications",
            0,
        ),
    ]

    for path, name, val in regs:
        reg_set_dword(path, name, val)

    log("  Windows Defender 防火墙已关闭")


def fix_network_to_private() -> None:
    """将网络设置为专用网络。"""
    log("▶ 设置网络为专用网络...")

    profile_key = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\NetworkList\Profiles"
    changed = 0
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, profile_key)
        try:
            i = 0
            while True:
                try:
                    sub_key_name = winreg.EnumKey(key, i)
                except OSError:
                    break
                if reg_set_dword(f"HKLM\\{profile_key}\\{sub_key_name}", "Category", 1):
                    changed += 1
                i += 1
        finally:
            winreg.CloseKey(key)
        log(f"  已将 {changed} 个网络配置设置为专用网络")
    except Exception as e:
        log(f"  设置专用网络失败: {e}")

    # 隐藏网络位置向导
    reg_set_dword(r"HKLM\SYSTEM\CurrentControlSet\Control\Network\NetworkLocationWizard", "HideWizard", 1)


def fix_smb1() -> None:
    """启用 SMB1 协议支持。"""
    log("▶ 启用 SMB1 协议支持...")
    run_cmd("DISM /Online /Enable-Feature /FeatureName:SMB1Protocol /all /norestart", suppress_error=True)
    log("  SMB1 协议已启用（可能需要重启）")


def fix_lpd_service() -> None:
    """安装 LPD 打印服务。"""
    log("▶ 安装 LPD 打印服务...")

    features = [
        "Printing-Foundation-Features",
        "Printing-Foundation-LPDPrintService",
        "Printing-Foundation-LPRPortMonitor",
        "Printing-Foundation-InternetPrinting-Client",
    ]
    for feature in features:
        run_cmd(f'dism /online /enable-feature /featurename:"{feature}" /all /norestart', suppress_error=True)

    log("  LPD 打印服务安装完成（可能需要重启）")


def fix_services() -> None:
    """配置相关系统服务。"""
    log("▶ 配置相关服务...")

    # 启动 Computer Browser / FDResPub / SSDPSRV / upnphost
    for service in ("Browser", "FDResPub", "SSDPSRV", "upnphost"):
        run_cmd(f"sc config {service} start= auto", suppress_error=True)
        run_cmd(f"sc start {service}", suppress_error=True)

    # Netlogon 设为手动启动
    run_cmd("sc config Netlogon start= demand", suppress_error=True)

    # 配置 LanmanServer Browser 参数
    reg_set_sz(r"HKLM\SYSTEM\CurrentControlSet\Services\Browser\Parameters", "MaintainServerList", "Auto")
    reg_set_sz(r"HKLM\SYSTEM\CurrentControlSet\Services\Browser\Parameters", "IsDomainMaster", "FALSE")

    # NetBIOS over TCP/IP - 设置所有网络接口
    try:
        key_path = r"SYSTEM\CurrentControlSet\Services\NetBT\Parameters\Interfaces"
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
        try:
            i = 0
            while True:
                try:
                    sub_name = winreg.EnumKey(key, i)
                except OSError:
                    break
                reg_set_dword(f"HKLM\\{key_path}\\{sub_name}", "NetbiosOptions", 0)
                i += 1
        finally:
            winreg.CloseKey(key)
    except Exception:
        pass

    log("  服务配置完成")


def fix_network_rights() -> None:
    """修复网络访问权限（清空「拒绝从网络访问此计算机」）。"""
    log("▶ 修复网络访问权限...")

    temp_dir = tempfile.gettempdir()
    inf_path = os.path.join(temp_dir, "psf_zcl.inf")
    sdb_path = os.path.join(temp_dir, "psf_zcl.sdb")
    log_path = os.path.join(temp_dir, "psf_zcl.log")

    inf_content = """[Unicode]
Unicode=yes
[Version]
signature="$CHICAGO$"
Revision=1
[Privilege Rights]
sedenynetworklogonright =
senetworklogonright = Everyone,Administrators,Users,Power Users,Backup Operators,guest
"""

    try:
        with open(inf_path, "w", encoding="utf-16") as f:
            f.write(inf_content)
        run_cmd(f'secedit /configure /db "{sdb_path}" /cfg "{inf_path}" /log "{log_path}" /quiet', suppress_error=True)
    except Exception as e:
        log(f"  网络权限修复失败: {e}")
    finally:
        # 清理临时文件
        for path in (inf_path, sdb_path, log_path):
            try:
                os.remove(path)
            except OSError:
                pass

    log("  网络访问权限已修复")


def fix_hidden_shares() -> None:
    """禁用隐藏管理共享。"""
    log("▶ 禁用隐藏管理共享...")

    regs = [
        (r"HKLM\SYSTEM\ControlSet001\Services\LanmanServer\Parameters", "AutoShareServer", 0),
        (r"HKLM\SYSTEM\ControlSet001\Services\LanmanServer\Parameters", "AutoShareWks", 0),
        (r"HKLM\SYSTEM\CurrentControlSet\Services\LanmanServer\Parameters", "AutoShareServer", 0),
        (r"HKLM\SYSTEM\CurrentControlSet\Services\LanmanServer\Parameters", "AutoShareWks", 0),
    ]

    for path, name, val in regs:
        reg_set_dword(path, name, val)

    # 删除受限管道及计划任务命名空间（提升网络访问速度）
    deletes = [
        (r"HKLM\SYSTEM\ControlSet001\Services\LanmanServer\Parameters", "NullSessionPipes"),
        (r"HKLM\SYSTEM\ControlSet001\Services\LanmanServer\Parameters", "SMB1"),
        (r"HKLM\SYSTEM\ControlSet001\Services\LanmanServer\Parameters", "SMB2"),
        (r"HKLM\SYSTEM\ControlSet001\Services\NetBT\Parameters", "SMBDeviceEnabled"),
        (
            r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\RemoteComputer\NameSpace",
            "{D6277990-4C6A-11CF-8D87-00AA0060F5BF}",
        ),
    ]

    for path, name in deletes:
        reg_delete(path, name)

    # 断开所有网络连接；在局域网中可见
    run_cmd("net use * /del /y", suppress_error=True)
    run_cmd("net config server /hidden:no", suppress_error=True)

    log("  隐藏管理共享已禁用")


def fix_gpupdate() -> None:
    """刷新组策略。"""
    log("▶ 刷新组策略...")
    run_cmd("gpupdate /force", suppress_error=True)
    log("  组策略已刷新")


def fix_restart_spooler() -> None:
    """重启打印后台服务。"""
    log("▶ 重启打印后台服务...")
    run_cmd("net stop spooler /y", suppress_error=True)
    time.sleep(2)
    run_cmd("net start spooler", suppress_error=True)
    log("  打印后台服务已重启")


# ============================================================
# 所有修复项定义
# ============================================================
RISK_LOW = "low"
RISK_MEDIUM = "medium"
RISK_HIGH = "high"

RISK_LABELS = {
    RISK_MEDIUM: "中风险",
    RISK_HIGH: "高风险",
}


@dataclass(frozen=True)
class FixItem:
    """一项修复功能的元数据。"""

    name: str
    func: Callable[[], None]
    description: str
    risk: str = RISK_LOW
    default_enabled: bool = True


ALL_FIXES = [
    FixItem("启用 Guest 账户", fix_guest_account, "解决匿名访问和来宾共享问题", risk=RISK_MEDIUM),
    FixItem("配置防火墙规则", fix_firewall_rules, "允许文件和打印机共享、网络发现"),
    FixItem("开放 LPR/LPD 端口", fix_firewall_ports, "开放 TCP 515 / 721-731 端口"),
    FixItem("注册表安全设置", fix_registry_security, "SMB 签名、NTLM、匿名访问等核心注册表", risk=RISK_MEDIUM),
    FixItem("打印机注册表配置", fix_print_registry, "RPC 协议、Point and Print、驱动搜索", risk=RISK_MEDIUM),
    FixItem(
        "关闭 Defender 防火墙",
        fix_disable_defender_firewall,
        "关闭所有配置文件的 Windows 防火墙（通常不需要）",
        risk=RISK_HIGH,
        default_enabled=False,
    ),
    FixItem("设置网络为专用", fix_network_to_private, "所有网络接口改为专用网络"),
    FixItem("启用 SMB1 协议", fix_smb1, "通过 DISM 启用 SMB 1.0 协议", risk=RISK_MEDIUM),
    FixItem("安装 LPD 打印服务", fix_lpd_service, "安装 LPD/LPR 打印服务组件"),
    FixItem("配置系统服务", fix_services, "启动 Browser/SSDP/UPnP 等服务"),
    FixItem("修复网络访问权限", fix_network_rights, "secedit 配置安全策略", risk=RISK_MEDIUM),
    FixItem("禁用隐藏共享", fix_hidden_shares, "禁用 C$/D$/Admin$ 等隐藏共享"),
    FixItem("刷新组策略", fix_gpupdate, "gpupdate /force 更新组策略"),
    FixItem("重启打印后台服务", fix_restart_spooler, "重启 Print Spooler 服务"),
]


# ============================================================
# GUI 界面 (tkinter)
# ============================================================
class PrinterShareFixerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} v{__version__} - GUI")
        self.root.geometry("900x740")
        self.root.minsize(820, 680)

        # 设置窗口图标（如果存在）
        icon_path = resource_path(os.path.join("assets", "icon.ico"))
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(default=icon_path)
            except Exception:
                pass

        # 颜色方案 - 现代扁平风格
        self.colors = {
            "bg": "#f0f2f5",
            "card": "#ffffff",
            "primary": "#1677ff",
            "primary_hover": "#4096ff",
            "success": "#52c41a",
            "warning": "#fa8c16",
            "danger": "#ff4d4f",
            "text": "#1a1a1a",
            "text_secondary": "#666666",
            "border": "#e8e8e8",
            "log_bg": "#1e1e2e",
            "log_text": "#cdd6f4",
            "log_info": "#89b4fa",
            "risk_medium_fg": "#d46b08",
            "risk_medium_bg": "#fff7e6",
            "risk_high_fg": "#cf1322",
            "risk_high_bg": "#fff1f0",
        }

        self.root.configure(bg=self.colors["bg"])
        self.check_vars: dict[str, tk.BooleanVar] = {}
        self.is_running = False

        self.setup_ui()

        # 全局日志回调
        global log_callback
        log_callback = self.append_log

        # 启动后打印系统信息
        self.log_system_info()

    def log_system_info(self) -> None:
        log(f"{APP_NAME} v{__version__}")
        log(f"计算机名: {socket.gethostname()}")
        log(f"操作系统: {get_windows_product_name()}")
        log("工具已就绪，请选择修复项目后点击右侧按钮开始。")

    def setup_ui(self) -> None:
        # ========== 顶部标题栏 ==========
        header = tk.Frame(self.root, bg=self.colors["primary"], height=84)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        title_frame = tk.Frame(header, bg=self.colors["primary"])
        title_frame.pack(expand=True)

        tk.Label(
            title_frame,
            text="🖨  Windows 打印机共享修复工具",
            font=("Microsoft YaHei UI", 20, "bold"),
            fg="white",
            bg=self.colors["primary"],
        ).pack(pady=(10, 0))

        tk.Label(
            title_frame,
            text=f"计算机: {socket.gethostname()}  |  v{__version__}  |  WqlSoft 原版脚本 · linpeng2026 GUI 维护",
            font=("Microsoft YaHei UI", 10),
            fg="#dbeafe",
            bg=self.colors["primary"],
        ).pack(pady=(2, 10))

        # 底部版权（先于主内容区域 pack，确保始终可见）
        footer = tk.Label(
            self.root,
            text="基于 WqlSoft 原版脚本  |  GUI 版 - Python tkinter  |  MIT License  |  请以管理员身份运行",
            font=("Microsoft YaHei UI", 9),
            fg=self.colors["text_secondary"],
            bg=self.colors["bg"],
        )
        footer.pack(side=tk.BOTTOM, pady=(0, 8))

        # ========== 主内容区域 ==========
        main_container = tk.Frame(self.root, bg=self.colors["bg"])
        main_container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # --- 左侧：修复选项卡片 ---
        left_frame = tk.Frame(main_container, bg=self.colors["bg"])
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        card = tk.Frame(
            left_frame,
            bg=self.colors["card"],
            highlightbackground=self.colors["border"],
            highlightthickness=1,
        )
        card.pack(fill=tk.BOTH, expand=True)

        # 卡片标题
        card_header = tk.Frame(card, bg=self.colors["card"])
        card_header.pack(fill=tk.X, padx=16, pady=(14, 6))

        tk.Label(
            card_header,
            text="修复项目",
            font=("Microsoft YaHei UI", 14, "bold"),
            fg=self.colors["text"],
            bg=self.colors["card"],
        ).pack(side=tk.LEFT)

        # 全选 / 取消
        btn_frame = tk.Frame(card_header, bg=self.colors["card"])
        btn_frame.pack(side=tk.RIGHT)

        select_all_btn = tk.Label(
            btn_frame,
            text="全选",
            font=("Microsoft YaHei UI", 10),
            fg=self.colors["primary"],
            bg=self.colors["card"],
            cursor="hand2",
        )
        select_all_btn.pack(side=tk.LEFT, padx=(0, 8))
        select_all_btn.bind("<Button-1>", lambda e: self.select_all())

        deselect_btn = tk.Label(
            btn_frame,
            text="取消",
            font=("Microsoft YaHei UI", 10),
            fg=self.colors["text_secondary"],
            bg=self.colors["card"],
            cursor="hand2",
        )
        deselect_btn.pack(side=tk.LEFT)
        deselect_btn.bind("<Button-1>", lambda e: self.deselect_all())

        # 滚动区域
        canvas = tk.Canvas(card, bg=self.colors["card"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(card, orient=tk.VERTICAL, command=canvas.yview)
        self.check_frame = tk.Frame(canvas, bg=self.colors["card"])

        self.check_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas_window = canvas.create_window((0, 0), window=self.check_frame, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(canvas_window, width=e.width))
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0), pady=(0, 8))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 4), pady=(0, 8))

        # 鼠标滚轮绑定（仅鼠标位于列表区域时生效）
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", on_mousewheel))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

        # 创建复选框
        for item in ALL_FIXES:
            var = tk.BooleanVar(value=item.default_enabled)
            self.check_vars[item.name] = var

            item_frame = tk.Frame(self.check_frame, bg=self.colors["card"])
            item_frame.pack(fill=tk.X, padx=12, pady=3)

            cb = tk.Checkbutton(
                item_frame,
                text="",
                variable=var,
                bg=self.colors["card"],
                activebackground=self.colors["card"],
                highlightthickness=0,
            )
            cb.pack(side=tk.LEFT)

            label_frame = tk.Frame(item_frame, bg=self.colors["card"])
            label_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

            title_row = tk.Frame(label_frame, bg=self.colors["card"])
            title_row.pack(anchor=tk.W, fill=tk.X)

            tk.Label(
                title_row,
                text=item.name,
                font=("Microsoft YaHei UI", 11, "bold"),
                fg=self.colors["text"],
                bg=self.colors["card"],
                anchor=tk.W,
            ).pack(side=tk.LEFT)

            if item.risk in RISK_LABELS:
                if item.risk == RISK_HIGH:
                    fg, bg = self.colors["risk_high_fg"], self.colors["risk_high_bg"]
                else:
                    fg, bg = self.colors["risk_medium_fg"], self.colors["risk_medium_bg"]
                tk.Label(
                    title_row,
                    text=RISK_LABELS[item.risk],
                    font=("Microsoft YaHei UI", 8, "bold"),
                    fg=fg,
                    bg=bg,
                    padx=5,
                    pady=1,
                ).pack(side=tk.LEFT, padx=(6, 0))

            tk.Label(
                label_frame,
                text=item.description,
                font=("Microsoft YaHei UI", 9),
                fg=self.colors["text_secondary"],
                bg=self.colors["card"],
                anchor=tk.W,
                justify=tk.LEFT,
            ).pack(anchor=tk.W)

        # --- 右侧：操作按钮和日志 ---
        right_frame = tk.Frame(main_container, bg=self.colors["bg"])
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(12, 0))

        # 按钮卡片
        btn_card = tk.Frame(
            right_frame,
            bg=self.colors["card"],
            highlightbackground=self.colors["border"],
            highlightthickness=1,
        )
        btn_card.pack(fill=tk.X, pady=(0, 10))

        btn_inner = tk.Frame(btn_card, bg=self.colors["card"])
        btn_inner.pack(fill=tk.X, padx=16, pady=12)

        # 一键修复按钮
        self.fix_all_btn = tk.Button(
            btn_inner,
            text="一键修复全部",
            font=("Microsoft YaHei UI", 13, "bold"),
            bg=self.colors["primary"],
            fg="white",
            activebackground=self.colors["primary_hover"],
            activeforeground="white",
            relief=tk.FLAT,
            cursor="hand2",
            height=2,
            command=self.start_fix_all,
        )
        self.fix_all_btn.pack(fill=tk.X, pady=(0, 8))

        # 修复选中按钮
        self.fix_selected_btn = tk.Button(
            btn_inner,
            text="修复选中项目",
            font=("Microsoft YaHei UI", 11),
            bg=self.colors["success"],
            fg="white",
            activebackground="#73d13d",
            activeforeground="white",
            relief=tk.FLAT,
            cursor="hand2",
            height=2,
            command=self.start_fix_selected,
        )
        self.fix_selected_btn.pack(fill=tk.X, pady=(0, 8))

        # 仅重启后台服务
        self.restart_btn = tk.Button(
            btn_inner,
            text="仅重启打印后台服务",
            font=("Microsoft YaHei UI", 11),
            bg=self.colors["warning"],
            fg="white",
            activebackground="#ffc069",
            activeforeground="white",
            relief=tk.FLAT,
            cursor="hand2",
            height=1,
            command=self.restart_spooler_only,
        )
        self.restart_btn.pack(fill=tk.X, pady=(0, 2))

        # 进度条
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "PSF.Horizontal.TProgressbar",
            troughcolor="#e8e8e8",
            background=self.colors["primary"],
            bordercolor="#e8e8e8",
            lightcolor=self.colors["primary"],
            darkcolor=self.colors["primary"],
        )
        self.progress = ttk.Progressbar(right_frame, mode="determinate", style="PSF.Horizontal.TProgressbar")
        self.progress.pack(fill=tk.X, pady=(0, 8))

        # 状态标签
        self.status_label = tk.Label(
            right_frame,
            text="就绪 - 等待操作",
            font=("Microsoft YaHei UI", 10),
            fg=self.colors["text_secondary"],
            bg=self.colors["bg"],
            anchor=tk.W,
        )
        self.status_label.pack(fill=tk.X, pady=(0, 6))

        # 日志区域
        log_label_frame = tk.Frame(right_frame, bg=self.colors["bg"])
        log_label_frame.pack(fill=tk.X)
        tk.Label(
            log_label_frame,
            text="执行日志",
            font=("Microsoft YaHei UI", 11, "bold"),
            fg=self.colors["text"],
            bg=self.colors["bg"],
        ).pack(side=tk.LEFT)
        self.clear_log_btn = tk.Label(
            log_label_frame,
            text="清空",
            font=("Microsoft YaHei UI", 10),
            fg=self.colors["primary"],
            bg=self.colors["bg"],
            cursor="hand2",
        )
        self.clear_log_btn.pack(side=tk.RIGHT)
        self.clear_log_btn.bind("<Button-1>", lambda e: self.clear_log())

        self.log_text = scrolledtext.ScrolledText(
            right_frame,
            font=("Consolas", 10),
            bg=self.colors["log_bg"],
            fg=self.colors["log_text"],
            insertbackground="white",
            relief=tk.FLAT,
            wrap=tk.WORD,
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

    def append_log(self, text: str) -> None:
        """添加日志（线程安全）。"""
        self.root.after(0, self._append_log_impl, text)

    def _append_log_impl(self, text: str) -> None:
        self.log_text.insert(tk.END, text)
        self.log_text.see(tk.END)

    def clear_log(self) -> None:
        self.log_text.delete(1.0, tk.END)

    def select_all(self) -> None:
        for var in self.check_vars.values():
            var.set(True)

    def deselect_all(self) -> None:
        for var in self.check_vars.values():
            var.set(False)

    def set_ui_state(self, running: bool) -> None:
        self.is_running = running
        state = tk.DISABLED if running else tk.NORMAL

        if running:
            self.fix_all_btn.config(state=state, text="修复中...", bg="#8c8c8c")
            self.fix_selected_btn.config(state=state, text="修复中...", bg="#8c8c8c")
            self.restart_btn.config(state=state, bg="#8c8c8c")
        else:
            self.fix_all_btn.config(state=state, text="一键修复全部", bg=self.colors["primary"])
            self.fix_selected_btn.config(state=state, text="修复选中项目", bg=self.colors["success"])
            self.restart_btn.config(state=state, bg=self.colors["warning"])

    def update_progress(self, value: int) -> None:
        self.root.after(0, self._update_progress_impl, value)

    def _update_progress_impl(self, value: int) -> None:
        self.progress["value"] = value

    def update_status(self, text: str) -> None:
        self.root.after(0, self._update_status_impl, text)

    def _update_status_impl(self, text: str) -> None:
        self.status_label.config(text=text)

    def confirm_risky(self, items: list[FixItem], mode_name: str) -> bool:
        """执行会降低系统安全性的项目前进行二次确认。"""
        risky = [item for item in items if item.risk != RISK_LOW]
        if not risky:
            return True
        lines = "\n".join(f"  • {item.name}（{RISK_LABELS.get(item.risk, item.risk)}）" for item in risky)
        message = (
            "以下操作会降低系统安全性：\n"
            f"{lines}\n\n"
            "建议仅在可信局域网中临时使用，修复完成后参考 docs/FIXES.md 恢复安全设置。\n\n"
            f"是否继续执行「{mode_name}」？"
        )
        return messagebox.askyesno("安全提示", message, icon="warning", parent=self.root)

    def restart_spooler_only(self) -> None:
        if self.is_running:
            return
        self.set_ui_state(True)
        self.update_status("正在重启打印后台服务...")
        thread = threading.Thread(target=self._run_restart_spooler, daemon=True)
        thread.start()

    def _run_restart_spooler(self) -> None:
        try:
            fix_restart_spooler()
            self.update_status("打印后台服务已重启 - 完成")
            self.root.after(0, self._on_restart_finished, True, "")
        except Exception as e:
            log(f"错误: {e}")
            self.update_status("操作失败")
            self.root.after(0, self._on_restart_finished, False, str(e))

    def _on_restart_finished(self, ok: bool, error: str) -> None:
        self.set_ui_state(False)
        if ok:
            messagebox.showinfo("完成", "打印后台服务已重启！", parent=self.root)
        else:
            messagebox.showerror("错误", error, parent=self.root)

    def start_fix_all(self) -> None:
        if self.is_running:
            return
        items = list(ALL_FIXES)
        if not self.confirm_risky(items, "一键修复全部"):
            self.update_status("已取消操作")
            return
        self.set_ui_state(True)
        self.update_status("正在执行一键修复...")
        self.progress["value"] = 0

        thread = threading.Thread(target=self._run_fixes, args=(list(range(len(ALL_FIXES))), "一键修复"))
        thread.daemon = True
        thread.start()

    def start_fix_selected(self) -> None:
        if self.is_running:
            return

        selected = [i for i, item in enumerate(ALL_FIXES) if self.check_vars[item.name].get()]

        if not selected:
            messagebox.showwarning("提示", "请至少选择一个修复项目！", parent=self.root)
            return

        items = [ALL_FIXES[i] for i in selected]
        if not self.confirm_risky(items, "修复选中项目"):
            self.update_status("已取消操作")
            return

        self.set_ui_state(True)
        self.update_status("正在修复选中项目...")
        self.progress["value"] = 0

        thread = threading.Thread(target=self._run_fixes, args=(selected, "选中修复"))
        thread.daemon = True
        thread.start()

    def _run_fixes(self, indices: list[int], mode_name: str) -> None:
        """在后台线程中运行修复。"""
        total = len(indices)
        try:
            log("=" * 50)
            log(f"开始执行【{mode_name}】- 共 {total} 项")
            log("=" * 50)

            for idx, i in enumerate(indices):
                item = ALL_FIXES[i]
                log("")
                try:
                    item.func()
                    self.update_status(f"[{idx + 1}/{total}] {item.name} - 已完成")
                except Exception as e:
                    log(f"  !! {item.name} 执行失败: {e}")
                    self.update_status(f"[{idx + 1}/{total}] {item.name} - 失败")

                self.update_progress(int((idx + 1) / total * 100))

            log("")
            log("=" * 50)
            log(f"【{mode_name}】全部完成！")
            self.update_status("所有修复已完成")
            self.update_progress(100)

            self.root.after(0, self._on_fixes_finished, total)
        except Exception as e:
            log(f"严重错误: {e}")
            self.update_status("修复过程中发生严重错误")
            self.root.after(0, self._on_fixes_failed, str(e))

    def _on_fixes_finished(self, total: int) -> None:
        self.set_ui_state(False)
        messagebox.showinfo(
            "完成",
            f"修复完成！共执行 {total} 项。\n部分更改可能需要重启计算机才能生效。\n\n建议重启计算机后测试打印机共享。",
            parent=self.root,
        )

    def _on_fixes_failed(self, error: str) -> None:
        self.set_ui_state(False)
        messagebox.showerror("错误", f"修复失败: {error}", parent=self.root)


# ============================================================
# 主入口
# ============================================================
def main(argv: Optional[list[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    # 命令行查看版本（方便打包后做冒烟测试）
    if "--version" in argv or "-V" in argv:
        if sys.stdout is not None:
            try:
                print(f"{APP_NAME} v{__version__}")
            except Exception:
                pass
        return 0

    # 设置 DPI 感知（必须在创建 Tk 窗口之前）
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    # 检查管理员权限
    if not is_admin():
        ret = messagebox.askyesno(
            "需要管理员权限",
            "此工具需要以管理员身份运行才能修改系统设置。\n\n是否以管理员权限重新启动？\n(选择「否」将退出程序)",
        )
        if ret:
            run_as_admin()
        return 0

    root = tk.Tk()
    PrinterShareFixerApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
