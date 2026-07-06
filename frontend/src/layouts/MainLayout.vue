<template>
  <el-container class="layout-container" :class="{ dark: isDark }">
    <!-- 网络状态提示条 -->
    <div v-if="!online" class="network-banner offline">
      ⚠️ 网络连接断开，请检查网络
    </div>
    <div v-if="showReconnected" class="network-banner online">
      ✅ 已恢复连接
    </div>

    <!-- 侧边栏 -->
    <el-aside :width="isCollapsed ? '64px' : '260px'" class="layout-aside">
      <div class="aside-header">
        <h2 v-show="!isCollapsed" class="aside-title">📚 RAG 知识库问答</h2>
        <el-button :icon="isCollapsed ? 'Expand' : 'Fold'" text @click="isCollapsed = !isCollapsed" />
      </div>

      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapsed"
        router
        class="aside-menu"
        background-color="transparent"
      >
        <el-menu-item index="/chat">
          <el-icon><ChatDotRound /></el-icon>
          <span>智能问答</span>
        </el-menu-item>
        <el-menu-item v-if="authStore.isAdmin" index="/knowledge">
          <el-icon><Folder /></el-icon>
          <span>知识库管理</span>
        </el-menu-item>
        <el-menu-item index="/profile">
          <el-icon><User /></el-icon>
          <span>个人中心</span>
        </el-menu-item>
      </el-menu>

      <!-- 底部工具区 -->
      <div class="aside-footer">
        <div class="aside-tools">
          <el-tooltip :content="isDark ? '切换浅色模式' : '切换深色模式'" placement="right">
            <el-button text @click="toggleTheme" style="width:100%">
              <el-icon><Sunny v-if="isDark" /><Moon v-else /></el-icon>
              <span v-show="!isCollapsed">{{ isDark ? '浅色模式' : '深色模式' }}</span>
            </el-button>
          </el-tooltip>
        </div>
        <el-button text @click="handleLogout" style="width:100%">
          <el-icon><SwitchButton /></el-icon>
          <span v-show="!isCollapsed">退出登录</span>
        </el-button>
      </div>
    </el-aside>

    <!-- 主内容区 -->
    <el-main class="layout-main">
      <router-view />
    </el-main>
  </el-container>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useTheme } from '../composables/useTheme'
import { useNetworkStatus } from '../composables/useNetworkStatus'
import { ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const isCollapsed = ref(false)

const { isDark, toggleTheme } = useTheme()
const { online, showReconnected } = useNetworkStatus()

const activeMenu = computed(() => {
  if (route.path.startsWith('/knowledge')) return '/knowledge'
  if (route.path.startsWith('/profile')) return '/profile'
  return '/chat'
})

function handleLogout() {
  ElMessageBox.confirm('确定要退出登录吗？', '退出确认', { type: 'warning' })
    .then(() => {
      authStore.logout()
      router.push('/login')
    })
    .catch(() => {})
}
</script>

<style scoped>
.layout-container {
  height: 100vh;
}
.network-banner {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 9999;
  text-align: center;
  padding: 6px;
  font-size: 13px;
  font-weight: 500;
  animation: slideDown 0.3s ease;
}
.network-banner.offline {
  background: #f56c6c;
  color: #fff;
}
.network-banner.online {
  background: #67c23a;
  color: #fff;
}
@keyframes slideDown {
  from { transform: translateY(-100%); }
  to { transform: translateY(0); }
}
.layout-aside {
  background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
  color: #fff;
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
  overflow: hidden;
}
.dark .layout-aside {
  background: linear-gradient(180deg, #0d0d1a 0%, #1a1a2e 100%);
}
.aside-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  border-bottom: 1px solid rgba(255,255,255,0.1);
}
.aside-title {
  font-size: 16px;
  white-space: nowrap;
  color: #e0e0e0;
}
.aside-menu {
  flex: 1;
  border-right: none;
}
.aside-menu .el-menu-item {
  color: #c0c0c0;
}
.aside-menu .el-menu-item:hover,
.aside-menu .el-menu-item.is-active {
  background-color: rgba(64,158,255,0.15) !important;
  color: #409EFF;
}
.aside-footer {
  border-top: 1px solid rgba(255,255,255,0.1);
}
.aside-tools {
  padding: 4px 0;
  border-bottom: 1px solid rgba(255,255,255,0.06);
  color: #c0c0c0;
}
.layout-main {
  background: var(--bg-main, #f5f7fa);
  padding: 0;
  overflow: hidden;
}
</style>
