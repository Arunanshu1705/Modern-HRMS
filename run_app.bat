@echo off
echo ========================================================
echo Starting PeopleHub HRMS Frontend (Streamlit)
echo ========================================================
echo.
echo Make sure your virtual environment is ready.
echo Launching application at http://localhost:8501 ...
echo.
cd frontend
..\.venv\Scripts\streamlit.exe run app.py
pause
