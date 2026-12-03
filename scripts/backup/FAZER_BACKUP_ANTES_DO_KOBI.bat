@echo off
rem Backup dos dados locais do Jarvis e do Safra antes da fusao no Kobi.
rem Feche o Jarvis antes de rodar. Nada nas pastas de origem e alterado.
rem Credenciais do Gerenciador de Credenciais do Windows NAO sao exportadas: continuam onde estao.
setlocal
cd /d "%~dp0..\.."
set PY=python
where py >nul 2>nul && set PY=py -3
%PY% scripts\backup\backup_local.py criar --projeto "%CD%" %*
echo.
pause
