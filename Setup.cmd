@echo off
setlocal
call "%~dp0Start.cmd" --setup
if errorlevel 1 exit /b 1
"%~dp0.venv\Scripts\python.exe" -m pip check
if errorlevel 1 exit /b 1
pushd "%~dp0"
".venv\Scripts\python.exe" -c "from analyzer.word_preview import find_libreoffice, INSTALL_MESSAGE; from analyzer.ocr import ensure_language; from tesserocr import PyTessBaseAPI; engine=PyTessBaseAPI(path=str(ensure_language()),lang='eng'); print('English OCR ready'); print(find_libreoffice() or INSTALL_MESSAGE)"
set "result=%errorlevel%"
popd
exit /b %result%
