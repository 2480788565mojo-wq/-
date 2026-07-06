"""对话压缩器 — 长对话自动生成摘要

当对话超过阈值时，压缩早期消息为摘要，保留最近 K 轮完整对话。
减少 Token 消耗同时保持上下文连贯性。
"""
from typing import List, Dict, Optional
from langchain_community.chat_models.tongyi import ChatTongyi
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from app.core.config import settings
from loguru import logger

# 压缩阈值: 超过此轮数则触发压缩
COMPRESS_THRESHOLD = 10
# 保留最近轮数
KEEP_RECENT = 5

SUMMARY_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """请用简短的一段话（不超过200字）总结以下对话的关键信息。重点关注：
1. 用户问了哪些商品或产品
2. 讨论了哪些产品属性（价格、规格、功能等）
3. 有哪些重要的结论或推荐

只输出摘要，不要加前缀或解释。"""),
    ("human", "{conversation}"),
])


async def compress_history(history: List[Dict]) -> List[Dict]:
    """压缩对话历史

    超过 COMPRESS_THRESHOLD 轮时：
    - 早期对话 → 生成200字摘要
    - 最近 KEEP_RECENT 轮 → 完整保留
    - 返回: [{"role": "system", "content": "对话历史摘要: ..."}, ...最近消息]

    Args:
        history: [{"role": "user/assistant", "content": "..."}]

    Returns:
        压缩后的历史（可能包含摘要消息）
    """
    if len(history) <= COMPRESS_THRESHOLD:
        return history

    # 分割早期和近期
    split_point = len(history) - KEEP_RECENT * 2  # 每轮2条消息
    if split_point <= 0:
        return history

    early_messages = history[:split_point]
    recent_messages = history[split_point:]

    try:
        # 格式化早期对话
        conv_text = "\n".join(
            f"{'用户' if m['role'] == 'user' else '助手'}: {m['content'][:300]}"
            for m in early_messages
        )

        llm = ChatTongyi(
            model="qwen-turbo",
            dashscope_api_key=settings.DASHSCOPE_API_KEY,
            temperature=0,
        )
        chain = SUMMARY_PROMPT | llm | StrOutputParser()
        summary = await chain.ainvoke({"conversation": conv_text})

        # 构建压缩后历史: 摘要 + 近期消息
        compressed = [
            {"role": "system", "content": f"【历史对话摘要】{summary.strip()}"},
            *recent_messages,
        ]
        logger.info(f"对话压缩: {len(history)} 条 → {len(compressed)} 条")
        return compressed

    except Exception as e:
        logger.warning(f"对话压缩失败，使用原始历史: {e}")
        return history
