---
name: unit-test
description: 为 RAG 项目代码自动创建单元测试（pytest + vitest）、执行测试并输出测试报告。
---

# Unit Test — 自动单元测试

为 FastAPI 后端（pytest）和 Vue 3 前端（vitest）创建和执行单元测试。

## 工作流程总览

```
检查测试环境 → 扫描可测试文件 → 生成测试代码 → 执行测试 → 输出报告
```

## 第一步：检查测试环境

### 后端测试环境

```bash
cd backend && python -m pytest --version
```
未安装 → `pip install pytest pytest-asyncio httpx`

### 前端测试环境

```bash
cd frontend && npx vitest --version
```
未安装 → `npm install -D vitest @vue/test-utils happy-dom`

## 第二步：扫描并选择要测试的文件

**后端 (Python):**
- `backend/app/rag/` — RAG 核心模块
- `backend/app/services/` — 业务逻辑
- `backend/app/api/` — API 路由

**前端 (JS/Vue):**
- `frontend/src/stores/` — Pinia stores
- `frontend/src/components/` — Vue 组件
- `frontend/src/api/` — API 封装

列出可测试文件，等待用户选择。

## 第三步：生成测试代码

### Python 测试（pytest）
- 测试文件放在 `backend/tests/` 目录
- 命名：`test_<模块名>.py`
- 使用 `TestClient` 测试 API、`pytest.fixture` 管理数据库

### Vue/JS 测试（vitest）
- 测试文件放在源文件同级：`xxx.test.js`
- 使用 `@vue/test-utils` 测试组件、`vi.mock` 模拟 API

## 第四步：执行测试

```bash
# 后端
cd backend && python -m pytest tests/ -v

# 前端
cd frontend && npm run test
```

## 第五步：输出测试报告

```
╔══════════════════════════════════════╗
║         单元测试报告                  ║
╠══════════════════════════════════════╣
║  后端测试文件：N 个                   ║
║  前端测试文件：M 个                   ║
║  测试总数：T 项                       ║
║  通过：P 项 ✅                        ║
║  失败：F 项 ❌                        ║
╚══════════════════════════════════════╝
```

## 测试文件位置

- 后端：`backend/tests/test_<name>.py`
- 前端：`frontend/src/<path>/<name>.test.js`

## 运行命令

- 后端：`cd backend && python -m pytest tests/ -v`
- 前端：`cd frontend && npm run test`
