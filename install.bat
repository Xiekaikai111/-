@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   抖音去水印下载器 - 环境安装 / 修复
echo ============================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] 创建独立 Python 环境 ...
    where py >nul 2>nul
    if %errorlevel%==0 (
        py -3 -m venv ".venv"
    ) else (
        python -m venv ".venv"
    )
) else (
    echo [1/3] 环境已存在，跳过
)

echo [2/3] 安装依赖 (httpx / playwright) ...
".venv\Scripts\python.exe" -m pip install --upgrade pip -q
".venv\Scripts\python.exe" -m pip install httpx playwright
if errorlevel 1 (
    echo.
    echo [!] 依赖安装失败，试试换国内镜像：
    echo     .venv\Scripts\python.exe -m pip install httpx playwright -i https://pypi.tuna.tsinghua.edu.cn/simple
    pause
    exit /b 1
)

echo [3/3] 完成。
echo.
echo 双击「启动抖音去水印.vbs」开始使用（或桌面快捷方式）。
pause
