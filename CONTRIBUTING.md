# 贡献指南

感谢你愿意为「打印机共享修复工具」做出贡献！无论是反馈问题、改进文档还是提交代码，都非常欢迎。

参与本项目即表示你同意遵守 [行为准则](CODE_OF_CONDUCT.md)。

## 目录

- [报告问题](#报告问题)
- [开发环境](#开发环境)
- [代码规范](#代码规范)
- [测试](#测试)
- [提交信息规范](#提交信息规范)
- [Pull Request 流程](#pull-request-流程)
- [发布流程](#发布流程)

## 报告问题

1. 先搜索 [已有 Issues](https://github.com/linpeng2026/lan-printer-share/issues)，避免重复提交。
2. 使用 [Issue 模板](https://github.com/linpeng2026/lan-printer-share/issues/new/choose) 提交，尽量包含：
   - 工具版本（`v2.1.0` 或源码运行的 commit）；
   - 操作系统版本（如 Windows 11 23H2）以及这台电脑是主机还是客户端；
   - 具体现象与报错代码（如 `0x0000011b`、`0x80004005`、`709`）；
   - 界面右侧的完整「执行日志」；
   - 相关截图或网络环境说明（是否加入域、是否同一网段）。
3. **安全漏洞**请勿公开提交 Issue，按照 [SECURITY.md](SECURITY.md) 私下报告。

## 开发环境

- Windows 10 / 11（x64）
- Python 3.8+（推荐 3.9 ~ 3.13）
- 开发依赖见 `requirements-dev.txt`

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt

# 运行 GUI
python PrinterShareFixer.py

# 本地打包
python -m PyInstaller PrinterShareFixer.spec --clean --noconfirm
```

## 代码规范

- 代码需通过 `ruff check .` 与 `ruff format --check .`（配置见 `pyproject.toml`，行宽 120）。
- 主程序保持**单文件** `PrinterShareFixer.py`，运行时不引入第三方依赖，方便用户直接下载运行。
- 调用系统命令统一使用 `run_cmd()`，不要直接调用 `subprocess.run`。
- 写注册表统一使用 `reg_set_dword()` / `reg_set_sz()` / `reg_delete()`。
- 后台线程中**禁止直接操作 Tkinter 控件或弹窗**，必须通过 `self.root.after(0, ...)` 回到主线程。
- 所有面向用户的日志与提示使用简体中文，并保持与现有风格一致。
- 新增修复项时：
  1. 在 `ALL_FIXES` 中注册 `FixItem`，填写清晰的 `name`、`description`、`risk` 与 `default_enabled`；
  2. 会降低安全性的操作必须标注 `RISK_MEDIUM` 或 `RISK_HIGH`，高风险项默认不勾选；
  3. 在 [docs/FIXES.md](docs/FIXES.md) 中补充改动明细、副作用与恢复方法；
  4. 在 `tests/test_core.py` 中补充或更新测试。
- 注释简洁明了，解释「为什么」而不是复述代码。

## 测试

```powershell
pytest -q
```

- 单元测试位于 `tests/`，覆盖版本一致性、修复项元数据、注册表辅助函数等核心逻辑。
- 涉及界面或系统修改的改动，请先在**虚拟机或测试机**上手动验证，并在 PR 中说明验证结果（Windows 版本、验证了哪些修复项）。
- 请勿在 PR 中提交会真实修改系统设置的自动化测试。

## 提交信息规范

推荐使用 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/) 格式：

```text
<type>(<scope>): <简短描述>
```

常用 `type`：

| type | 说明 |
|------|------|
| `feat` | 新功能 |
| `fix` | 缺陷修复 |
| `docs` | 文档变更 |
| `ci` | CI / 工作流变更 |
| `refactor` | 重构（不改变行为） |
| `test` | 测试相关 |
| `chore` | 构建、依赖、杂项 |

示例：

```text
fix(gui): 修复后台线程直接更新状态栏的问题
docs(readme): 补充安全提示与恢复命令
feat(fix): 新增 xxx 修复项
```

## Pull Request 流程

1. Fork 仓库并从 `main` 创建分支，例如 `fix/gui-thread-safety`。
2. 完成修改，确保以下检查全部通过：

   ```powershell
   ruff check .
   ruff format --check .
   pytest -q
   python -m PyInstaller PrinterShareFixer.spec --clean --noconfirm
   ```

3. 如修改了界面，请在 PR 中附上修改前后的截图。
4. 填写 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md)，说明改动内容、关联 Issue 与测试情况。
5. 等待 CI 通过及维护者 Review。

## 发布流程

> 以下步骤仅维护者需要执行。

1. 同步更新以下位置的版本号：
   - `PrinterShareFixer.py` 中的 `__version__`
   - `pyproject.toml` 中的 `version`
   - `version_info.txt` 中的文件 / 产品版本
2. 在 `CHANGELOG.md` 中整理本次版本变更。
3. 提交并推送 `main`，确认 CI 通过。
4. 创建并推送标签，例如：

   ```powershell
   git tag -a v2.1.0 -m "v2.1.0"
   git push origin v2.1.0
   ```

5. [Release 工作流](.github/workflows/release.yml) 会自动校验标签与 `__version__` 是否一致，在 `windows-latest` 上打包并创建 GitHub Release，附带 `PrinterShareFixer-v2.1.0-win-x64.zip` 与 `打印机共享修复工具.exe`。

## 关于 `legacy/` 中的 BAT 脚本

- 该文件为 **GBK 编码**、中文文件名，以兼容中文 Windows 的 `cmd.exe`；请勿将其转码为 UTF-8 或改变换行符。
- 一般不需要修改它；如确需修改，请下载到本地使用支持 GBK 的编辑器编辑后再提交。
