@echo off
REM Executa o menu de setup do Bling Sync.
REM Uso (de qualquer pasta):  d:\projetos\bling_sync\run_setup.bat
cd /d "%~dp0"
python "%~dp0scripts\setup.py" %*
pause
