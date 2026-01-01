@echo off
cd /d "%~dp0"
echo ================================================
echo Respiratory Data Analysis Pipeline
echo ================================================
echo.
echo Step 1: Combining data files...
cscript //NoLogo prepare_and_analyze.vbs
echo.
echo Step 2: Installing required packages...
pip install pandas numpy matplotlib seaborn scipy statsmodels
echo.
echo Step 3: Running analysis...
python analyze_respiratory_data.py
echo.
echo ================================================
echo Analysis complete! Check the analysis_results folder.
echo ================================================
pause
