@echo off
rem Lanceur Windows de GreasED : trouve Python et affiche les erreurs éventuelles.
chcp 65001 >nul
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo Python est introuvable sur cet ordinateur.
    echo Installez-le depuis https://www.python.org/downloads/ puis relancez ce fichier.
    pause
    exit /b 1
)

%PY% -c "import sys; assert sys.version_info >= (3, 8)" 2>nul
if errorlevel 1 (
    echo La commande "%PY%" ne lance pas un Python 3.8 ou plus récent.
    echo Si la boutique Microsoft s'ouvre, Python n'est pas réellement installé :
    echo installez-le depuis https://www.python.org/downloads/
    pause
    exit /b 1
)

%PY% lancer_greased.pyw
if errorlevel 1 (
    echo.
    echo GreasED s'est arrêté avec une erreur. Le détail est ci-dessus
    echo et dans le fichier greased-erreur.txt.
    pause
)
