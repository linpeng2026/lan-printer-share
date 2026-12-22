<div align="center">
  <img src="assets/icon.png" alt="Printer Share Fixer icon" width="112" />

  <h1>Printer Share Fixer</h1>

  <p>A one-click GUI tool that fixes LAN printer sharing problems on Windows 10 / 11.</p>

  <p>
    <a href="https://github.com/linpeng2026/lan-printer-share/actions/workflows/ci.yml"><img src="https://github.com/linpeng2026/lan-printer-share/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
    <a href="https://github.com/linpeng2026/lan-printer-share/releases"><img src="https://img.shields.io/github/v/release/linpeng2026/lan-printer-share?sort=semver&display_name=tag" alt="Release"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT"></a>
    <img src="https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white" alt="Platform: Windows 10 | 11">
    <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white" alt="Python 3.8+"></a>
  </p>

  <p><a href="README.md">简体中文</a> · <strong>English</strong></p>
</div>

> [!WARNING]
> This tool modifies registry keys, firewall rules and system services. Some fixes (enabling Guest / SMB1, relaxing SMB and NTLM restrictions, disabling the firewall) **reduce system security**. Use it only on a **trusted LAN**, preferably temporarily, and restore the security settings afterwards. **Do not use it on company or domain-joined computers without administrator approval.**

## Features

- **14 selectable fixes** covering registry, firewall, SMB, LPD/LPR, services and Group Policy.
- **Modern tkinter GUI** with live progress, colored logs, risk badges and a confirmation dialog before risky operations.
- **Safer defaults**: the "Disable Windows Defender Firewall" fix is high-risk and unchecked by default.
- **Auto elevation** via UAC; single-file EXE with no Python installation required.
- **Legacy BAT script** from WqlSoft kept in [`legacy/`](legacy/) for Windows 7 or command-line users.
- **CI/CD**: Ruff lint, Pytest tests, Windows build smoke test, and tag-triggered GitHub Releases.

## Quick Start

### Download the EXE (recommended)

1. Download the latest `PrinterShareFixer-v*-win-x64.zip` (or `PrinterShareFixer-v*-win-x64.exe`) from [Releases](https://github.com/linpeng2026/lan-printer-share/releases/latest).
2. Extract and run `打印机共享修复工具.exe`, then approve the UAC prompt.
3. Select the fixes you need and click **一键修复全部** (Fix All) or **修复选中项目** (Fix Selected).
4. **Reboot** and test printer sharing again.

> [!NOTE]
> The EXE is not code-signed, so Windows SmartScreen may show a warning. Click "More info → Run anyway". You can also run from source or build it yourself.

### Run from source

Requires Windows 10 / 11 and Python 3.8+ (3.9–3.13 recommended). No third-party runtime dependencies:

```powershell
git clone https://github.com/linpeng2026/lan-printer-share.git
cd lan-printer-share
python PrinterShareFixer.py
```

### Build the EXE

```powershell
python -m pip install -r requirements-dev.txt
python -m PyInstaller PrinterShareFixer.spec --clean --noconfirm
# Output: dist\打印机共享修复工具.exe
```

Or simply run `build.bat`.

## Fixes Overview

| # | Fix | Purpose | Risk |
|---|-----|---------|------|
| 1 | Enable Guest account | Allow anonymous / guest access to shared printers | Medium |
| 2 | Configure firewall rules | Allow File and Printer Sharing and Network Discovery | Low |
| 3 | Open LPR/LPD ports | Allow inbound TCP 515 and 721-731 | Low |
| 4 | Registry security settings | Relax SMB signing, NTLM, anonymous access and insecure guest logon (0x80004005, 0x80070043) | Medium |
| 5 | Printer registry settings | Fix RPC privacy level (0x0000011b / 709), Point and Print, driver search | Medium |
| 6 | Disable Defender Firewall | Turn off Windows Firewall for all profiles (**unchecked by default, usually unnecessary**) | High |
| 7 | Set networks to Private | Change known network profiles to Private and hide the location wizard | Low |
| 8 | Enable SMB1 | Enable the SMB 1.0 protocol via DISM | Medium |
| 9 | Install LPD service | Install LPD/LPR printing features via DISM | Low |
| 10 | Configure services | Start Browser, FDResPub, SSDPSRV, upnphost; enable NetBIOS over TCP/IP | Low |
| 11 | Fix network access rights | Clear "Deny access to this computer from the network" via secedit | Medium |
| 12 | Disable hidden shares | Disable C$/D$/Admin$ shares, clean null-session pipes and disconnect mapped drives | Low |
| 13 | Refresh Group Policy | Run `gpupdate /force` | Low |
| 14 | Restart Print Spooler | Restart the Print Spooler service | Low |

For details, side effects and rollback commands, see [docs/FIXES.md](docs/FIXES.md) (Chinese).

## Security Notes

- Use only on trusted home / small-office LANs.
- Start with the low-risk fixes; you usually do **not** need to disable the firewall or enable SMB1.
- After fixing, re-enable the firewall (`netsh advfirewall set allprofiles state on`), disable Guest (`net user guest /active:no`), and turn SMB1 off again when it is no longer needed.
- Create a System Restore point before running the tool.
- "Disable hidden shares" runs `net use * /del /y`, which disconnects all mapped network drives.
- Some changes require a reboot.

## Project Structure

See the [Chinese README](README.md#目录结构) for the full directory tree.

## Contributing

Issues and pull requests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting code, and follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Credits

- **WqlSoft** – author of the original BAT script.
- **二虎电脑** – shared and promoted the original tool.
- Everyone who reported issues and suggested improvements.

## License

[MIT](LICENSE) © 2024 WqlSoft; GUI version maintained by linpeng2026.
