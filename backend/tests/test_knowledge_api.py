"""测试 Knowledge API — 知识库管理（管理员权限）"""
import pytest


class TestKnowledgeAccess:
    """知识库访问权限测试"""

    def test_unauthorized_access(self, client):
        """❌ 异常：未登录访问"""
        resp = client.get("/api/knowledge/documents")
        assert resp.status_code == 403

    def test_normal_user_access(self, client, user_auth_headers):
        """❌ 异常：普通用户访问"""
        resp = client.get("/api/knowledge/documents", headers=user_auth_headers)
        assert resp.status_code == 403

    def test_admin_access(self, client, auth_headers):
        """✅ 正常：管理员访问"""
        resp = client.get("/api/knowledge/documents", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data

    def test_admin_get_stats(self, client, auth_headers):
        """✅ 正常：管理员获取统计"""
        resp = client.get("/api/knowledge/stats", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "total_documents" in data
        assert "total_chunks" in data


class TestManualDocument:
    """手动录入文档测试"""

    def test_create_manual_document(self, client, auth_headers):
        """✅ 正常：创建手动文档"""
        resp = client.post("/api/knowledge/manual", json={
            "title": "测试商品信息",
            "content": "这是一个测试商品，售价 99 元，提供 30 天质保。",
        }, headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "document" in data
        assert data["document"]["title"] == "测试商品信息"

    def test_create_manual_empty_title(self, client, auth_headers):
        """❌ 异常：空标题"""
        resp = client.post("/api/knowledge/manual", json={
            "title": "",
            "content": "一些内容",
        }, headers=auth_headers)
        assert resp.status_code == 422

    def test_create_manual_empty_content(self, client, auth_headers):
        """❌ 异常：空内容"""
        resp = client.post("/api/knowledge/manual", json={
            "title": "标题",
            "content": "",
        }, headers=auth_headers)
        assert resp.status_code == 422


class TestListDocuments:
    """文档列表测试"""

    def test_list_documents_pagination(self, client, auth_headers):
        """✅ 正常：分页列表"""
        resp = client.get("/api/knowledge/documents?page=1&page_size=10", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["page"] == 1
        assert data["page_size"] == 10

    def test_get_nonexistent_document(self, client, auth_headers):
        """❌ 异常：不存在的文档"""
        resp = client.get("/api/knowledge/documents/99999", headers=auth_headers)
        assert resp.status_code == 404

    def test_delete_nonexistent_document(self, client, auth_headers):
        """⚠️ 边界：删除不存在文档"""
        resp = client.delete("/api/knowledge/documents/99999", headers=auth_headers)
        assert resp.status_code == 404


class TestUploadDocument:
    """文档上传测试"""

    def test_upload_without_file(self, client, auth_headers):
        """❌ 异常：无文件上传"""
        resp = client.post("/api/knowledge/upload", headers=auth_headers)
        assert resp.status_code == 422
