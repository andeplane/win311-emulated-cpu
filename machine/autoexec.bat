@echo off
prompt $p$g
path C:\;C:\DOS;C:\WINDOWS;C:\WINDOWS\SYSTEM
set TEMP=C:\TEMP
if not exist C:\TEMP\NUL md C:\TEMP
cd \WINDOWS
ver
call C:\BOOT.BAT
