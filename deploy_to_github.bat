@echo off
echo ============================================================
echo KINMEL ECOMMERCE APP - GITHUB DEPLOYMENT SCRIPT
echo ============================================================
echo.
echo INSTRUCTIONS:
echo 1. Create a Personal Access Token on GitHub:
echo    - Go to GitHub.com ^> Settings ^> Developer settings ^> Personal access tokens
echo    - Generate new token with 'repo' permissions
echo    - Copy the token
echo.
echo 2. Replace YOUR_TOKEN_HERE below with your actual token
echo 3. Run this script
echo.
echo ============================================================
echo.

set /p token="Enter your GitHub Personal Access Token: "

if "%token%"=="" (
    echo Error: No token provided!
    pause
    exit /b 1
)

echo Setting up remote repository...
git remote set-url origin https://user-bhabuk:%token%@github.com/user-bhabuk/Kinmel-Ecommerce-App.git

echo Pushing to GitHub...
git push -u origin main

if %errorlevel% equ 0 (
    echo.
    echo ============================================================
    echo SUCCESS! Kinmel Ecommerce App deployed to GitHub!
    echo Repository: https://github.com/user-bhabuk/Kinmel-Ecommerce-App
    echo ============================================================
) else (
    echo.
    echo ============================================================
    echo DEPLOYMENT FAILED! Please check your token and try again.
    echo ============================================================
)

pause
