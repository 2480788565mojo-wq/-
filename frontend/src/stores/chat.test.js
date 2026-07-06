import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useChatStore } from './chat'

// Mock chat API
vi.mock('../api/chat', () => ({
  chatAPI: {
    sendMessage: vi.fn((question, conversationId) => {
      if (!question) throw new Error('问题不能为空')
      return Promise.resolve({
        conversation_id: conversationId || 1,
        answer: `回答: ${question}`,
        citations: [
          { document_title: '测试文档', content: '相关内容...', score: 0.9, source: 'manual' },
        ],
      })
    }),
    getConversations: vi.fn(() => Promise.resolve({
      items: [
        { id: 1, title: '会话1', message_count: 3, updated_at: '2024-01-01T00:00:00' },
        { id: 2, title: '会话2', message_count: 1, updated_at: '2024-01-02T00:00:00' },
      ],
      total: 2,
    })),
    getConversation: vi.fn((convId) => Promise.resolve({
      conversation: { id: convId, title: '测试会话', message_count: 2 },
      messages: [
        { id: 1, role: 'user', content: '你好', citations: [], created_at: '2024-01-01' },
        { id: 2, role: 'assistant', content: '你好！有什么可以帮您？', citations: [], created_at: '2024-01-01' },
      ],
    })),
    deleteConversation: vi.fn(() => Promise.resolve({ message: '已删除' })),
    updateConversationTitle: vi.fn((id, title) => Promise.resolve({ conversation: { id, title } })),
  },
}))

describe('ChatStore 聊天状态管理', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('✅ 初始状态：空消息列表', () => {
    const store = useChatStore()
    expect(store.messages).toEqual([])
    expect(store.currentConversation).toBeNull()
    expect(store.loading).toBe(false)
  })

  it('✅ 正常发送消息：接收回答和引用', async () => {
    const store = useChatStore()
    await store.sendMessage('有什么推荐的手机？')

    // 应该有用户消息和助手回答
    expect(store.messages.length).toBe(2)
    expect(store.messages[0].role).toBe('user')
    expect(store.messages[0].content).toBe('有什么推荐的手机？')
    expect(store.messages[1].role).toBe('assistant')
    expect(store.messages[1].citations).toHaveLength(1)
    expect(store.currentConversation.id).toBe(1)
  })

  it('✅ 正常：发送消息时 loading 状态变化', async () => {
    const store = useChatStore()
    // sendMessage 同步设置 loading = true，然后异步调用 API
    const promise = store.sendMessage('测试')
    expect(store.loading).toBe(true) // 正在发送中
    await promise
    expect(store.loading).toBe(false) // 发送完成
  })

  it('✅ 正常：获取会话列表', async () => {
    const store = useChatStore()
    await store.fetchConversations()
    expect(store.conversations).toHaveLength(2)
    expect(store.conversations[0].title).toBe('会话1')
  })

  it('✅ 正常：获取指定会话消息', async () => {
    const store = useChatStore()
    await store.fetchConversation(1)
    expect(store.currentConversation.id).toBe(1)
    expect(store.messages).toHaveLength(2)
    expect(store.messages[0].content).toBe('你好')
  })

  it('✅ 正常：创建新会话', () => {
    const store = useChatStore()
    store.createConversation()
    expect(store.currentConversation).toBeNull()
    expect(store.messages).toEqual([])
  })

  it('✅ 正常：删除会话', async () => {
    const store = useChatStore()
    // 先获取列表
    await store.fetchConversations()
    expect(store.conversations).toHaveLength(2)

    // 删除一个
    await store.deleteConversation(1)
    expect(store.conversations).toHaveLength(1)
  })

  it('⚠️ 边界：删除当前打开的会话', async () => {
    const store = useChatStore()
    await store.fetchConversation(1)
    expect(store.currentConversation).not.toBeNull()

    await store.deleteConversation(1)
    expect(store.currentConversation).toBeNull()
    expect(store.messages).toEqual([])
  })
})
