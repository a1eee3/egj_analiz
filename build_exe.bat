@echo off
chcp 65001 >nul
echo Установка PyInstaller...
python -m pip install pyinstaller
echo Сборка AgroMost.exe...
python -m PyInstaller --onefile --name AgroMost --console --hidden-import sqlite3 --hidden-import unittest --hidden-import dataclasses --hidden-import abc launcher.py
copy /Y dist\AgroMost.exe AgroMost.exe
echo.
echo Готово: AgroMost.exe лежит рядом с папками db и code. Запускайте двойным щелчком.
pause
