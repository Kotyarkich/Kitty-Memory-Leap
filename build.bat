@echo off
rem Сборка ОДНОГО файла KittyMemoryLeap.exe (Windows). Python и pygame уже внутри.
py -m pip install pygame pyinstaller "setuptools<81"
py -c "from catboshi.synth import make_campaign_score; make_campaign_score('assets/audio')"
if errorlevel 1 exit /b 1
py -m PyInstaller --noconfirm --clean --onefile --windowed --name KittyMemoryLeap --icon assets\icon.ico --add-data "assets;assets" main.py
echo.
echo Готово: dist\KittyMemoryLeap.exe  (один файл - его можно отправить другу)
pause
