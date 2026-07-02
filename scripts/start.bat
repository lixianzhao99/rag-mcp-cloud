@echo off
REM ============================================================
REM  RAG MCP Cloud 本地启动脚本
REM  复用 D:\RagMCPServer\.venv，不重新安装
REM ============================================================

setlocal
set VENV=D:\RagMCPServer\.venv
set PROJECT=%~dp0..

if not exist "%VENV%\Scripts\python.exe" (
    echo ERROR: %VENV%\Scripts\python.exe 不存在
    echo 请先参考 README.md 创建基础 venv
    exit /b 1
)

if not exist "%PROJECT%\config.yaml" (
    echo ERROR: %PROJECT%\config.yaml 不存在
    echo 请先复制 config.example.yaml 并填入配置
    exit /b 1
)

REM pip 缓存指向 D 盘
set PIP_CACHE_DIR=D:\pip-cache
set HF_HOME=D:\huggingface
set HUGGINGFACE_HUB_CACHE=D:\huggingface

cd /d "%PROJECT%"
echo ============================================================
echo  RAG MCP Cloud 启动中
echo  VENV:    %VENV%
echo  PROJECT: %PROJECT%
echo  Port:    7860
echo  URLs:    http://localhost:7860
echo           http://localhost:7860/docs
echo           http://localhost:7860/upload
echo           http://localhost:7860/admin
echo           http://localhost:7860/mcp/mcp
echo ============================================================
echo.

"%VENV%\Scripts\python.exe" -m src.main
endlocal
