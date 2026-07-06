---
name: build-app
description: 将 RAG 知识库问答系统打包构建，包括后端依赖整理和前端生产环境构建。
---

# Build RAG Knowledge Base Q&A System

充当全栈工程师，自动完成项目的生产环境打包构建。

## 第一步：检查运行环境

- **Python** ≥ 3.10
- **Node.js** ≥ 18
- **npm**

## 第二步：确认构建目标

| 序号 | 目标 | 操作 | 输出 |
|------|------|------|------|
| 1 | 前端生产构建 | `cd frontend && npm run build` | `frontend/dist/` |
| 2 | 后端依赖导出 | `cd backend && pip freeze > requirements.lock` | `backend/requirements.lock` |
| 3 | 全部构建 | 依次执行 | 两者都有 |

## 第三步：执行构建

### 前端构建
```bash
cd frontend && npm run build
```

### 后端依赖锁定
```bash
cd backend && .venv/Scripts/pip freeze > requirements.lock
```

## 第四步：构建结果

```
Build Status
-------------------------
Frontend   : ✅ dist/ (ready for Nginx)
Backend    : ✅ requirements.lock (ready for pip install)
Build Time : ~X seconds

Deployment:
  - 前端 dist/ 部署到 Nginx 静态文件服务
  - 后端用 uvicorn 启动: uvicorn app.main:app --host 0.0.0.0 --port 8000
  - 生产环境建议用 gunicorn + uvicorn workers
```

## 第五步：错误诊断

| 错误 | 根因 | 方案 |
|------|------|------|
| `vite build` 失败 | 前端代码错误 | 查看具体错误信息 |
| `pip freeze` 失败 | Python 环境问题 | 确保 `.venv` 存在 |
| 内存不足 | Node 堆内存不够 | `NODE_OPTIONS="--max-old-space-size=4096"` |
