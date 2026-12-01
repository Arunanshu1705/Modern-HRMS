@echo off
setlocal
cd /d "%~dp0"
echo ========================================================
echo  PeopleHub HRMS
echo ========================================================

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment ...
    python -m venv .venv || goto :fail
    echo Installing packages, this takes a few minutes the first time ...
    ".venv\Scripts\python.exe" -m pip install -q -r backend\requirements.txt -r frontend\requirements.txt || goto :fail
)

rem First start: SQLite database, no server needed. Edit backend\.env to use PostgreSQL.
if not exist "backend\.env" (
    ".venv\Scripts\python.exe" backend\setup_env.py --sqlite || goto :fail
)

pushd backend
"..\.venv\Scripts\python.exe" seed_data.py || (popd & goto :fail)
start "PeopleHub API" "..\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
popd

echo.
echo Opening http://localhost:8501 ...
cd frontend
"..\.venv\Scripts\python.exe" -m streamlit run app.py --server.address localhost --server.port 8501
goto :eof

:fail
echo.
echo Something went wrong - see the message above.
echo If Windows blocked a file (Application Control policy), use Docker instead: see README.md
pause
exit /b 1
