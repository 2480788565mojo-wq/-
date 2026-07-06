import api from './index'

export const knowledgeAPI = {
  uploadFile(file) {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/knowledge/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    })
  },
  createManual(title, content) {
    return api.post('/knowledge/manual', { title, content })
  },
  getDocuments(page = 1, pageSize = 20) {
    return api.get('/knowledge/documents', { params: { page, page_size: pageSize } })
  },
  getDocument(docId) {
    return api.get(`/knowledge/documents/${docId}`)
  },
  deleteDocument(docId) {
    return api.delete(`/knowledge/documents/${docId}`)
  },
  getStats() {
    return api.get('/knowledge/stats')
  },
}
