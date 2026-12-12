@echo off
rem Corre el proyecto de dengue Piura: Docker o Python local si no hay Docker
cd /d "%~dp0"

where docker >nul 2>nul
if %errorlevel%==0 (
    docker info >nul 2>nul
    if %errorlevel%==0 (
        echo [correr] Usando Docker...
        docker compose up --build
        goto :fin
    )
)

echo [correr] Docker no disponible; usando Python local con uv...
where uv >nul 2>nul
if not %errorlevel%==0 (
    echo ERROR: no hay Docker ni uv. Instala Docker Desktop o uv: https://docs.astral.sh/uv/
    exit /b 1
)
if not exist .venv uv venv
uv pip install -r requirements.txt
uv run python src\run_all.py

:fin
echo.
echo Salida para Power BI: salida\powerbi_dengue_piura.csv
pause
