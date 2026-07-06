# RAG 企业级知识库问答系统 — 功能优化设计

**日期**: 2026-07-06  
**状态**: 已确认，待实施

---

## 1. 背景与目标

### 当前状态
系统已完成基础功能搭建（FastAPI + LangChain + ChromaDB + Vue 3），所有模块通过验证。但存在以下短板需要优化：

### 优化目标
在零额外费用的前提下，全面提升检索质量、文档解析、对话体验和系统鲁棒性。

---

## 2. 优化一：RAG 检索质量

### 2.1 现状问题
- `similarity_search` 单一策略，Top-K 结果中可能存在同一文档的多个相似分块（冗余）
- 纯向量检索对商品型号、品牌名等精确关键词匹配力弱
- 追问场景（"它的价格呢？"）检索 query 未改写，上下文丢失

### 2.2 方案：混合检索 + MMR + Query 改写

```
用户问题 ──→ 追问检测 ──→ Query 改写(如需)
                  │
        ┌─────────┴──────────┐
        ▼                    ▼
   BM25 检索            向量检索 (ChromaDB)
  (关键词权重 0.3)     (语义权重 0.7)
        │                    │
        └─────────┬──────────┘
                  ▼
           RRF 融合排序 (k=60)
                  │
                  ▼
           MMR 去重精选 (λ=0.7)
                  │
                  ▼
           5 条最优结果 → LLM
```

#### 新增文件
- `backend/app/rag/bm25_index.py` — 纯 Python BM25 实现，内存索引
- `backend/app/rag/hybrid_retriever.py` — 混合检索编排 + RRF 融合
- `backend/app/rag/reranker.py` — Rerank 接口占位（预留扩展点）
- `backend/app/rag/query_rewriter.py` — 追问检测 + LLM query 改写

#### 修改文件
- `backend/app/rag/vectorstore.py` — 新增 `search_mmr()` 方法
- `backend/app/rag/chain.py` — 集成混合检索入口 + query 改写调用
- `backend/app/services/knowledge_service.py` — 文档入库时同步更新 BM25 索引
- `backend/app/core/config.py` — 新增 BM25/MMR/RRF 配置项

### 2.3 技术细节

**BM25 索引**: 纯 Python 实现（无外部依赖），使用 `collections.Counter` + 数学公式。每次知识库变更时重建索引（文档量 < 10000 时毫秒级完成）。

**RRF 融合公式**: `score(d) = 0.7/(60+rank_vector) + 0.3/(60+rank_bm25)`

**MMR 公式**: `MMR(d) = 0.7·sim(q,d) - 0.3·max_sim(d, selected_set)`

**Query 改写触发条件**: 检测问题长度 < 10 字 且 含代词/指代词（"它"/"这个"/"那"等），用 `qwen-turbo` 快速改写。

---

## 3. 优化二：文档解析能力

### 3.1 现状问题
- `PyPDFLoader` 对中文 PDF 支持弱，无表格提取
- `UnstructuredExcelLoader` 在 Windows 下依赖 `libmagic` 常失败
- 大文件解析阻塞请求线程

### 3.2 方案：pdfplumber + openpyxl + 异步化

#### 新增文件
- `backend/app/rag/processors/pdf_processor.py` — pdfplumber 驱动，表格转 Markdown table
- `backend/app/rag/processors/excel_processor.py` — openpyxl 直读，行转结构化文本

#### 修改文件
- `backend/app/rag/loader.py` — 切换处理器，PDF→pdfplumber，Excel→openpyxl
- `backend/app/services/knowledge_service.py` — 文档处理改为 `asyncio.to_thread` 异步执行
- `backend/requirements.txt` — +pdfplumber，移除 unstructured 不稳定依赖

### 3.3 技术细节

**PDF 表格保留**: pdfplumber 提取的表格 → Markdown 格式（LLM 对 Markdown table 理解最好）

**Excel 结构化**: `表头1: 值1 | 表头2: 值2 | ...` 保留语义关系

