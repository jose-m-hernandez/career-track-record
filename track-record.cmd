@echo off
rem Run track-record from this folder, with nothing to install. Needs Python 3.9 or later.
setlocal
where py >nul 2>nul
if %ERRORLEVEL%==0 (
  py -3 "%~dp0track-record" %*
) else (
  python "%~dp0track-record" %*
)
exit /b %ERRORLEVEL%
