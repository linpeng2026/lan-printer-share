<div align="center">
  <img src="assets/icon.png" alt="打印机共享修复工具图标" width="112" />

  <h1>打印机共享修复工具</h1>

  <p>Windows 10 / 11 局域网打印机共享问题一键修复工具（Python + tkinter 图形界面）</p>

  <p>
    <a href="https://github.com/linpeng2026/lan-printer-share/actions/workflows/ci.yml"><img src="https://github.com/linpeng2026/lan-printer-share/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
    <a href="https://github.com/linpeng2026/lan-printer-share/releases"><img src="https://img.shields.io/github/v/release/linpeng2026/lan-printer-share?sort=semver&display_name=tag" alt="Release"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT"></a>
    <img src="https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white" alt="Platform: Windows 10 | 11">
    <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white" alt="Python 3.8+"></a>
    <a href="https://github.com/linpeng2026/lan-printer-share/stargazers"><img src="https://img.shields.io/github/stars/linpeng2026/lan-printer-share?style=social" alt="GitHub stars"></a>
  </p>

  <p><strong>简体中文</strong> · <a href="README_EN.md">English</a></p>
</div>

> [!WARNING]
> 本工具会修改注册表、防火墙、系统服务等设置，其中部分操作（启用 Guest / SMB1、放宽 SMB 与 NTLM 限制、关闭防火墙等）会**降低系统安全性**。请仅在**可信局域网**中临时使用，修复完成后参考 [安全提示](#安全提示) 与 [docs/FIXES.md](docs/FIXES.md) 恢复安全设置。**不要在公司、学校或已加入域的电脑上未经管理员许可使用。**

---

## 目录

- [功能特性](#功能特性)
- [界面预览](#界面预览)
- [快速开始](#快速开始)
- [修复项目](#修复项目)
- [安全提示](#安全提示)
- [常见问题](#常见问题)
- [开发与构建](#开发与构建)
- [目录结构](#目录结构)
- [参与贡献](#参与贡献)
- [致谢](#致谢)
- [许可证](#许可证)

## 功能特性

- **14 项修复功能**：覆盖注册表、防火墙、SMB、LPD/LPR、系统服务、组策略等常见打印机共享问题，可自由勾选。
- **现代图形界面**：Python + tkinter 编写，实时进度条 + 彩色日志，告别黑框命令。
- **安全风险提示**：会降低安全性的修复项带有「中风险 / 高风险」标记，执行前二次确认；「关闭 Defender 防火墙」默认不勾选。
- **自动提权**：启动时自动请求管理员权限（UAC）。
- **开箱即用**：单文件 EXE，无需安装 Python；源码运行也只依赖 Python 标准库。
- **可选旧版脚本**：保留 WqlSoft 原版 BAT 脚本（`legacy/`），方便 Windows 7 或偏好命令行的用户使用。
- **自动化保障**：GitHub Actions 持续集成（Ruff 代码检查、Pytest 单元测试、Windows 打包冒烟测试），打标签自动发布 Release。

### v2.1.0 更新亮点

- 修复 PyInstaller 单文件模式下 DLL 搜索路径与 `print` 日志的潜在崩溃问题，修正管理员提权重启时参数重复的问题。
- 修复后台线程直接操作 Tkinter 控件的线程安全问题。
- 防火墙规则同时兼容中文 / 英文系统；Windows 11 版本号识别更准确。
- 新增应用图标、EXE 版本信息、单元测试、Issue / PR 模板、CI 与自动发布工作流。
- 重写 README 与文档，补充安全说明与恢复建议。

完整记录见 [CHANGELOG.md](CHANGELOG.md)。

## 界面预览

<div align="center">
  <img src="docs/images/screenshot.png" alt="打印机共享修复工具界面截图" width="760" />
</div>

- 左侧：可滚动的修复项目列表，带风险标记，支持「全选 / 取消」。
- 右侧：「一键修复全部」「修复选中项目」「仅重启打印后台服务」三个按钮、进度条与实时日志。

## 快速开始

### 方式一：下载 EXE（推荐）

1. 前往 [Releases](https://github.com/linpeng2026/lan-printer-share/releases/latest) 下载最新版压缩包（`PrinterShareFixer-v*-win-x64.zip`），或直接下载 `PrinterShareFixer-v*-win-x64.exe`。
2. 解压后双击 `打印机共享修复工具.exe`，在 UAC 弹窗中选择「是」。
3. 勾选需要修复的项目，点击「一键修复全部」或「修复选中项目」，根据提示确认。
4. 完成后**重启电脑**，再测试打印机共享。

> [!NOTE]
> 本工具未购买代码签名证书，Windows SmartScreen 可能提示「Windows 已保护你的电脑」。点击「更多信息 → 仍要运行」即可。你也可以从源码运行或自行打包。

### 方式二：从源码运行

需要 Windows 10 / 11 与 Python 3.8+（推荐 3.9 ~ 3.13），无需安装任何第三方依赖：

```powershell
git clone https://github.com/linpeng2026/lan-printer-share.git
cd lan-printer-share
python PrinterShareFixer.py
```

查看版本号（可用于验证环境 / 打包产物）：

```powershell
python PrinterShareFixer.py --version
```

### 方式三：自行打包 EXE

```powershell
# 安装打包依赖
python -m pip install -r requirements-dev.txt

# 打包（产物位于 dist\打印机共享修复工具.exe）
python -m PyInstaller PrinterShareFixer.spec --clean --noconfirm
```

也可以直接双击根目录的 `build.bat`，它会自动安装依赖并完成打包。

## 修复项目

| # | 修复项 | 作用 | 风险 |
|---|--------|------|------|
| 1 | 启用 Guest 账户 | 启用 Guest 并清空密码，解决匿名访问 / 来宾共享问题 | 中 |
| 2 | 配置防火墙规则 | 允许「文件和打印机共享」「网络发现」防火墙规则 | 低 |
| 3 | 开放 LPR/LPD 端口 | 开放入站 TCP 515、721-731 端口 | 低 |
| 4 | 注册表安全设置 | 放宽 SMB 签名、NTLM、匿名访问、来宾登录等限制（解决 0x80004005、0x80070043 等） | 中 |
| 5 | 打印机注册表配置 | 修复 RPC 隐私级别（0x0000011b / 709）、Point and Print、驱动搜索 | 中 |
| 6 | 关闭 Defender 防火墙 | 关闭所有配置文件的 Windows 防火墙（**默认不勾选，通常不需要**） | 高 |
| 7 | 设置网络为专用 | 将已连接过的网络配置改为专用网络，并隐藏网络位置向导 | 低 |
| 8 | 启用 SMB1 协议 | 通过 DISM 启用 SMB 1.0 协议支持 | 中 |
| 9 | 安装 LPD 打印服务 | 安装 LPD / LPR 打印服务组件，便于通过 LPR 方式共享打印机 | 低 |
| 10 | 配置系统服务 | 启动 Browser、FDResPub、SSDPSRV、upnphost 等服务，开启 NetBIOS over TCP/IP | 低 |
| 11 | 修复网络访问权限 | 通过 secedit 清空「拒绝从网络访问此计算机」并授予网络登录权限 | 中 |
| 12 | 禁用隐藏共享 | 禁用 C$ / D$ / Admin$ 等管理共享，清理空会话管道并断开已映射网络驱动器 | 低 |
| 13 | 刷新组策略 | 执行 `gpupdate /force` 让策略立即生效 | 低 |
| 14 | 重启打印后台服务 | 重启 Print Spooler 服务 | 低 |

每一项的具体改动内容、副作用与恢复方法见 **[docs/FIXES.md](docs/FIXES.md)**。

## 安全提示

> [!IMPORTANT]
> 打印机共享修复的本质，是在「安全」与「兼容」之间做取舍。本工具为了兼容旧系统与来宾共享，会放宽多项 Windows 安全策略，请务必了解风险。

- **仅在可信局域网内使用**：例如家庭网络、个人小办公室网络，不要在公共 Wi-Fi、公司内网或已加入域的电脑上随意运行。
- **优先尝试低风险项**：先只勾选「配置防火墙规则」「打印机注册表配置」「重启打印后台服务」等低风险项目；通常**不需要**关闭防火墙或启用 SMB1。
- **修复完成后建议恢复**：重新开启 Windows 防火墙（`netsh advfirewall set allprofiles state on`），禁用不再需要的 Guest 账户（`net user guest /active:no`），并在不需要时关闭 SMB1。
- **先创建系统还原点**：运行前建议创建一个系统还原点，或备份重要数据。
- **会断开网络驱动器**：「禁用隐藏共享」会执行 `net use * /del /y` 断开所有已映射的网络驱动器，请先保存好正在进行的文件操作。
- **需要重启**：部分注册表、DISM 与组策略改动需要重启后才能生效。
- **不提供任何担保**：本工具按「现状」提供，使用风险由使用者自行承担，详见 [LICENSE](LICENSE)。

如果你发现安全问题，请按照 [SECURITY.md](SECURITY.md) 私下报告，不要直接公开敏感细节。

## 常见问题

<details>
<summary><b>运行后提示需要管理员权限？</b></summary>

工具会通过 UAC 自动请求管理员权限，请点击「是」。如果 UAC 被禁用或当前账户不是管理员，请右键 EXE 选择「以管理员身份运行」。
</details>

<details>
<summary><b>Windows SmartScreen 提示「已保护你的电脑」？</b></summary>

这是因为 EXE 没有购买代码签名证书，并非检测到病毒。点击「更多信息 → 仍要运行」即可。你也可以从源码运行，或按照 [开发与构建](#开发与构建) 自行打包。
</details>

<details>
<summary><b>某些修复项失败 / 没有效果？</b></summary>

部分功能依赖 DISM、组策略或特定系统服务，请查看界面右侧的「执行日志」了解具体错误。家庭版系统可能缺少某些组件；修改后通常需要重启电脑才能生效。
</details>

<details>
<summary><b>修复后还是无法共享打印机？</b></summary>

1. 确认主机与客户端在同一局域网、同一网段，且网络类型为「专用网络」。
2. 确认主机已开启打印机共享，且客户端能 `ping` 通主机。
3. 尝试在客户端使用 LPR 方式连接：`\\主机名` 或 `http://主机IP:631/printers/共享名`。
4. 重启主机和客户端的打印后台服务（或直接重启电脑）后再试。
5. 提交 [Issue](https://github.com/linpeng2026/lan-printer-share/issues/new/choose) 时附上系统版本、报错代码与执行日志。
</details>

<details>
<summary><b>支持 Windows 7 吗？</b></summary>

- **旧版 BAT 脚本**（[legacy/](legacy/)）：原版脚本在 Windows 7 SP1 上测试过，推荐 Win7 用户直接使用。
- **GUI 版本**：官方构建面向 Windows 10 / 11 x64。Python 3.9+ 与新版 PyInstaller 已不再官方支持 Windows 7；如确需在 Win7 上运行 GUI，请使用 Python 3.8 并参考 [redist/README.md](redist/README.md) 自行打包验证。
</details>

<details>
<summary><b>如何恢复被修改的系统设置？</b></summary>

最稳妥的方式是使用运行前创建的系统还原点。常见单项恢复命令：

```powershell
# 重新开启 Windows Defender 防火墙
netsh advfirewall set allprofiles state on

# 禁用 Guest 账户
net user guest /active:no

# 关闭 SMB1 协议
DISM /Online /Disable-Feature /FeatureName:SMB1Protocol /norestart

# 删除工具添加的防火墙规则
netsh advfirewall firewall delete rule name="LPR Port"
netsh advfirewall firewall delete rule name="LPD Port"
```

更多注册表项的默认值请参考 [docs/FIXES.md](docs/FIXES.md)。
</details>

<details>
<summary><b>日志保存在哪里？</b></summary>

日志只显示在界面的「执行日志」区域，不会写入磁盘。如需反馈问题，请直接复制日志文本粘贴到 Issue 中。
</details>

## 开发与构建

```powershell
# 1. 创建虚拟环境并安装开发依赖
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt

# 2. 代码检查与格式化
ruff check .
ruff format --check .

# 3. 运行单元测试
pytest -q

# 4. 本地打包
python -m PyInstaller PrinterShareFixer.spec --clean --noconfirm

# 5. 冒烟测试（验证 EXE 可启动并输出版本号）
Start-Process -FilePath "dist\打印机共享修复工具.exe" -ArgumentList "--version" -Wait -PassThru
```

- 推送到 `main` 或提交 PR 时，[CI 工作流](.github/workflows/ci.yml) 会在 `windows-latest` 上执行 Ruff、Pytest 与打包冒烟测试。
- 推送形如 `v2.1.0` 的标签时，[Release 工作流](.github/workflows/release.yml) 会自动打包并创建 GitHub Release。
- 发布新版本前，请同步更新 `PrinterShareFixer.py` 中的 `__version__`、`pyproject.toml`、`version_info.txt` 与 `CHANGELOG.md`。

更多开发约定见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 目录结构

```text
lan-printer-share/
├── .github/
│   ├── ISSUE_TEMPLATE/            # Issue 表单（问题反馈 / 功能建议）
│   ├── workflows/                 # CI 与自动发布工作流
│   ├── dependabot.yml             # 依赖自动更新
│   └── PULL_REQUEST_TEMPLATE.md   # PR 模板
├── assets/
│   ├── icon.ico                   # 应用图标（打包进 EXE）
│   └── icon.png                   # README 展示图标
├── docs/
│   ├── FIXES.md                   # 14 项修复的详细说明与恢复建议
│   └── images/screenshot.png      # 界面截图
├── legacy/
│   ├── README.md                  # 旧版脚本说明
│   └── win10.11打印机共享修复工具.bat  # WqlSoft 原版 BAT（GBK 编码）
├── redist/
│   └── README.md                  # 可选 VC++ 运行时 DLL 说明（DLL 不入库）
├── tests/
│   └── test_core.py               # 核心逻辑单元测试
├── PrinterShareFixer.py           # GUI 主程序（单文件）
├── PrinterShareFixer.spec         # PyInstaller 打包配置
├── version_info.txt               # EXE 版本信息资源
├── build.bat                      # 一键本地打包脚本
├── pyproject.toml                 # 项目元数据 / Ruff / Pytest 配置
├── requirements-dev.txt           # 开发与构建依赖
├── CHANGELOG.md                   # 更新日志
├── CONTRIBUTING.md                # 贡献指南
├── CODE_OF_CONDUCT.md             # 行为准则
├── SECURITY.md                    # 安全策略与漏洞报告
├── LICENSE                        # MIT 许可证
├── README.md                      # 简体中文说明
└── README_EN.md                   # English README
```

## 参与贡献

欢迎提交 Issue 和 Pull Request！

- 提交 Bug 前请先搜索已有 [Issues](https://github.com/linpeng2026/lan-printer-share/issues)，并使用 [问题反馈模板](https://github.com/linpeng2026/lan-printer-share/issues/new/choose)。
- 提交代码前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)，确保 `ruff check .`、`ruff format --check .` 与 `pytest -q` 全部通过。
- 参与本项目即表示你同意遵守 [行为准则](CODE_OF_CONDUCT.md)。

## 致谢

- **WqlSoft**：原版 BAT 脚本作者，完成了打印机共享修复思路与核心命令的最初实现。
- **二虎电脑**：分享并推广了原版工具。
- 所有提交 Issue、反馈问题与改进建议的使用者。

## 许可证

本项目基于 [MIT License](LICENSE) 开源。原版 BAT 脚本版权归 WqlSoft 所有。
