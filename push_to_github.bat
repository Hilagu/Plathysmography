@echo off
cd /d "C:\Users\ASUS\OneDrive\913C~1\PLETHY~1"
git add .
git commit -m "Add plethysmograph data analysis files"
git branch -M main
git remote add origin https://github.com/Hilagu/Plathysmography.git
git push -u origin main
pause

