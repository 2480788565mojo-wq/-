---
name: security-audit
description: 对项目代码进行全面安全检查，覆盖 Python FastAPI 后端和 Vue 3 前端的安全隐患。
---

# Security Audit — 代码安全审计

充当安全审计员，检查项目中的安全风险。用通俗语言解释每项风险。

## 检查项目总览

```
① 敏感信息泄露  →  API Key、密码、JWT Secret 等
② 注入/执行漏洞 →  SQL注入、XSS、命令注入、v-html 等
③ 配置安全      →  CORS、SECRET_KEY、DEBUG 模式等
④ 其他隐患      →  HTTPS、限流、输入校验、文件上传等
```

---

## 标准一：敏感信息泄露检查

| 检查项 | Python 危险特征 | JS/Vue 危险特征 |
|--------|----------------|-----------------|
| API Key / Secret | `DASHSCOPE_API_KEY` `SECRET_KEY` 有真实值 | `apiKey` `token` 硬编码 |
| 密码 | `password` `passwd` 明文 | `password` 明文 |
| Token | `access_token` 硬编码 | `Bearer xxx` 写在源码 |
| 数据库连接串 | `DATABASE_URL` 含密码 | — |
| JWT Secret | `SECRET_KEY` 弱密钥 | — |

**检查方式**：
1. 扫描 `backend/` 和 `frontend/src/`
2. 判断值是否为真实密钥（`your-xxx-here`、`""` 不算泄露）
3. 真实密钥特征：32位以上随机字符串、`sk-` 前缀

---

## 标准二：注入/执行漏洞检查

| 检查项 | Python 检查 | JS/Vue 检查 |
|--------|------------|------------|
| eval 执行 | `eval()` `exec()` `compile()` | `eval()` `new Function()` |
| HTML 注入 | — | `v-html` `innerHTML` 无 DOMPurify |
| SQL 注入 | 拼接 SQL 字符串、未使用参数化查询 | — |
| 命令注入 | `os.system()` `subprocess` 拼接用户输入 | — |
| URL 注入 | — | `window.open(url)` 动态拼接 |
| 路径遍历 | `open(user_input)` | — |

---

## 标准三：配置安全检查

| 检查项 | 说明 |
|--------|------|
| SECRET_KEY | 是否为弱密钥或默认值 |
| DEBUG 模式 | 生产环境是否关闭 |
| CORS 配置 | `allow_origins` 是否过于宽松（`["*"]`） |
| DASHSCOPE_API_KEY | 是否在 `.env` 中配置而非硬编码 |
| DATABASE_URL | SQLite 生产环境是否改为 PostgreSQL |
| 文件上传 | 大小限制、类型白名单是否配置 |

---

## 标准四：FastAPI 专项检查

| 检查项 | 说明 |
|--------|------|
| 认证中间件 | JWT 验证是否正确 |
| 限流 | 是否配置了 Rate Limiter |
| 异常处理 | 500 错误是否泄露堆栈信息 |
| 输入校验 | Pydantic 模型是否覆盖必填/长度/类型校验 |
| 路径操作 | 是否存在未受保护的 admin API |

---

## 工作流程

1. 询问检查范围（默认 `backend/app/` + `frontend/src/`）
2. 按 4 大类逐项扫描
3. 生成安全审计报告（✅ ⚠️ ❌ 标记）
4. 给出改进建议

## 风险评级

| 级别 | 说明 |
|:----:|------|
| 🟥 高风险 | 必须立即修复 |
| 🟧 中风险 | 建议尽快修复 |
| 🟩 低风险 | 后续优化 |
| ✅ 安全 | 该项无问题 |

## 注意事项

- 不检查 `.venv/`、`node_modules/`、`dist/`、`__pycache__/`
- 发现敏感信息时用 `***` 代替完整值
- 对 FastAPI 项目重点关注 JWT、CORS、SECRET_KEY
