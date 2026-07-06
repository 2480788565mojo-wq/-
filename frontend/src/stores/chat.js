import { defineStore } from 'pinia'
import { ref } from 'vue'
import { chatAPI } from '../api/chat'

export const useChatStore = defineStore('chat', () => {
  const conversations = ref([])
  const currentConversation = ref(null)
  const messages = ref([])
  const loading = ref(false)

  async function fetchConversations() {
    const res = await chatAPI.getConversations()
    conversations.value = res.items
  }

  async function fetchConversation(convId) {
    const res = await chatAPI.getConversation(convId)
    currentConversation.value = res.conversation
    messages.value = res.messages
  }

  async function sendMessage(question, conversationId = null) {
    loading.value = true
    // 暂时添加用户消息
    messages.value.push({
      id: Date.now(),
      role: 'user',
      content: question,
      citations: [],
      created_at: new Date().toISOString(),
    })

    try {
      const res = await chatAPI.sendMessage(question, conversationId)
      currentConversation.value = { id: res.conversation_id }
      messages.value.push({
        id: Date.now() + 1,
        role: 'assistant',
        content: res.answer,
        citations: res.citations,
        created_at: new Date().toISOString(),
      })
      await fetchConversations()
      return res
    } finally {
      loading.value = false
    }
  }

  async function createConversation() {
    currentConversation.value = null
    messages.value = []
  }

  async function deleteConversation(convId) {
    await chatAPI.deleteConversation(convId)
    conversations.value = conversations.value.filter(c => c.id !== convId)
    if (currentConversation.value?.id === convId) {
      currentConversation.value = null
      messages.value = []
    }
  }

  return {
    conversations,
    currentConversation,
    messages,
    loading,
    fetchConversations,
    fetchConversation,
    sendMessage,
    createConversation,
    deleteConversation,
  }
})
