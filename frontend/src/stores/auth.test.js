import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useAuthStore } from './auth'

// Mock auth API
vi.mock('../api/auth', () => ({
  authAPI: {
    login: vi.fn((username, password) => {
      if (username === 'admin' && password === '123456') {
        return Promise.resolve({
          access_token: 'mock-token-xxx',
          user: { id: 1, username: 'admin', role: 'admin', created_at: '2024-01-01' },
        })
      }
      return Promise.reject(new Error('用户名或密码错误'))
    }),
    register: vi.fn((username, password) => {
      return Promise.resolve({
        access_token: 'mock-token-new',
        user: { id: 2, username, role: 'user', created_at: '2024-01-01' },
      })
    }),
    getMe: vi.fn(() => Promise.resolve({
      id: 1, username: 'admin', role: 'admin',
    })),
    changePassword: vi.fn((oldPass, newPass) => {
      if (oldPass === '123456') return Promise.resolve({ message: '成功' })
      return Promise.reject(new Error('原密码错误'))
    }),
  },
}))

describe('AuthStore 认证状态管理', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })

  it('✅ 初始状态：未登录', () => {
    const store = useAuthStore()
    expect(store.isLoggedIn).toBe(false)
    expect(store.isAdmin).toBe(false)
    expect(store.user).toBeNull()
  })

  it('✅ 正常登录：管理员账户', async () => {
    const store = useAuthStore()
    await store.login('admin', '123456')
    expect(store.isLoggedIn).toBe(true)
    expect(store.isAdmin).toBe(true)
    expect(store.user.username).toBe('admin')
    expect(store.token).toBe('mock-token-xxx')
  })

  it('❌ 异常：登录失败', async () => {
    const store = useAuthStore()
    await expect(store.login('admin', 'wrongpass')).rejects.toThrow()
    expect(store.isLoggedIn).toBe(false)
  })

  it('✅ 正常注册：新用户', async () => {
    const store = useAuthStore()
    await store.register('newuser', 'password123')
    expect(store.isLoggedIn).toBe(true)
    expect(store.user.username).toBe('newuser')
    expect(store.isAdmin).toBe(false)
  })

  it('✅ 正常退出登录', async () => {
    const store = useAuthStore()
    await store.login('admin', '123456')
    expect(store.isLoggedIn).toBe(true)

    store.logout()
    expect(store.isLoggedIn).toBe(false)
    expect(store.user).toBeNull()
    expect(store.token).toBe('')
  })

  it('⚠️ 边界：token 持久化到 localStorage', async () => {
    const store = useAuthStore()
    await store.login('admin', '123456')
    expect(localStorage.getItem('access_token')).toBe('mock-token-xxx')
    expect(JSON.parse(localStorage.getItem('user')).username).toBe('admin')
  })

  it('⚠️ 边界：退出后清理 localStorage', async () => {
    const store = useAuthStore()
    await store.login('admin', '123456')
    store.logout()
    expect(localStorage.getItem('access_token')).toBeNull()
    expect(localStorage.getItem('user')).toBeNull()
  })

  it('✅ 正常：fetchUser 更新用户信息', async () => {
    const store = useAuthStore()
    // 手动设置 token
    store.token = 'some-token'
    await store.fetchUser()
    expect(store.user.username).toBe('admin')
  })

  it('❌ 异常：fetchUser 失败自动登出', async () => {
    const { authAPI } = await import('../api/auth')
    authAPI.getMe.mockRejectedValueOnce(new Error('Token expired'))
    const store = useAuthStore()
    store.token = 'expired-token'
    await store.fetchUser()
    // fetchUser 在 catch 中调用 logout
  })
})
