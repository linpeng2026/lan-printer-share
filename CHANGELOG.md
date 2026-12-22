# 更新日志

本项目的所有重要变更都记录在此文件中。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

## [2.1.0] - 2026-12-22

### 新增

- 应用图标 `assets/icon.ico` / `assets/icon.png`，并打包进 EXE 与窗口图标。
- EXE 版本信息资源 `version_info.txt`（文件版本、产品名称、版权信息等）。
- 单元测试 `tests/test_core.py`，以及 `pyproject.toml`（项目元数据、Ruff、Pytest 配置）和 `requirements-dev.txt`。
- GitHub Actions 持续集成（Ruff、Pytest、Windows 打包冒烟测试）与标签自动发布工作流。
- Dependabot 配置、Issue 表单、PR 模板、`SECURITY.md`、`CONTRIBUTING.md`、`CODE_OF_CONDUCT.md`、`docs/FIXES.md`、`README_EN.md`。
- 界面中的「中风险 / 高风险」标记与执行前安全确认对话框；「关闭 Defender 防火墙」默认不勾选。
- 命令行参数 `--version`，便于验证打包产物。
- 防火墙规则同时兼容中文 / 英文系统规则组名。
- 可选的 `redist/` 目录说明：缺少该目录时也能正常打包。

### 变更

- 重写 `README.md`：补充徽章、截图、目录、安全提示、常见问题与恢复命令，并修正失效的占位链接。
- 原版 BAT 脚本移动至 `legacy/` 目录，并补充编码与使用说明。
- 重构注册表辅助函数（`split_reg_path`），去除重复的注册表项与重复的 LPD 分支。
- 优化界面视觉：调整字体层级、风险徽标、底部版权与进度条样式，修复列表区域滚轮绑定范围。
- 更新 `.gitignore`（不再忽略 `PrinterShareFixer.spec`），新增 `.gitattributes` 与 `.editorconfig`。
- 更新 `build.bat`：检查 Python 环境、显示步骤与错误提示、清理旧产物。
- 更新 `PrinterShareFixer.spec`：使用 `SPECPATH` 定位资源、支持图标与版本信息、`redist/` 改为可选并去重 DLL。

### 修复

- 修复 `_fix_dll_search_path()` 中 `ctypes` 尚未导入导致 `SetDllDirectoryW` 分支静默失效的问题，并保持 `os.add_dll_directory` 返回句柄的引用。
- 修复 PyInstaller 无控制台模式下 `print` 可能因 `sys.stdout is None` 报错的问题。
- 修复后台线程直接操作 Tkinter 控件 / 弹窗导致的线程安全问题，统一通过 `root.after` 回到主线程更新界面。
- 修复管理员提权重启时参数重复包含可执行文件路径的问题。
- 修复 DPI 感知在创建 Tk 窗口之后才设置、导致高分屏模糊的问题。
- 修复 Windows 11 在注册表中仍显示为「Windows 10」的问题。
- 修复 `secedit` 临时文件在异常情况下未清理的问题。

## [2.0.0] - 2024-12-14

### 新增

- GUI 图形界面版本（Python + tkinter）
- 14 项修复功能，可自由选择
- 实时进度条和日志显示
- 自动请求管理员权限（UAC 提权）
- Win7 SP1 ~ Win11 全兼容（内置 VC++ 运行时库）

### 改进

- 从原版 BAT 脚本升级为 Python GUI
- 修复项目可单独选择执行
- 增加执行状态提示和日志记录
- 网络类型自动设置为专用网络

### 修复

- 修复 0x80004005 SMB 客户端不安全身份验证问题
- 修复 0x0000011b 打印机共享错误
- 修复 0x80070043 网络名称无效问题
- 修复 709 错误（RPC 加密级别）

## [1.0.0] - 2024-04-12

### 新增

- 原版 BAT 脚本
- 基础打印机共享修复功能
- 注册表优化
- 防火墙配置
- SMB1 支持
- LPD/LPR 打印服务
