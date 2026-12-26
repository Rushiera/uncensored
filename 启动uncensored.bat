@echo off
setlocal
rem uncensored - Strata 本地推理 (Qwen4-35B-A3B abliterated, port 18080)
rem 用法: 双击启动; "启动uncensored.bat stop" 停服; "... status" 看状态
set "STRATA=%LOCALAPPDATA%\Strata\terminal\current\bin\strata.cmd"
set "PRESET=qwen4-abliterated"

if /i "%~1"=="stop" goto stop
if /i "%~1"=="status" goto status

call "%STRATA%" launch --preset "%PRESET%" --restart --yes --no-tui --set vram-reserve-mib=300 --set STRATA_ROUTE_PRIOR=1.5
goto done

:stop
call "%STRATA%" launch --stop --preset "%PRESET%"
goto done

:status
call "%STRATA%" launch --status

:done
echo.
pause
endlocal
