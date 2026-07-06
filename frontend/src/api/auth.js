import api from './index'

export const authAPI = {
  register(username, password) {
    return api.post('/auth/register', { username, password })
  },
  login(username, password) {
    return api.post('/auth/login', { username, password })
  },
  getMe() {
    return api.get('/auth/me')
  },
  changePassword(oldPassword, newPassword) {
    return api.put('/auth/change-password', { old_password: oldPassword, new_password: newPassword })
  },
}
