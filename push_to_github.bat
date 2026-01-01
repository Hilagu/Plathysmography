@echo off
cd /d "%~dp0"
echo.
echo === Pushing to GitHub ===
echo.

git add .
git commit -m "Complete respiratory data analysis pipeline with statistical visualization

- Added comprehensive Python analysis script with ANOVA, post-hoc tests, and correlation analysis
- Implemented color-coded significance markers in time-series plots
- Created data processing scripts for CSV conversion and data cleaning
- Added automated report generation with treatment efficacy analysis
- Included all visualization outputs and statistical results"
git branch -M main
git remote remove origin 2>nul
git remote add origin https://github.com/Hilagu/Plathysmography.git
git push -u origin main

echo.
echo === Done! ===
pause
