@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

set "VENV_DIR=%~dp0.venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "VENV_PYW=%VENV_DIR%\Scripts\pythonw.exe"

set "HAS_UV=0"
where uv >nul 2>nul
if !errorlevel!==0 set "HAS_UV=1"

if not exist "%VENV_PY%" (
    echo [Arinst Studio] Pervyj zapusk: sozdanie virtualnogo okruzheniya...
    if "!HAS_UV!"=="1" (
        uv venv "%VENV_DIR%"
    ) else (
        where py >nul 2>nul
        if !errorlevel!==0 (
            py -3 -m venv "%VENV_DIR%"
        ) else (
            where python >nul 2>nul
            if !errorlevel!==0 (
                python -m venv "%VENV_DIR%"
            ) else (
                echo [Oshibka] Python 3.10+ ne najden. Ustanovite Python s python.org
                pause
                exit /b 1
            )
        )
    )
)

"%VENV_PY%" -c "import dearpygui, serial, numpy, PIL" >nul 2>nul
if !errorlevel! neq 0 (
    echo [Arinst Studio] Ustanovka zavisimostej iz requirements.txt...
    if "!HAS_UV!"=="1" (
        uv pip install --python "%VENV_PY%" -r requirements.txt
    ) else (
        "%VENV_PY%" -m pip --version >nul 2>nul
        if !errorlevel! neq 0 "%VENV_PY%" -m ensurepip --upgrade
        "%VENV_PY%" -m pip install --upgrade pip
        "%VENV_PY%" -m pip install -r requirements.txt
    )
    if !errorlevel! neq 0 (
        echo [Oshibka] Ne udalos ustanovit zavisimosti.
        pause
        exit /b 1
    )
)

if exist "%VENV_PYW%" (
    start "" "%VENV_PYW%" -m arinst_studio.main
) else (
    "%VENV_PY%" -m arinst_studio.main
    if !errorlevel! neq 0 pause
)
