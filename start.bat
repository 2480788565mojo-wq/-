@echo off
chcp 65001 >nul
title RAG 知识库问答系统

echo ============================================
echo   📚 RAG 知识库问答系统 - 一键启动
echo ============================================
echo.

:: 检查 Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 未找到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

:: 检查 Node.js
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 未找到 Node.js，请先安装 Node.js 18+
    pause
    exit /b 1
)

echo ✅ Python 环境:
python --version
echo ✅ Node.js 环境:
node --version
echo.

:: 安装后端依赖
echo 📦 安装后端依赖...
cd /d "%~dp0backend"
if not exist ".venv" (
    python -m venv .venv
    echo ✅ 虚拟环境已创建
)
call .venv\Scripts\activate.bat
pip install -r requirements.txt -q
echo ✅ 后端依赖安装完成
echo.

:: 复制环境变量文件
if not exist ".env" (
    copy .env.example .env >nul
    echo ⚠️  请编辑 backend/.env 文件，填入你的阿里云百炼 API Key！
)

:: 安装前端依赖
echo 📦 安装前端依赖...
cd /d "%~dp0frontend"
if not exist "node_modules" (
    call npm install
    echo ✅ 前端依赖安装完成
) else (
    echo ✅ 前端依赖已存在
)
echo.

:: 启动后端服务
echo 🚀 启动后端服务 (端口 8000)...
cd /d "%~dp0backend"
start "RAG-Backend" cmd /c ".venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

:: 等待后端启动
timeout /t 3 /nobreak >nul

:: 启动前端服务
echo 🚀 启动前端服务 (端口 5173)...
cd /d "%~dp0frontend"
start "RAG-Frontend" cmd /c "npm run dev"

echo.
echo ============================================
echo   ✅ 系统启动中...
echo   📍 前端地址: http://localhost:5173
echo   📍 后端地址: http://localhost:8000
echo   📖 API 文档: http://localhost:8000/docs
echo   👤 管理员: admin / 123456
echo ============================================
echo.
echo 按任意键打开浏览器...
pause >nul
start http://localhost:5173
