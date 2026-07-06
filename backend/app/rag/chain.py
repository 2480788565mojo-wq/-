"""RAG 问答链 — LangChain LCEL + 混合检索 + Query改写 + 重试降级"""
import asyncio
import time
from typing import List, Dict, Any, AsyncIterator
from langchain_community.chat_models.tongyi import ChatTongyi
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document
from langchain_core.messages import AIMessageChunk
from langchain_core.output_parsers import StrOutputParser
from app.core.config import settings
from app.rag.hybrid_retriever import hybrid_search
from app.rag.query_rewriter import rewrite_query
from app.rag.conversation_compressor import compress_history
from loguru import logger

# RAG 提示词模板
RAG_SYSTEM_PROMPT = """你是一个专业的电商商品知识库问答助手。你的职责是根据知识库中的信息，准确、清晰地回答用户关于电商商品的问题。

请严格遵守以下规则：
1. 只根据下面提供的【知识库参考内容】来回答问题
2. 如果知识库中有相关信息，请详细引用并给出准确答案
3. 如果知识库中没有相关信息，请明确告知用户"知识库中暂未收录此信息"，不要编造
4. 回答时请用 [来源: 文档标题] 标注引用的知识来源
5. 保持友好、专业，回答结构清晰
6. 对于商品推荐类问题，优先推荐知识库中有的商品信息

【知识库参考内容】
{context}

【用户问题】
{question}

请回答："""


def format_docs(docs: List[Document]) -> str:
    """格式化检索到的文档为上下文字符串"""
    if not docs:
        return "（知识库为空，无参考内容）"

    formatted = []
    for i, doc in enumerate(docs, 1):
        title = doc.metadata.get("title", "未知文档")
        score = doc.metadata.get("score", 0)
        formatted.append(f"[片段 {i}] 来源: {title} | 相关度: {score:.2f}\n{doc.page_content}\n")
    return "\n".join(formatted)


def format_citations(docs: List[Document]) -> List[Dict[str, Any]]:
    """格式化引用信息用于前端展示"""
    citations = []
    for doc in docs:
        citations.append({
            "document_title": doc.metadata.get("title", "未知文档"),
            "chunk_id": doc.metadata.get("chunk_id", ""),
            "content": doc.page_content,  # 完整内容，前端控制展示
            "score": doc.metadata.get("score", 0),
            "source": doc.metadata.get("source", "unknown"),
        })
    return citations


# LLM 模型降级链: 失败后依次尝试
_MODEL_FALLBACK_CHAIN = ["qwen-max", "qwen-plus", "qwen-turbo"]


def _get_llm_with_fallback(attempt: int = 0) -> ChatTongyi:
    """获取 LLM，支持降级"""
    if attempt >= len(_MODEL_FALLBACK_CHAIN):
        attempt = len(_MODEL_FALLBACK_CHAIN) - 1
    model = _MODEL_FALLBACK_CHAIN[attempt]
    logger.info(f"使用模型: {model} (attempt={attempt})")
    return ChatTongyi(
        model=model,
        dashscope_api_key=settings.DASHSCOPE_API_KEY,
        temperature=0.3 if attempt == 0 else 0.1,  # 降级时更保守
        top_p=0.8,
    )


def get_llm() -> ChatTongyi:
    """获取默认 LLM 实例"""
    return _get_llm_with_fallback(0)


async def _call_llm_with_retry(chain, inputs: dict, max_retries: int = 3) -> str:
    """带指数退避重试的 LLM 调用"""
    last_error = None
    for attempt in range(max_retries):
        try:
            return await chain.ainvoke(inputs)
        except Exception as e:
            last_error = e
            if attempt < max_retries - 1:
                wait = 1.0 * (1.5 ** attempt)
                logger.warning(f"LLM 调用失败 (attempt {attempt+1}/{max_retries}): {e}, {wait}s 后重试")
                await asyncio.sleep(wait)
                # 降级模型
                new_llm = _get_llm_with_fallback(attempt + 1)
                # 重建 chain 的最后一段
                if hasattr(chain, 'steps'):
                    chain.steps[-1] = new_llm
            else:
                logger.error(f"LLM 调用全部失败: {e}")

    raise last_error or Exception("LLM 调用失败")


