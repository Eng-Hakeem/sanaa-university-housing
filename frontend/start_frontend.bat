@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title Sanaa University Housing - Frontend Launcher

set "FRONTEND_DIR=%~dp0"
if "%FRONTEND_DIR:~-1%"=="\" set "FRONTEND_DIR=%FRONTEND_DIR:~0,-1%"
for %%I in ("%FRONTEND_DIR%\..") do set "ROOT_DIR=%%~fI"
set "BACKEND_DIR=%ROOT_DIR%\backend"
set "FLUTTER_DIR=%FRONTEND_DIR%\student_app"
set "STANDALONE_PY=%FRONTEND_DIR%\web_portal\standalone_preview_server.py"
set "DIRECT_HTML=%FRONTEND_DIR%\فتح_الواجهات_مباشرة.html"

:MENU
cls
echo ======================================================================
echo    منظومة إدارة السكن الجامعي - جامعة صنعاء (مشغل الواجهات Frontend)
echo    يعمل تلقائياً سواء بوجود مجلد backend أو بعد حذفه بالكامل!
echo ======================================================================
echo.
echo   [1] تشغيل الكل: منصة الويب (8001) + تطبيق الطالب Flutter (Windows)
echo   [2] تشغيل وفتح منصة الويب التفاعلية (http://127.0.0.1:8001)
echo   [3] تشغيل منصة الويب بالوضع المستقل (Frontend فقط بدون Backend)
echo   [4] فتح فهرس صفحات HTML5 المباشرة في المتصفح (بدون أي خادم)
echo   [5] تشغيل تطبيق الطالب Flutter على سطح المكتب (Windows App)
echo   [6] تشغيل تطبيق الطالب Flutter على متصفح كروم (Chrome Web)
echo   [0] خروج (Exit)
echo.
set "CHOICE=2"
set /p "CHOICE=اختر رقم التشغيل ثم اضغط Enter (الافتراضي 2): "

if "%CHOICE%"=="1" goto RUN_ALL
if "%CHOICE%"=="2" goto RUN_WEB
if "%CHOICE%"=="3" goto RUN_STANDALONE_ONLY
if "%CHOICE%"=="4" goto RUN_STATIC_HTML
if "%CHOICE%"=="5" goto RUN_FLUTTER_WIN
if "%CHOICE%"=="6" goto RUN_FLUTTER_CHROME
if "%CHOICE%"=="0" exit /b 0
goto RUN_WEB

:START_WEB_SERVER_IF_NEEDED
netstat -ano | findstr /R /C:":8001 .*LISTENING" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] خادم الواجهات يعمل بالفعل على http://127.0.0.1:8001/
    exit /b 0
)
if exist "%BACKEND_DIR%\manage.py" (
    echo [INFO] تم العثور على backend - جاري التشغيل بوضع الربط الحي على http://127.0.0.1:8001/ ...
    start "Sanaa Housing Live Server (8001)" cmd /k "chcp 65001 >nul && cd /d "%BACKEND_DIR%" && py manage.py runserver 127.0.0.1:8001"
    timeout /t 3 /nobreak >nul
) else (
    echo [INFO] مجلد backend غير موجود - جاري تشغيل محرك الواجهات المستقل (Frontend Standalone) على http://127.0.0.1:8001/ ...
    start "Sanaa Housing Frontend Standalone (8001)" cmd /k "chcp 65001 >nul && cd /d "%FRONTEND_DIR%\web_portal" && py standalone_preview_server.py"
    timeout /t 3 /nobreak >nul
)
exit /b 0

:RUN_ALL
call :START_WEB_SERVER_IF_NEEDED
start "" "http://127.0.0.1:8001/accounts/login/"
goto RUN_FLUTTER_WIN

:RUN_WEB
call :START_WEB_SERVER_IF_NEEDED
start "" "http://127.0.0.1:8001/accounts/login/"
echo.
echo تم فتح منصة الويب على الرابط: http://127.0.0.1:8001/accounts/login/
pause
exit /b 0

:RUN_STANDALONE_ONLY
start "Sanaa Housing Frontend Standalone (8002)" cmd /k "chcp 65001 >nul && set FRONTEND_PORT=8002&& cd /d "%FRONTEND_DIR%\web_portal" && py standalone_preview_server.py"
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:8002/accounts/login/"
echo.
echo تم تشغيل واجهات الـ Frontend المستقلة تماماً بدون Backend على: http://127.0.0.1:8002/accounts/login/
pause
exit /b 0

:RUN_STATIC_HTML
start "" "%DIRECT_HTML%"
exit /b 0

:RUN_FLUTTER_WIN
echo [INFO] جاري تشغيل تطبيق الطالب Flutter (Windows) من: %FLUTTER_DIR%
cd /d "%FLUTTER_DIR%"
flutter run -d windows
pause
exit /b 0

:RUN_FLUTTER_CHROME
echo [INFO] جاري تشغيل تطبيق الطالب Flutter (Chrome) من: %FLUTTER_DIR%
cd /d "%FLUTTER_DIR%"
flutter run -d chrome
pause
exit /b 0
