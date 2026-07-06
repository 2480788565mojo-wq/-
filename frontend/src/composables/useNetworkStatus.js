import { ref, onMounted, onUnmounted } from 'vue'
import { ElNotification } from 'element-plus'

export function useNetworkStatus() {
  const online = ref(navigator.onLine)
  const showReconnected = ref(false)

  function handleOnline() {
    online.value = true
    showReconnected.value = true
    ElNotification({
      title: '✅ 网络已恢复',
      message: '已重新连接到服务器',
      type: 'success',
      duration: 3000,
    })
    setTimeout(() => { showReconnected.value = false }, 3000)
  }

  function handleOffline() {
    online.value = false
    ElNotification({
      title: '⚠️ 网络连接断开',
      message: '请检查网络连接后刷新页面',
      type: 'warning',
      duration: 0, // 不自动关闭
    })
  }

  // 定期健康检查
  let healthTimer = null
  function startHealthCheck() {
    healthTimer = setInterval(async () => {
      try {
        await fetch('/health', { method: 'GET', signal: AbortSignal.timeout(5000) })
        if (!online.value) {
          handleOnline()
        }
      } catch {
        if (online.value) {
          // 健康检查失败但 navigator 认为在线 → 可能后端挂了
        }
      }
    }, 30000) // 每30秒检查
  }

  function stopHealthCheck() {
    if (healthTimer) {
      clearInterval(healthTimer)
      healthTimer = null
    }
  }

  onMounted(() => {
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)
    startHealthCheck()
  })

  onUnmounted(() => {
    window.removeEventListener('online', handleOnline)
    window.removeEventListener('offline', handleOffline)
    stopHealthCheck()
  })

  return { online, showReconnected }
}
