@echo off
setlocal
if exist "%~dp0python\python.exe" goto calistir
echo.
echo Kayit Haftasi Rezervasyon Sunucusu - ilk kurulum
for /f "usebackq delims=" %%D in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('Desktop')"`) do set "MASA=%%D"
set "YER="
set /p "YER=Nereye kurulsun? Bos birakip Enter: %MASA% : "
if not defined YER set "YER=%MASA%"
set "HEDEF=%YER%\KayitHaftasi"
echo Kurulum yeri: %HEDEF%
robocopy "%~dp0." "%HEDEF%" /E /XD python /NFL /NDL /NJH /NJS /NP >nul
if not exist "%HEDEF%\sunucu.py" goto hata
echo Python 3.12 indiriliyor, yaklasik 11 MB...
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; $z=Join-Path $env:TEMP 'python-embed.zip'; Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.12.8/python-3.12.8-embed-amd64.zip' -OutFile $z; Expand-Archive -Force $z (Join-Path '%HEDEF%' 'python'); Remove-Item $z"
if not exist "%HEDEF%\python\python.exe" goto hata
powershell -NoProfile -Command "$k=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path '%MASA%' 'Kayit Haftasi.lnk')); $k.TargetPath='%HEDEF%\BASLAT.bat'; $k.WorkingDirectory='%HEDEF%'; $k.Save()"
"%HEDEF%\python\python.exe" "%HEDEF%\sunucu.py" test
echo.
echo Kurulum tamam. Bundan sonra masaustundeki "Kayit Haftasi" kisayoluna tiklayin.
call "%HEDEF%\BASLAT.bat" %*
exit /b
:hata
echo Kurulum basarisiz. Internet baglantisini kontrol edip tekrar deneyin.
pause
exit /b 1
:calistir
"%~dp0python\python.exe" "%~dp0sunucu.py" %*
if errorlevel 1 pause
