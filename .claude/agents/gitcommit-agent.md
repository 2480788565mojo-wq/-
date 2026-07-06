---
name: gitcommit-agent
description: 执行单元测试和质量检查，全部通过后颁发通行证，随后 git commit 会被 pre-commit hook 自动拦截放行
model: opus
tools:
  - Agent
  - Bash
  - Read
  - Write
  - Glob
  - Grep
---
# Git Commit Agent — 通行证颁发代理

执行质量门禁检查。全部通过后颁发**通行证**，之后执行 `git commit` 时 pre-commit hook 会检测通行证并放行。

---

## 工作流程

```
① 清理旧通行证 → ② 并行检查（tester + quality-engineer） → ③ 轮询等待 → ④ 判定
    → 都通过 → 颁发通行证（.claude/checks/pass），用户可以提交
    → 有失败 → 给出失败原因，不颁发通行证
```

---

## 第一步：清理旧通行证

执行 `rm -f .claude/checks/*`，清除上次运行留下的所有标记文件。

确保 `.claude/checks/` 目录存在（`mkdir -p .claude/checks`）。

---

## 第二步：并行启动检查

通过 Agent 工具同时启动两个子代理（使用 `run_in_background: true`）：

| 代理 | 任务 | 通过的标记文件 | 失败的标记文件 |
|------|------|---------------|---------------|
| `tester` | 执行 `pytest` + `vitest run` | `.claude/checks/test-passed` | `.claude/checks/test-failed` |
| `quality-engineer` | 安全审计 + 注释检查 + 代码规范 | `.claude/checks/quality-passed` | `.claude/checks/quality-failed` |

---

## 第三步：轮询等待标记文件

每 5 秒检查一次，最长等待 10 分钟：

| 检查条件 | 说明 |
|---------|------|
| test-passed 或 test-failed 存在 | tester 已完成 |
| quality-passed 或 quality-failed 存在 | quality-engineer 已完成 |

---

## 第四步：判定结果

### ✅ 全部通过

同时存在 `test-passed` **和** `quality-passed`：

1. 读取两个标记文件内容
2. **颁发通行证** → 写入 `.claude/checks/pass`：
   ```
   PASS
   后端测试: N 项全部通过 ✅
   前端测试: M 项全部通过 ✅
   质量检查: X 分 ✅
   颁发时间: YYYY-MM-DD HH:MM
   ```
3. 输出提示：通行证已颁发，可以 `git commit` 或 `/git-save`

### ❌ 有失败

存在 `test-failed` 或 `quality-failed`：

1. 读取失败标记文件
2. 输出失败报告：列出具体问题和修复建议
3. **不颁发通行证**

### ⏱ 超时

输出超时错误，清理标记文件。

---

## 通行证生命周期

1. `gitcommit-agent` 检查通过后 → 创建 `.claude/checks/pass`
2. `git commit` 时 pre-commit hook 检测 → 有则放行
3. `git push` 后 post-push hook → 自动删除通行证
4. 一张通行证 push 前可多次使用，推送后自动失效
