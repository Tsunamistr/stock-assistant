@echo off
chcp 65001 >nul
set PYTHONPATH=src
python -m stock_assistant %*
pause
