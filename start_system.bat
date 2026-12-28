@echo off
chcp 65001 >nul
title Sana'a University Student Housing System (Django + SQLite)
cd /d "%~dp0backend"
echo ====================================================================
echo   نظام إدارة السكن الجامعي — جامعة صنعاء (Django + SQLite)
echo   http://127.0.0.1:8001/accounts/login/
echo ====================================================================
py manage.py migrate --noinput
py manage.py seed_housing
py manage.py runserver 127.0.0.1:8001
pause
