@echo off
echo.
echo ========================================
echo   KINMEL ECOMMERCE - GITHUB DEPLOYMENT
echo ========================================
echo.
echo Ready to push your complete ecommerce platform to GitHub!
echo.
echo WHAT'S BEING DEPLOYED:
echo - Complete multi-vendor marketplace
echo - PDF invoice generation system
echo - Password recovery workflow
echo - JWT authentication system
echo - Professional frontend templates
echo - Admin management tools
echo - 60+ files with 6000+ lines of code
echo.
echo ========================================
echo.

REM Configure Git user
git config user.name "user-bhabuk"
git config user.email "bhabuk2060@gmail.com"

echo Checking repository status...
git status

echo.
echo ========================================
echo   PUSHING TO GITHUB
echo ========================================
echo.
echo Repository: https://github.com/user-bhabuk/Kinmel-Ecommerce-App
echo Branch: main
echo.
echo IMPORTANT: When prompted for credentials:
echo Username: user-bhabuk
echo Password: [USE YOUR PERSONAL ACCESS TOKEN]
echo.
echo If you don't have a Personal Access Token:
echo 1. Go to GitHub.com ^> Settings ^> Developer settings ^> Personal access tokens
echo 2. Generate new token with 'repo' permissions
echo 3. Use that token as your password
echo.

pause

echo Pushing to GitHub...
git push -u origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo   DEPLOYMENT SUCCESSFUL! 
    echo ========================================
    echo.
    echo Your Kinmel Ecommerce Platform has been successfully deployed!
    echo.
    echo Repository URL: https://github.com/user-bhabuk/Kinmel-Ecommerce-App
    echo.
    echo FEATURES DEPLOYED:
    echo - Multi-vendor marketplace
    echo - PDF invoice generation
    echo - Complete authentication system
    echo - Professional frontend
    echo - Admin management tools
    echo - Production-ready architecture
    echo.
    echo Ready for production use!
    echo.
) else (
    echo.
    echo ========================================
    echo   DEPLOYMENT FAILED
    echo ========================================
    echo.
    echo Please check:
    echo 1. Internet connection
    echo 2. GitHub credentials (use Personal Access Token as password)
    echo 3. Repository permissions
    echo.
    echo Try running: git push -u origin main
    echo.
)

pause
