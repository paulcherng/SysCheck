@echo off
REM CI System Test Script for VM Health Checker (Windows)
REM This script runs system tests in a CI/CD environment

echo =========================================
echo VM Health Checker - System Tests
echo =========================================

REM Check for required environment variables
if "%TEST_INVENTORY_FILE%"=="" (
    echo ERROR: TEST_INVENTORY_FILE environment variable not set
    echo Please set TEST_INVENTORY_FILE to point to your test inventory JSON file
    exit /b 1
)

if not exist "%TEST_INVENTORY_FILE%" (
    echo ERROR: Test inventory file not found: %TEST_INVENTORY_FILE%
    exit /b 1
)

REM Set output directory
if "%OUTPUT_DIR%"=="" set OUTPUT_DIR=test_results
if not exist "%OUTPUT_DIR%" mkdir "%OUTPUT_DIR%"

echo.
echo Configuration:
echo   Inventory: %TEST_INVENTORY_FILE%
echo   Output: %OUTPUT_DIR%
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: python not found
    exit /b 1
)

REM Check if vmhealthcheck executable exists
if exist "vmhealthcheck.exe" (
    echo Using vmhealthcheck.exe executable
    set EXECUTABLE=vmhealthcheck.exe
) else if exist "dist\vmhealthcheck.exe" (
    echo Using dist\vmhealthcheck.exe executable
    set EXECUTABLE=dist\vmhealthcheck.exe
) else if exist "main.py" (
    echo Using python main.py
    set EXECUTABLE=python main.py
) else (
    echo ERROR: vmhealthcheck.exe executable or main.py not found
    exit /b 1
)

REM Run system tests
echo.
echo Running system tests...
echo.

python tests\system\run_system_tests.py --inventory "%TEST_INVENTORY_FILE%" --output "%OUTPUT_DIR%" --verbose

set EXIT_CODE=%ERRORLEVEL%

echo.
echo =========================================
if %EXIT_CODE%==0 (
    echo √ All system tests passed
) else (
    echo × Some system tests failed
)
echo =========================================
echo.
echo Test results saved to: %OUTPUT_DIR%
echo   - system_test_results.json
echo   - system_test_log.txt
echo.

exit /b %EXIT_CODE%
