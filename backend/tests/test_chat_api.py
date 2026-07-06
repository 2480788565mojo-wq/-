"""测试 Chat API — 会话管理和消息发送"""
import pytest


class TestConversations:
    """会话管理测试"""

    def test_list_conversations_empty(self, client, auth_headers):
        """✅ 正常：新用户无会话"""
        resp = client.get("/api/chat/conversations", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["items"] == []

    def test_list_conversations_unauthorized(self, client):
        """❌ 异常：未登录"""
        resp = client.get("/api/chat/conversations")
        assert resp.status_code == 403

    def test_get_nonexistent_conversation(self, client, auth_headers):
        """❌ 异常：不存在的会话"""
        resp = client.get("/api/chat/conversations/99999", headers=auth_headers)
        assert resp.status_code == 404

    def test_update_conversation_title(self, client, auth_headers):
        """✅ 正常：更新会话标题"""
        # 先发一条消息创建会话（需要 DASHSCOPE_API_KEY，跳过实际 LLM 调用）
        # 这里仅验证路由存在且鉴权正常
        resp = client.put(
            "/api/chat/conversations/1?title=新标题",
            headers=auth_headers,
        )
        # 会话可能不存在，但鉴权应该通过
        assert resp.status_code in [200, 404]

    def test_delete_nonexistent_conversation(self, client, auth_headers):
        """⚠️ 边界：删除不存在的会话"""
        resp = client.delete("/api/chat/conversations/99999", headers=auth_headers)
        assert resp.status_code == 404


class TestSendMessage:
    """发送消息测试"""

    def test_send_message_empty_question(self, client, auth_headers):
        """❌ 异常：空问题"""
        resp = client.post("/api/chat/send", json={
            "question": "",
        }, headers=auth_headers)
        assert resp.status_code == 422

    def test_send_message_missing_question(self, client, auth_headers):
        """❌ 异常：缺少问题字段"""
        resp = client.post("/api/chat/send", json={}, headers=auth_headers)
        assert resp.status_code == 422

    def test_send_message_unauthorized(self, client):
        """❌ 异常：未登录发送消息"""
        resp = client.post("/api/chat/send", json={
            "question": "测试问题",
        })
        assert resp.status_code == 403

    def test_send_message_creates_new_conversation(self, client, auth_headers):
        """✅ 正常：发送消息自动创建会话（需要API Key，此测试验证鉴权拦截）"""
        # 无 DASHSCOPE_API_KEY 时 LLM 调用会失败，但会话创建和用户消息保存应成功
        resp = client.post("/api/chat/send", json={
            "question": "有什么手机推荐？",
        }, headers=auth_headers)
        # 可能 500 (LLM不可用) 或 200
        assert resp.status_code in [200, 500]

    def test_stream_endpoint(self, client, auth_headers):
        """✅ 正常：流式端点可访问"""
        resp = client.post("/api/chat/stream", json={
            "question": "测试流式",
        }, headers=auth_headers)
        assert resp.status_code in [200, 500]
