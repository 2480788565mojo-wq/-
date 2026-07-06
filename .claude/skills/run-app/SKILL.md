---
name: run-app
description: 快速启动 RAG 知识库问答系统（FastAPI 后端 + Vue3 前端）。自动检测环境、安装依赖、启动服务并输出访问地址。
---

# Run RAG Knowledge Base Q&A System

充当全栈工程师，自动启动后端和前端服务。遇到错误先定位根因，再给出修复方案。

## 第一步：检查运行环境

自动检测以下项，缺一不可：

- **Python** — 运行 `python --version`，需要 ≥ 3.10
- **Node.js** — 运行 `node -v`，需要 ≥ 18
- **npm** — 运行 `npm -v`

## 第二步：启动后端

```bash
cd backend
# 创建虚拟环境（如果不存在）
python -m venv .venv 2>/dev/null || true
# 激活
source .venv/Scripts/activate  # Windows
source .venv/bin/activate      # macOS/Linux
# 安装依赖
pip install -r requirements.txt -q
# 复制环境配置
cp .env.example .env 2>/dev/null || true
# 启动
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
```

等待输出中出现 `Application startup complete`。

**注意：** 如果输出中包含 `⚠️ 使用默认 SECRET_KEY` 的警告，提醒用户生产环境需修改。

## 第三步：启动前端

```bash
cd frontend
# 安装依赖
npm install 2>/dev/null || true
# 启动
npm run dev &
```

等待输出中出现 `Local:` 地址。

## 第四步：错误诊断

| 错误特征 | 根因 | 解决方案 |
|----------|------|---------|
| `ModuleNotFoundError` | Python 缺少依赖 | `pip install -r requirements.txt` |
| `DASHSCOPE_API_KEY` 相关错误 | API Key 未配置 | 编辑 `backend/.env`，填入阿里云百炼 API Key |
| `sqlite3.OperationalError` | 数据库文件损坏 | 删除 `backend/rag_system.db` 重启 |
| `Module not found` (npm) | 前端缺少依赖 | `cd frontend && npm install` |
| `EADDRINUSE` 端口冲突 | 端口被占用 | 杀掉占用的进程或用 `--port` 换端口 |

## 第五步：最终输出

```
Project Status
-------------------------
Status    : ✅ Startup Successful / ❌ Failed
Backend   : http://localhost:8000
Frontend  : http://localhost:5173
API Docs  : http://localhost:8000/docs
Admin     : admin / 123456
Errors    : None / <具体错误>

Ready for Development.
```

## 第六步：快速启动脚本

提醒用户也可以用 `start.bat`（Windows）一键启动。
