import api from './index'

export const chatAPI = {
  sendMessage(question, conversationId = null) {
    return api.post('/chat/send', { question, conversation_id: conversationId })
  },
  getConversations(page = 1, pageSize = 50) {
    return api.get('/chat/conversations', { params: { page, page_size: pageSize } })
  },
  getConversation(convId) {
    return api.get(`/chat/conversations/${convId}`)
  },
  updateConversationTitle(convId, title) {
    return api.put(`/chat/conversations/${convId}?title=${encodeURIComponent(title)}`)
  },
  deleteConversation(convId) {
    return api.delete(`/chat/conversations/${convId}`)
  },
}
