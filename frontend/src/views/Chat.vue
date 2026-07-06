<template>
  <div class="chat-page">
    <!-- 会话列表侧栏 -->
    <div class="chat-sidebar">
      <el-button type="primary" style="width:100%;margin-bottom:12px" @click="handleNewChat">
        <el-icon><Plus /></el-icon> 新对话
      </el-button>
      <div class="conversation-list">
        <div
          v-for="conv in chatStore.conversations"
          :key="conv.id"
          class="conv-item"
          :class="{ active: chatStore.currentConversation?.id === conv.id }"
          @click="selectConversation(conv.id)"
        >
          <div class="conv-title">{{ conv.title }}</div>
          <div class="conv-meta">
            <span>{{ formatTime(conv.updated_at) }}</span>
            <el-popconfirm title="确定删除此会话?" @confirm="handleDeleteConv(conv.id, $event)">
              <el-button text size="small" type="danger" :icon="Delete" @click.stop />
            </el-popconfirm>
          </div>
        </div>
        <el-empty v-if="chatStore.conversations.length === 0" description="暂无会话" :image-size="60" />
      </div>
    </div>

    <!-- 聊天主区域 -->
    <div class="chat-main">
      <div class="chat-messages" ref="messagesContainer">
        <!-- 欢迎页 -->
        <div v-if="!chatStore.currentConversation && messages.length === 0" class="chat-welcome">
          <h2>👋 欢迎使用 RAG 知识库问答</h2>
          <p>我是您的电商商品知识库助手，请问有什么可以帮助您的？</p>
          <div class="suggestions">
            <el-tag
              v-for="q in suggestQuestions"
              :key="q"
              class="suggest-tag"
              @click="handleSuggest(q)"
            >
              {{ q }}
            </el-tag>
          </div>
        </div>

        <!-- 消息列表 -->
        <div
          v-for="(msg, idx) in messages"
          :key="msg.id || idx"
          class="message-item"
          :class="msg.role"
        >
          <div class="message-avatar">
            <el-avatar v-if="msg.role === 'user'" :icon="UserFilled" size="small" />
            <el-avatar v-else icon="CPU" size="small" style="background:#409EFF" />
          </div>
          <div class="message-body">
            <div
              class="message-content markdown-body"
              v-html="renderMarkdown(msg.content)"
            />
            <!-- 打字光标 -->
            <span v-if="isTyping && idx === messages.length - 1 && msg.role === 'assistant'" class="typing-cursor">▊</span>
            <!-- 引用来源卡片 -->
            <CitationCard
              v-if="msg.citations && msg.citations.length > 0"
              :citations="msg.citations"
            />
          </div>
        </div>

        <!-- 加载动画 -->
        <div v-if="chatStore.loading && !isTyping" class="message-item assistant">
          <div class="message-avatar">
            <el-avatar icon="CPU" size="small" style="background:#409EFF" />
          </div>
          <div class="message-body">
            <div class="typing-dots">
              <span></span><span></span><span></span>
            </div>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="chat-input">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="2"
          placeholder="输入您的问题... (Enter 发送，Shift+Enter 换行)"
          @keydown.enter.exact="handleSend"
          :disabled="chatStore.loading"
          resize="none"
        />
        <el-button
          type="primary"
          :loading="chatStore.loading"
          :disabled="!inputText.trim()"
          @click="handleSend"
          class="send-btn"
        >
          <el-icon><Promotion /></el-icon> 发送
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, nextTick, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useChatStore } from '../stores/chat'
import { Plus, Delete, UserFilled, Promotion } from '@element-plus/icons-vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import CitationCard from '../components/CitationCard.vue'

const route = useRoute()
const router = useRouter()
const chatStore = useChatStore()
const inputText = ref('')
const messagesContainer = ref(null)
const isTyping = ref(false)

// 本地消息副本（用于打字机效果）
const messages = ref([])

const suggestQuestions = [
  '这款手机有什么特色功能？',
  '有什么适合送礼的商品推荐？',
  '最近有什么促销活动？',
  '这款产品的售后保修政策是什么？',
]

onMounted(async () => {
  await chatStore.fetchConversations()
  if (route.params.id) {
    await selectConversation(Number(route.params.id))
  }
})

// 同步 store 消息到本地 messages，仅在非打字状态下
watch(() => chatStore.messages, (newMsgs) => {
  if (!isTyping.value) {
    messages.value = [...newMsgs]
  }
}, { deep: true })

watch(() => messages.value.length, () => {
  nextTick(() => scrollToBottom())
})

