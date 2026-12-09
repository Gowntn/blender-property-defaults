@echo off
setlocal enabledelayedexpansion

rem 构建 Blender 扩展包并校验。
rem
rem 用法：
rem   build.cmd
rem   build.cmd "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
rem
rem 产物：dist\property_defaults-<version>.zip

set "BLENDER=%~1"
if "%BLENDER%"=="" set "BLENDER=C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"

if not exist "%BLENDER%" (
    echo [错误] 找不到 Blender: "%BLENDER%"
    echo        用法: build.cmd "C:\路径\blender.exe"
    exit /b 1
)

set "ROOT=%~dp0"
set "SRC=%ROOT%property_defaults"
set "DIST=%ROOT%dist"

if not exist "%DIST%" mkdir "%DIST%"
del /q "%DIST%\*.zip" 2>nul

echo == 构建 ==
"%BLENDER%" --command extension build --source-dir "%SRC%" --output-dir "%DIST%"
if errorlevel 1 (
    echo [错误] 构建失败
    exit /b 1
)

set "ZIP="
for %%f in ("%DIST%\*.zip") do set "ZIP=%%f"
if "%ZIP%"=="" (
    echo [错误] 没有生成 zip
    exit /b 1
)

echo == 校验 ==
"%BLENDER%" --command extension validate "%ZIP%"
if errorlevel 1 (
    echo [错误] 校验失败
    exit /b 1
)

echo.
echo 产物: %ZIP%
endlocal
