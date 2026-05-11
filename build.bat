@echo off
chcp 65001 >nul
echo ============================================
echo   iOSRealRun-cli-17 发行版构建脚本
echo ============================================
echo.

REM 检查 Python 是否可用
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未找到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

echo [1/4] 安装构建依赖...
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] 依赖安装失败
    pause
    exit /b 1
)

echo.
echo [2/4] 清空旧的构建产物...
if exist build rmdir /s /q build
if exist dist\iOSRealRun rmdir /s /q dist\iOSRealRun
if exist dist\iOSRealRun.exe del /q dist\iOSRealRun.exe
if exist iOSRealRun.zip del /q iOSRealRun.zip

echo.
echo [3/4] 开始 PyInstaller 打包（这可能需要几分钟）...
pyinstaller iOSRealRun.spec
if errorlevel 1 (
    echo [ERROR] 打包失败
    pause
    exit /b 1
)

echo.
echo [4/4] 复制配置文件并打包 ZIP...
copy /Y config.yaml dist\iOSRealRun\
copy /Y HNroute.txt dist\iOSRealRun\
copy /Y README.md dist\iOSRealRun\
copy /Y LICENSE dist\iOSRealRun\
del /q dist\iOSRealRun.exe 2>nul

echo.
echo 创建 ZIP 压缩包...
powershell -Command "Compress-Archive -Path 'dist\iOSRealRun\*' -DestinationPath 'iOSRealRun.zip'"

echo.
echo ============================================
echo   构建完成！
echo   输出目录: dist\iOSRealRun\
echo   可执行文件: dist\iOSRealRun\iOSRealRun.exe
echo   ZIP 压缩包: iOSRealRun.zip
echo ============================================
echo.
echo 使用方法:
echo   1. 将 iOSRealRun.zip 解压到目标电脑
echo   （或直接复制 dist\iOSRealRun\ 整个文件夹）
echo   2. 进入文件夹，用管理员权限运行 iOSRealRun.exe
echo   3. 可编辑 config.yaml 修改速度或路线文件
echo   注意: 目标电脑需安装 iTunes 或 Apple 设备驱动
echo ============================================
pause