async def perform_retrieval(
    query: str,
    conversation_history: List[Dict] = None,
) -> tuple:
    """执行完整检索流程：改写 → 混合检索 → Rerank

    Returns:
        (retrieved_docs, rewritten_query, citations)
    """
    # 1. Query 改写（多轮追问场景）
    rewritten_query = query
    if settings.QUERY_REWRITE_ENABLED and conversation_history:
        rewritten_query = await rewrite_query(query, conversation_history)

    # 2. 混合检索（向量 + BM25 + MMR）
    retrieved_docs = hybrid_search(
        rewritten_query,
        top_k=settings.RETRIEVAL_TOP_K,
    )

    # 3. Rerank（如果启用）
    if settings.RERANK_ENABLED:
        from app.rag.reranker import get_reranker
        reranker = get_reranker()
        retrieved_docs = reranker.rerank(rewritten_query, retrieved_docs, settings.RETRIEVAL_TOP_K)

    # 4. 生成引用信息
    citations = format_citations(retrieved_docs)

    return retrieved_docs, rewritten_query, citations


async def rag_qa(query: str, conversation_history: List[Dict] = None) -> Dict[str, Any]:
    """执行 RAG 问答（非流式）

    Returns:
        {"answer": str, "citations": list}
    """
    # 1. 压缩对话历史（超过10轮时生成摘要）
    compressed_history = None
    if conversation_history:
        compressed_history = await compress_history(conversation_history)

    # 2. 检索
    retrieved_docs, rewritten_query, citations = await perform_retrieval(query, compressed_history)

    # 3. 构建上下文
    context = format_docs(retrieved_docs)

    # 4. 构建消息（含压缩后历史）
    messages = []
    if compressed_history:
        for msg in compressed_history[-10:]:
            if msg.get("role") == "user":
                messages.append(("human", msg["content"]))
            else:
                messages.append(("assistant", msg["content"]))

    # 5. 调用 LLM（带重试）
    llm = get_llm()
    prompt = ChatPromptTemplate.from_messages([
        ("system", RAG_SYSTEM_PROMPT),
        *messages,
        ("human", "{question}"),
    ])
    chain = prompt | llm | StrOutputParser()

    try:
        answer = await _call_llm_with_retry(chain, {"context": context, "question": rewritten_query})
    except Exception as e:
        logger.error(f"RAG 问答失败: {e}")
        answer = "抱歉，问答服务暂时不可用，请稍后重试。您可以检查阿里云百炼 API Key 是否正确配置。"

    return {"answer": answer, "citations": citations}


async def rag_qa_stream(
    query: str,
    conversation_history: List[Dict] = None,
) -> AsyncIterator[Dict[str, Any]]:
    """执行 RAG 问答（流式输出 SSE）

    Yields:
        {"type": "citations" | "token" | "done" | "error", "data": ...}
    """
    # 1. 压缩对话历史
    compressed_history = None
    if conversation_history:
        compressed_history = await compress_history(conversation_history)

    # 2. 检索
    try:
        retrieved_docs, rewritten_query, citations = await perform_retrieval(query, compressed_history)
    except Exception as e:
        logger.error(f"检索失败: {e}")
        yield {"type": "error", "data": f"知识库检索出错: {str(e)}"}
        return

    # 3. 先返回引用信息
    yield {"type": "citations", "data": citations}

    # 4. 构建上下文和消息
    context = format_docs(retrieved_docs)
    messages = []
    if compressed_history:
        for msg in compressed_history[-10:]:
            if msg.get("role") == "user":
                messages.append(("human", msg["content"]))
            else:
                messages.append(("assistant", msg["content"]))

    # 5. 流式调用 LLM
    try:
        llm = get_llm()
        prompt = ChatPromptTemplate.from_messages([
            ("system", RAG_SYSTEM_PROMPT),
            *messages,
            ("human", "{question}"),
        ])
        chain = prompt | llm
        full_answer = ""

        async for chunk in chain.astream({"context": context, "question": rewritten_query}):
            if isinstance(chunk, AIMessageChunk):
                token = chunk.content
                if token:
                    full_answer += token
                    yield {"type": "token", "data": token}

        yield {"type": "done", "data": {"answer": full_answer, "citations": citations}}

    except Exception as e:
        logger.error(f"流式问答失败: {e}")
        yield {"type": "error", "data": "问答服务暂时不可用，请稍后重试"}
