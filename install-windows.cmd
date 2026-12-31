@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "SRC=%~dp0"
if not defined LOCALAPPDATA exit /b 1
set "HOMEFT=%LOCALAPPDATA%\FreqAI-Shariah"
if exist "%HOMEFT%" (
 echo STOP: Dosja "%HOMEFT%" ekziston. Nuk do te mbishkruhet asgje.
 exit /b 1
)
if not exist "%SRC%windows\run.py" (
 echo Nxirre ZIP-in komplet para instalimit.
 exit /b 1
)
set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
"%PS%" -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $v=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'; $b=[int]$v.CurrentBuildNumber; Write-Host ('Windows build '+$b); if(-not [Environment]::Is64BitOperatingSystem -or $b -lt 10240 -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64'){throw 'Kerkohet Windows x64 dhe terminal 64-bit.'}; if(([IO.DriveInfo]::new([IO.Path]::GetPathRoot($env:HOMEFT))).AvailableFreeSpace -lt 15GB){throw 'Liro 15 GB per instalimin dhe modelet.'}; if($b -lt 19045){exit 2}; if($b -lt 22000){Write-Warning 'Kontrollo mbeshtetjen ESU te Windows 10 para perdorimit.'}"
if errorlevel 3 exit /b 1
if errorlevel 2 (
 echo KUJDES: Windows shume i vjeter. Rekomandohet backup dhe perditesim para instalimit.
 echo Instalimi shkarkon paketa nga interneti. Nuk nis monitorimin.
 choice /C YN /M "Vazhdo vetem instalimin lokal"
 if errorlevel 2 exit /b 1
) else (
 if errorlevel 1 exit /b 1
)
mkdir "%HOMEFT%" || exit /b 1
cd /d "%HOMEFT%" || exit /b 1
mkdir tmp || exit /b 1
set "TEMP=%HOMEFT%\tmp"
set "TMP=%TEMP%"
for /f "tokens=1 delims==" %%V in ('set UV_ 2^>nul') do set "%%V="
set "UV_CACHE_DIR=%HOMEFT%\cache"
set "UV_PYTHON_INSTALL_DIR=%HOMEFT%\python"
set "UV_PYTHON_BIN_DIR=%HOMEFT%\bin"
set "UV_LINK_MODE=copy"
set "UV_CONCURRENT_DOWNLOADS=2"
set "VIRTUAL_ENV="
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
"%PS%" -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; $hash='6183584b554ee33119f58fde4fb7b30bbabc31515a8b4f6bcc7933dc9810c97b'; $r=Invoke-RestMethod 'https://pypi.org/pypi/uv/0.13.15/json'; $w=@($r.urls | Where-Object { $_.filename -eq 'uv-0.13.15-py3-none-win_amd64.whl' }); if($w.Count -ne 1 -or $w[0].digests.sha256 -ne $hash -or $w[0].url -notlike 'https://files.pythonhosted.org/*'){throw 'Kontrolli i burimit deshtoi'}; Invoke-WebRequest -UseBasicParsing -Uri $w[0].url -OutFile 'tmp\uv.zip'; if((Get-FileHash 'tmp\uv.zip' -Algorithm SHA256).Hash -ne $hash){throw 'SHA256 nuk perputhet'}; Expand-Archive -LiteralPath 'tmp\uv.zip' -DestinationPath 'tmp\wheel'; $tool=Get-ChildItem 'tmp\wheel' -Filter uv.exe -File -Recurse; Copy-Item -LiteralPath $tool.FullName -Destination 'uv.exe'"
if errorlevel 1 goto fail
".\uv.exe" python install --no-config --no-registry --no-bin 3.12 || goto fail
".\uv.exe" venv --no-config --no-python-downloads --managed-python --python 3.12 env || goto fail
".\uv.exe" pip install --no-config --python env\Scripts\python.exe --only-binary :all: --default-index https://pypi.org/simple "freqtrade[freqai]==2026.11" "catboost==1.2.10" || goto fail
".\uv.exe" pip check --no-config --python env\Scripts\python.exe || goto fail
"env\Scripts\python.exe" -I -X utf8 "%SRC%windows\install.py" || goto fail
echo Instalimi perfundoi. Lexo "%HOMEFT%\WINDOWS.md".
echo Nisja e mevonshme: "%HOMEFT%\Start.cmd"
exit /b 0
:fail
echo Instalimi nuk perfundoi. Skedaret e pjesshem mbeten ne "%HOMEFT%". Asgje nuk u fshi.
exit /b 1
