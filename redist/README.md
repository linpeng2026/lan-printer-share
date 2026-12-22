# redist/ 目录说明

此目录用于放置 **可选的** VC++ 运行时 DLL（仅打包时使用，不会提交到仓库）。

如果需要在缺少运行库的旧系统（例如 Windows 7 SP1）上运行打包后的 EXE，请从已安装
VC++ 2015-2022 Redistributable 的电脑的 `C:\Windows\System32` 复制以下 DLL 到本目录，
再执行 `build.bat` 或 `pyinstaller PrinterShareFixer.spec --clean --noconfirm`：

- `ucrtbase.dll`
- `vcruntime140.dll`
- `vcruntime140_1.dll`
- `api-ms-win-crt-*.dll`（全部）

没有本目录时也可以正常打包，生成的 EXE 适用于 Windows 10 / 11。

> 注意：这些 DLL 的版权归 Microsoft 所有，请勿将其提交到本仓库。
