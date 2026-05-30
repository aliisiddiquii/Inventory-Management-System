@echo off
REM Database Backup Script for Windows (MySQL Workbench compatible)
REM Update MYSQL_BIN if needed.

set MYSQL_BIN=C:\Program Files\MySQL\MySQL Server 8.0\bin
set DB_NAME=inventory_management
set DB_USER=root
set DB_PASSWORD=your_password
set BACKUP_DIR=%~dp0backups

if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

set TIMESTAMP=%date:~-4%%date:~4,2%%date:~7,2%_%time:~0,2%%time:~3,2%%time:~6,2%
set TIMESTAMP=%TIMESTAMP: =0%
set OUTPUT_FILE=%BACKUP_DIR%\%DB_NAME%_%TIMESTAMP%.sql

"%MYSQL_BIN%\mysqldump.exe" -u%DB_USER% -p%DB_PASSWORD% --single-transaction --routines --triggers %DB_NAME% > "%OUTPUT_FILE%"

echo Backup completed: %OUTPUT_FILE%
