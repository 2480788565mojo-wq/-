"""Query 改写器 — 多轮对话追问理解

检测用户问题是否需要根据对话历史改写：
- "它的价格呢？" → "iPhone 15 Pro 的价格是多少？"
- "还有别的颜色吗？" → "iPhone 15 Pro 有其他颜色可选吗？"
"""
import re
from typing import List, Dict, Optional
from langchain_community.chat_models.tongyi import ChatTongyi
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from app.core.config import settings
from loguru import logger

# 追问检测：含代词/指代词且长度较短
FOLLOWUP_PATTERNS = [
    r'(它|他|她|这|那|这个|那个|这些|那些|这里|那里)',
    r'^(还有|另外|别的|其他|除此之外)',
    r'^(多少钱|价格|怎么卖|贵吗|便宜)',
    r'^(呢|吗|吧|啊|呀)',
]

QUERY_REWRITE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """你是一个对话改写助手。根据对话历史，将用户模糊的追问改写为独立完整的问题。

规则：
1. 如果用户问题已经足够完整清晰（不需要上下文就能理解），直接返回原问题
2. 如果用户问题包含代词（它/他/这个/那个等）或省略了主语，根据历史补全
3. 改写后的问题应该包含具体的商品名、属性等关键信息
4. 只返回改写后的问题，不要加任何解释

【对话历史】
{history}

请改写以下问题："""),
    ("human", "{question}"),
])


def _is_followup_question(question: str) -> bool:
    """检测是否为追问（需要改写）"""
    # 短问题 + 含指代词 → 很可能需要改写
    if len(question) <= 15:
        for pattern in FOLLOWUP_PATTERNS:
            if re.search(pattern, question):
                return True
    return False


def _format_history(history: List[Dict]) -> str:
    """格式化对话历史为可读文本"""
    if not history:
        return "（无历史对话）"
    lines = []
    for i, msg in enumerate(history[-6:]):  # 最近6条
        role = "用户" if msg.get("role") == "user" else "助手"
        content = msg.get("content", "")
        # 截断过长的消息
        if len(content) > 200:
            content = content[:200] + "..."
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


async def rewrite_query(
    question: str,
    conversation_history: Optional[List[Dict]] = None,
) -> str:
    """改写追问为独立问题

    Args:
        question: 用户原始问题
        conversation_history: 对话历史 [{"role": "user/assistant", "content": "..."}]

    Returns:
        改写后的问题（无需改写则返回原问题）
    """
    # 无历史或非追问 → 直接返回
    if not conversation_history or not _is_followup_question(question):
        return question

    try:
        llm = ChatTongyi(
            model="qwen-turbo",  # 用最快的模型做改写
            dashscope_api_key=settings.DASHSCOPE_API_KEY,
            temperature=0,
        )
        history_text = _format_history(conversation_history)
        chain = QUERY_REWRITE_PROMPT | llm | StrOutputParser()
        rewritten = await chain.ainvoke({"history": history_text, "question": question})

        rewritten = rewritten.strip().strip('"').strip("'")
        if rewritten and rewritten != question:
            logger.info(f"Query 改写: '{question}' → '{rewritten}'")
            return rewritten
    except Exception as e:
        logger.warning(f"Query 改写失败，使用原问题: {e}")

    return question