**异步处理**: 请求线程只负责保存文件和创建 DB 记录，返回"处理中"。文档解析和向量化在 `ThreadPoolExecutor` 后台执行，完成后更新状态。

---

## 4. 优化三：多轮对话 + 前端体验

### 4.1 现状问题
- 追问"那个呢？"检索为空
- 流式输出无打字机视觉反馈
- 引用片段截断 300 字符，来源不够直观

### 4.2 方案

#### 新增文件
- `backend/app/rag/conversation_compressor.py` — 对话摘要压缩（>10 轮时触发）
- `frontend/src/components/CitationCard.vue` — 可折叠引用卡片组件

#### 修改文件
- `backend/app/rag/chain.py` — 集成对话压缩 + 改写后的 query
- `frontend/src/views/Chat.vue` — 打字机效果 + 引用卡片替换
- `frontend/src/api/chat.js` — SSE 事件处理增强

### 4.3 技术细节

**对话压缩**: 保留最近 5 轮完整对话，更早的消息用 LLM 生成 ≤200 字摘要，作为 `system prompt` 的一部分注入。

**打字机效果**: SSE token 进入前端缓冲区 → `requestAnimationFrame` 以 ~30ms/字逐字渲染 + CSS 闪烁光标 `▊`。

**引用卡片**: 展示完整分块内容（不截断）、文档标题、相关度进度条、可折叠/展开。

---

## 5. 优化四：鲁棒性 + 深色模式

### 5.1 现状问题
- LLM API 失败直接抛异常
- ChromaDB 初始化失败导致整个应用不可用
- 前端无网络断开提示
- 仅浅色主题

### 5.2 方案

#### 新增文件
- `frontend/src/composables/useNetworkStatus.js` — 网络状态监听
- `frontend/src/composables/useTheme.js` — 主题切换管理

#### 修改文件
- `backend/app/rag/chain.py` — LLM 调用加指数退避重试（3次）+ 模型降级（max→plus→turbo）
- `backend/app/rag/vectorstore.py` — ChromaDB 延迟初始化 + Fallback 空实现
- `frontend/src/layouts/MainLayout.vue` — 主题切换按钮 + 全局通知条
- `frontend/src/assets/main.css` — CSS 变量迁移，新增 `dark` 样式

### 5.3 技术细节

**重试策略**:
```
第 1 次失败 → 等待 1s，qwen-max 重试
第 2 次失败 → 等待 2.5s，降级为 qwen-plus 重试
第 3 次失败 → 等待 6.25s，降级为 qwen-turbo 重试
全部失败 → 返回友好错误消息
```

**深色模式**: `document.documentElement.classList.toggle('dark')` → Element Plus 自动适配 + 自定义 CSS 变量响应。偏好存 `localStorage`。

---

## 6. 变更汇总

| 优化模块 | 新增 | 修改 | 核心提升 |
|---------|------|------|---------|
| RAG 检索 | 4 个文件 | 4 个文件 | 混合检索 + MMR + Query 改写 |
| 文档解析 | 2 个文件 | 3 个文件 | pdfplumber + openpyxl + 异步化 |
| 对话+UI | 2 个文件 | 3 个文件 | 追问理解 + 打字机 + 引用卡片 |
| 鲁棒性+主题 | 2 个文件 | 4 个文件 | 重试降级 + 容错 + 深色模式 |

**总计**: 新增 10 个文件，修改 14 个文件，零额外费用。

---

## 7. 验证方案

### 后端
1. `python -c "from app.rag.bm25_index import BM25Index; ..."` 验证新模块导入
2. `python -c "from app.rag.hybrid_retriever import hybrid_search; ..."` 验证混合检索
3. 启动 `uvicorn` 后调用 `/api/chat/send` 测试追问场景
4. 上传 PDF/Excel 文件验证解析升级
5. 手动断开网络验证重试+降级

### 前端
1. `npm run build` 无错误
2. 启动开发服务器，测试流式输出打字机效果
3. 切换深色模式验证所有页面
4. 断开后端验证网络状态提示
5. 引用卡片折叠/展开交互验证
