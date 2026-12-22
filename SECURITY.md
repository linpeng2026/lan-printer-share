# 安全策略

## 支持的版本

| 版本 | 是否接收安全更新 |
|------|------------------|
| 2.1.x | ✅ |
| < 2.1 | ❌ |

## 报告安全漏洞

如果你发现了本项目代码或打包产物中的安全漏洞（例如命令注入、提权逻辑缺陷、任意文件写入等），**请不要公开提交 Issue**，而是通过以下方式私下报告：

1. 打开 [Security Advisories](https://github.com/linpeng2026/lan-printer-share/security/advisories/new) 提交私密漏洞报告（推荐）。
2. 如果无法使用该功能，请通过 GitHub 联系维护者 [@linpeng2026](https://github.com/linpeng2026)，并说明问题概要，维护者会提供进一步沟通方式。

报告中请尽量包含：

- 受影响的版本与操作系统；
- 漏洞类型与影响范围；
- 复现步骤或概念验证（PoC）；
- 你建议的修复方案（如果有）。

维护者会尽力在 **7 个工作日**内确认并回复，修复发布后会在 CHANGELOG 与 Release Notes 中致谢（如你希望匿名请注明）。

## 安全风险说明（重要）

本工具的设计目的就是修改 Windows 系统设置来恢复局域网打印机共享，因此**部分修复项本身就会降低系统安全性**，这属于已知的设计取舍，而非代码漏洞：

- 启用 Guest 账户并清空密码；
- 放宽 SMB 签名、NTLM 限制，允许不安全的来宾登录与匿名访问；
- 关闭 Point and Print 的部分驱动安装限制（`RestrictDriverInstallationToAdministrators = 0`）；
- 通过 `secedit` 授予 `guest` / `Everyone` 网络登录权限；
- 启用已被弃用的 SMB1 协议；
- 可选地关闭 Windows Defender 防火墙。

使用前请务必阅读 README 中的 [安全提示](README.md#安全提示) 与 [docs/FIXES.md](docs/FIXES.md)，并遵循以下原则：

- 仅在**可信局域网**中临时使用，修复完成后恢复安全设置；
- 「关闭 Defender 防火墙」默认不勾选，非必要不要使用；
- 不要在已加入域的电脑或公司设备上未经管理员许可使用；
- 运行前创建系统还原点。

## 关于杀毒软件误报

由于本工具会修改注册表、防火墙、启用 Guest / SMB1、调用 `secedit` / `dism` / `netsh` 等系统命令，且 EXE 未购买代码签名证书，部分安全软件可能会给出风险提示或误报。请从本仓库的 **Releases** 页面下载，或直接从源码运行 / 自行打包。

## 依赖安全

- 运行时**不依赖任何第三方 Python 包**，仅使用 Python 标准库，攻击面小。
- 开发与构建依赖（PyInstaller、Pytest、Ruff）通过 Dependabot 自动检查更新。