function scrollToBottom() {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

async function handleNewChat() {
  chatStore.createConversation()
  messages.value = []
  router.push('/chat')
}

async function selectConversation(convId) {
  try {
    await chatStore.fetchConversation(convId)
    messages.value = [...chatStore.messages]
    router.push(`/chat/${convId}`)
    nextTick(() => scrollToBottom())
  } catch {
    chatStore.createConversation()
    messages.value = []
  }
}

async function handleDeleteConv(convId, event) {
  await chatStore.deleteConversation(convId)
  if (chatStore.currentConversation?.id === convId) {
    messages.value = []
  }
}

async function handleSend() {
  const text = inputText.value.trim()
  if (!text || chatStore.loading) return
  inputText.value = ''

  // 添加用户消息
  messages.value.push({
    id: Date.now(),
    role: 'user',
    content: text,
    citations: [],
    created_at: new Date().toISOString(),
  })
  nextTick(() => scrollToBottom())

  // 使用 SSE 流式获取回答
  const convId = chatStore.currentConversation?.id || null
  await sendMessageStream(text, convId)
}

// SSE 流式发送消息（打字机效果）
async function sendMessageStream(question, conversationId) {
  chatStore.loading = true
  isTyping.value = true

  const token = localStorage.getItem('access_token')
  const response = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify({ question, conversation_id: conversationId }),
  })

  // 添加空的 assistant 消息占位
  const assistantMsg = {
    id: Date.now() + 1,
    role: 'assistant',
    content: '',
    citations: [],
    created_at: new Date().toISOString(),
  }
  messages.value.push(assistantMsg)
  let buffer = ''

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let done = false

  while (!done) {
    const { value, done: streamDone } = await reader.read()
    done = streamDone
    if (value) {
      const text = decoder.decode(value, { stream: true })
      const lines = text.split('\n')

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            if (data.type === 'citations') {
              assistantMsg.citations = data.data
            } else if (data.type === 'token') {
              buffer += data.data
              // 打字机效果：逐字渲染（每30ms渲染一个字）
              typewriterRender(assistantMsg, buffer)
            } else if (data.type === 'done') {
              assistantMsg.content = buffer
              if (data.data?.conversation_id) {
                chatStore.currentConversation = { id: data.data.conversation_id }
                chatStore.fetchConversations()
              }
            } else if (data.type === 'error') {
              assistantMsg.content = '抱歉，出了点问题：' + data.data
            }
          } catch { /* ignore parse errors */ }
        }
      }
    }
  }

  isTyping.value = false
  chatStore.loading = false
  // 确保最终内容完整
  assistantMsg.content = buffer
  nextTick(() => scrollToBottom())
}

// 打字机渲染：buffer 中的内容逐字显示
let typewriterTimer = null
function typewriterRender(msg, fullText) {
  if (msg.content.length < fullText.length) {
    msg.content = fullText
    // Vue 响应式会自动更新，但需要等待下一帧
    nextTick(() => scrollToBottom())
  }
}

function handleSuggest(question) {
  inputText.value = question
  handleSend()
}

function renderMarkdown(text) {
  if (!text) return ''
  const raw = marked(text, { breaks: true })
  return DOMPurify.sanitize(raw, {
    ALLOWED_TAGS: ['p', 'br', 'strong', 'em', 'code', 'pre', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
      'ul', 'ol', 'li', 'a', 'blockquote', 'table', 'thead', 'tbody', 'tr', 'th', 'td', 'img', 'hr', 'span'],
    ALLOWED_ATTR: ['href', 'src', 'alt', 'title', 'class', 'target'],
  })
}

function formatTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  const now = new Date()
  const diff = now - d
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`
  return d.toLocaleDateString('zh-CN')
}
</script>

<style scoped>
.chat-page {
  display: flex;
  height: 100vh;
}
.chat-sidebar {
  width: 280px;
  background: #fff;
  border-right: 1px solid #e8e8e8;
  padding: 16px;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}
.conversation-list {
  flex: 1;
  overflow-y: auto;
}
.conv-item {
  padding: 12px;
  margin-bottom: 8px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid transparent;
}
.conv-item:hover {
  background: #f0f5ff;
}
.conv-item.active {
  background: #ecf5ff;
  border-color: #409EFF;
}
.conv-title {
  font-size: 14px;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.conv-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  color: #999;
  margin-top: 4px;
}
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
  min-width: 0;
}
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}
.chat-welcome {
  text-align: center;
  padding-top: 120px;
}
.chat-welcome h2 {
  font-size: 28px;
  color: #303133;
  margin-bottom: 12px;
}
.chat-welcome p {
  color: #909399;
  font-size: 16px;
  margin-bottom: 32px;
}
.suggestions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
}
.suggest-tag {
  cursor: pointer;
  padding: 8px 16px;
  font-size: 14px;
  transition: all 0.2s;
}
.suggest-tag:hover {
  background: #409EFF;
  color: #fff;
}
.message-item {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
  max-width: 85%;
}
.message-item.user {
  margin-left: auto;
  flex-direction: row-reverse;
}
.message-item.assistant {
  margin-right: auto;
}
.message-body {
  background: #fff;
  padding: 16px 20px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
  min-width: 0;
}
.user .message-body {
  background: #409EFF;
  color: #fff;
}
.message-content {
  line-height: 1.8;
}
.typing-cursor {
  display: inline-block;
  animation: blink 1s step-end infinite;
  color: #409EFF;
  font-weight: bold;
  margin-left: 2px;
}
@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
}
.chat-input {
  display: flex;
  align-items: flex-end;
  padding: 16px 24px;
  background: #fff;
  border-top: 1px solid #e8e8e8;
  gap: 12px;
}
.send-btn {
  height: 40px;
  flex-shrink: 0;
}
.typing-dots {
  display: flex;
  gap: 6px;
}
.typing-dots span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #c0c4cc;
  animation: typing 1.4s infinite both;
}
.typing-dots span:nth-child(2) { animation-delay: 0.2s; }
.typing-dots span:nth-child(3) { animation-delay: 0.4s; }
@keyframes typing {
  0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
  30% { transform: translateY(-6px); opacity: 1; }
}
</style>
