# 📚 RAG 企业级知识库问答系统

基于 **LangChain + 阿里云百炼（通义千问）** 的 RAG 知识库问答系统，面向电商商品知识库场景，提供智能问答、多用户会话管理、知识库管理等功能。

## ✨ 核心功能

| 功能 | 说明 |
|------|------|
| 🔐 用户认证 | 注册、登录、修改密码，JWT 令牌鉴权 |
| 👥 角色权限 | 管理员管理知识库，普通用户进行问答 |
| 💬 智能问答 | 基于 RAG 检索增强生成，流式 SSE 输出 |
| 📖 引用标注 | 回答中标注知识库来源，可视化展示引用片段 |
| 📂 知识库管理 | 支持 PDF/Word/Excel/TXT/MD/CSV 上传 + 手动录入 |
| 💾 会话管理 | 多用户独立会话，历史对话持久化 |
| ⚡ 性能优化 | Redis 缓存、API 限流、流式输出、连接池 |
| 📝 Markdown | 回答支持 Markdown 渲染，代码高亮 |

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────┐
│                   前端 (Vue 3)                    │
│   Element Plus  │  Pinia  │  Vue Router  │  Axios │
└──────────────────┬──────────────────────────────┘
                   │ HTTP/SSE
┌──────────────────▼──────────────────────────────┐
│               后端 (FastAPI)                      │
│   ┌──────────────────────────────────────────┐  │
│   │         LangChain RAG 引擎                │  │
│   │  ┌────────┐  ┌──────────┐  ┌─────────┐  │  │
│   │  │Embedding│  │ChromaDB  │  │ChatTongyi│  │  │
│   │  │(百炼)   │  │向量数据库│  │(通义千问)│  │  │
│   │  └────────┘  └──────────┘  └─────────┘  │  │
│   └──────────────────────────────────────────┘  │
│   SQLAlchemy  │  Redis  │  JWT  │  Rate Limit   │
└──────────────────┬──────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────┐
│         阿里云百炼 (DashScope)                    │
│   text-embedding-v2  │  qwen-plus / qwen-max     │
└─────────────────────────────────────────────────┘
```

## 🚀 快速启动

### 环境要求

- Python 3.10+
- Node.js 18+
- （可选）Redis 7.0+

### 1. 配置阿里云百炼 API Key

编辑 `backend/.env`，填入你的 DashScope API Key：

```env
DASHSCOPE_API_KEY=sk-your-api-key-here
```

> 注册阿里云百炼：https://bailian.console.aliyun.com/

### 2. 一键启动（Windows）

```bash
start.bat
```

### 3. 手动启动

```bash
# 后端
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 前端（新终端）
cd frontend
npm install
npm run dev
```

### 4. 访问系统

| 地址 | 说明 |
|------|------|
| http://localhost:5173 | 前端界面 |
| http://localhost:8000/docs | API 文档 (Swagger) |
| http://localhost:8000/health | 健康检查 |

### 默认管理员

- 用户名：`admin`
- 密码：`123456`

## 📁 项目结构

```
LangChainRAG项目/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── api/                # API 路由
│   │   │   ├── auth.py         #   认证接口
│   │   │   ├── chat.py         #   问答接口
│   │   │   └── knowledge.py    #   知识库接口
│   │   ├── core/               # 核心模块
│   │   │   ├── config.py       #   配置管理
│   │   │   ├── security.py     #   JWT + 密码
│   │   │   └── deps.py         #   依赖注入
│   │   ├── models/             # 数据模型
│   │   │   ├── user.py
│   │   │   ├── conversation.py
│   │   │   ├── message.py
│   │   │   └── knowledge.py
│   │   ├── rag/                # RAG 引擎
│   │   │   ├── embeddings.py   #   百炼 Embedding
│   │   │   ├── vectorstore.py  #   ChromaDB
│   │   │   ├── loader.py       #   文档加载
│   │   │   └── chain.py        #   RAG 链
│   │   ├── services/           # 业务逻辑
│   │   └── utils/              # 工具（缓存/限流）
│   ├── requirements.txt
│   └── .env.example
├── frontend/                   # 前端界面
│   ├── src/
│   │   ├── api/                # API 封装
│   │   ├── stores/             # 状态管理
│   │   ├── views/              # 页面组件
│   │   │   ├── Login.vue       #   登录页
│   │   │   ├── Register.vue    #   注册页
│   │   │   ├── Chat.vue        #   问答页
│   │   │   ├── KnowledgeManage.vue  # 知识库管理
│   │   │   └── Profile.vue     #   个人中心
│   │   ├── router/             # 路由配置
│   │   └── layouts/            # 布局组件
│   ├── package.json
│   └── vite.config.js
├── start.bat                   # 一键启动脚本
└── README.md
```

## 🔧 API 接口概览

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| POST | `/api/auth/register` | 用户注册 | 公开 |
| POST | `/api/auth/login` | 用户登录 | 公开 |
| GET | `/api/auth/me` | 获取当前用户 | 登录 |
| PUT | `/api/auth/change-password` | 修改密码 | 登录 |
| POST | `/api/chat/send` | 发送问答 | 登录 |
| POST | `/api/chat/stream` | 流式问答 (SSE) | 登录 |
| GET | `/api/chat/conversations` | 会话列表 | 登录 |
| GET | `/api/chat/conversations/:id` | 会话详情 | 登录 |
| DELETE | `/api/chat/conversations/:id` | 删除会话 | 登录 |
| POST | `/api/knowledge/upload` | 上传文档 | 管理员 |
| POST | `/api/knowledge/manual` | 手动录入 | 管理员 |
| GET | `/api/knowledge/documents` | 文档列表 | 管理员 |
| DELETE | `/api/knowledge/documents/:id` | 删除文档 | 管理员 |

## 🎯 企业级特性

- **流式输出 (SSE)**：实时逐字返回，用户体验流畅
- **智能缓存**：Redis 缓存相同问题的答案
- **API 限流**：防止恶意请求，30次/分钟（问答）、10次/分钟（登录）
- **连接池**：SQLAlchemy 数据库连接池（20+40）
- **日志系统**：Loguru 分级日志，按日滚动存储
- **文档异步处理**：大文件上传不阻塞
- **全局异常处理**：统一错误响应格式
- **SQLite → PostgreSQL**：通过修改配置一行切换
