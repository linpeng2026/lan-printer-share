@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo   打印机共享修复工具 - 本地打包脚本
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.9 及以上版本并加入 PATH。
    pause
    exit /b 1
)

echo [1/3] 安装打包依赖...
python -m pip install -r requirements-dev.txt -q
if errorlevel 1 (
    echo [错误] 依赖安装失败，请检查网络或 pip 配置。
    pause
    exit /b 1
)

echo [2/3] 清理旧产物并打包...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
python -m PyInstaller PrinterShareFixer.spec --clean --noconfirm
if errorlevel 1 (
    echo [错误] PyInstaller 打包失败，请查看上方日志。
    pause
    exit /b 1
)

echo [3/3] 打包完成！
echo EXE 文件位置: dist\打印机共享修复工具.exe
echo.
echo 提示: 如需兼容 Windows 7，可将 VC++ 运行时 DLL 放入 redist\ 目录后重新打包。
echo.
pause
exit /b 0
