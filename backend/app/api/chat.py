"""对话问答 API 路由"""
import json
import asyncio
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
from app.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.services.conversation_service import ConversationService
from app.rag.chain import rag_qa, rag_qa_stream
from app.utils.cache import cache_qa_result, get_cached_qa
from loguru import logger

router = APIRouter(prefix="/api/chat", tags=["对话问答"])


class ChatRequest(BaseModel):
    conversation_id: Optional[int] = Field(None, description="会话ID，不传则创建新会话")
    question: str = Field(..., min_length=1, max_length=5000, description="用户问题")

class ChatResponse(BaseModel):
    conversation_id: int
    answer: str
    citations: list


@router.post("/send", response_model=ChatResponse, summary="发送消息（非流式）")
async def send_message(
    req: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """发送问题并获取 RAG 回答"""
    # 1. 获取或创建会话
    if req.conversation_id:
        conversation = ConversationService.get_conversation(db, req.conversation_id, current_user)
    else:
        conversation = ConversationService.create_conversation(db, current_user)

    # 2. 保存用户消息
    ConversationService.add_message(db, conversation.id, current_user, "user", req.question)

    # 3. 获取会话历史
    history = ConversationService.get_conversation_history(db, conversation.id, current_user)
    # 去掉刚刚添加的用户消息（chat_history应该不包含当前问题）
    history_for_rag = history[:-1] if history else []

    # 4. 检查缓存（仅当无历史对话时使用缓存）
    if not history_for_rag:
        cached = get_cached_qa(req.question)
        if cached:
            logger.info(f"命中缓存: {req.question[:50]}...")
            ConversationService.add_message(
                db, conversation.id, current_user, "assistant",
                cached["answer"], cached["citations"],
            )
            return ChatResponse(
                conversation_id=conversation.id,
                answer=cached["answer"],
                citations=cached["citations"],
            )

    # 5. 执行 RAG 问答
    try:
        result = await rag_qa(req.question, history_for_rag)
    except Exception as e:
        logger.error(f"RAG问答失败: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"问答服务出错: {str(e)}")

    # 6. 缓存结果（仅无历史对话时）
    if not history_for_rag:
        cache_qa_result(req.question, result["answer"], result["citations"])

    # 7. 保存助手回答
    ConversationService.add_message(
        db, conversation.id, current_user, "assistant",
        result["answer"], result["citations"],
    )

    return ChatResponse(
        conversation_id=conversation.id,
        answer=result["answer"],
        citations=result["citations"],
    )


@router.post("/stream", summary="发送消息（流式 SSE）")
async def send_message_stream(
    req: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """发送问题并获取流式 RAG 回答（Server-Sent Events）"""
    # 1. 获取或创建会话
    if req.conversation_id:
        conversation = ConversationService.get_conversation(db, req.conversation_id, current_user)
    else:
        conversation = ConversationService.create_conversation(db, current_user)

    # 2. 保存用户消息
    ConversationService.add_message(db, conversation.id, current_user, "user", req.question)

    # 3. 获取会话历史
    history = ConversationService.get_conversation_history(db, conversation.id, current_user)
    history_for_rag = history[:-1] if history else []

    # 4. 流式生成（独立 DB 会话，避免跨异步任务问题）
    conv_id = conversation.id
    user_id = current_user.id

    async def generate():
        full_answer = ""
        all_citations = []
        # 创建独立 DB 会话用于 generator 内部
        from app.database import SessionLocal
        gen_db = SessionLocal()
        try:
            async for chunk in rag_qa_stream(req.question, history_for_rag):
                if chunk["type"] == "citations":
                    all_citations = chunk["data"]
                    yield f"data: {json.dumps({'type': 'citations', 'data': all_citations}, ensure_ascii=False)}\n\n"
                elif chunk["type"] == "token":
                    full_answer += chunk["data"]
                    yield f"data: {json.dumps({'type': 'token', 'data': chunk['data']}, ensure_ascii=False)}\n\n"
                elif chunk["type"] == "done":
                    # 用独立会话保存助手消息
                    try:
                        from app.models.user import User as UserModel
                        gen_user = gen_db.query(UserModel).filter(UserModel.id == user_id).first()
                        if gen_user:
                            ConversationService.add_message(
                                gen_db, conv_id, gen_user, "assistant",
                                full_answer, all_citations,
                            )
                    except Exception as save_err:
                        logger.error(f"保存流式消息失败: {save_err}")
                    yield f"data: {json.dumps({'type': 'done', 'data': {'conversation_id': conv_id}}, ensure_ascii=False)}\n\n"
        except asyncio.CancelledError:
            # 客户端断开连接，优雅取消
            logger.info(f"SSE 流被取消 (conversation {conv_id})")
        except Exception as e:
            logger.error(f"流式问答失败: {e}")
            yield f"data: {json.dumps({'type': 'error', 'data': str(e)}, ensure_ascii=False)}\n\n"
        finally:
            gen_db.close()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/conversations", summary="获取会话列表")
def list_conversations(
    page: int = 1,
    page_size: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取当前用户的会话列表"""
    return ConversationService.list_conversations(db, current_user, page, page_size)


@router.get("/conversations/{conv_id}", summary="获取会话详情和消息")
def get_conversation(
    conv_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取会话详情及所有消息"""
    conv = ConversationService.get_conversation(db, conv_id, current_user)
    messages = ConversationService.get_messages(db, conv_id, current_user)
    return {"conversation": conv.to_dict(), "messages": messages}


@router.put("/conversations/{conv_id}", summary="更新会话标题")
def update_conversation_title(
    conv_id: int,
    title: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """更新会话标题"""
    conv = ConversationService.update_conversation_title(db, conv_id, current_user, title)
    return {"conversation": conv.to_dict()}


@router.delete("/conversations/{conv_id}", summary="删除会话")
def delete_conversation(
    conv_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除指定会话及其所有消息"""
    ConversationService.delete_conversation(db, conv_id, current_user)
    return {"message": "会话已删除"}
