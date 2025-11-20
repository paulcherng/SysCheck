@echo off
REM Build script for Windows executable

echo ========================================
echo VM Health Checker - Windows Build
echo ========================================
echo.

REM Check if PyInstaller is installed
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo ERROR: PyInstaller is not installed
    echo Please run: pip install pyinstaller
    exit /b 1
)

REM Check if requirements are installed
echo Checking dependencies...
python -c "import paramiko, pywinrm, yaml, openpyxl, boto3, azure.mgmt.compute, azure.identity, psutil" 2>nul
if errorlevel 1 (
    echo ERROR: Required dependencies are not installed
    echo Please run: pip install -r requirements.txt
    exit /b 1
)

echo.
echo Building Windows executable...
echo.

REM Clean previous build
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist vmhealthcheck.exe del /q vmhealthcheck.exe

REM Build with PyInstaller
pyinstaller --clean vmhealthcheck.spec

if errorlevel 1 (
    echo.
    echo ERROR: Build failed
    exit /b 1
)

REM Copy executable to root directory
if exist dist\vmhealthcheck.exe (
    copy dist\vmhealthcheck.exe vmhealthcheck.exe
    echo.
    echo ========================================
    echo Build completed successfully!
    echo ========================================
    echo.
    echo Executable: vmhealthcheck.exe
    echo Size: 
    dir vmhealthcheck.exe | find "vmhealthcheck.exe"
    echo.
    echo Test the executable:
    echo   vmhealthcheck.exe --help
    echo.
) else (
    echo.
    echo ERROR: Executable not found in dist directory
    exit /b 1
)
