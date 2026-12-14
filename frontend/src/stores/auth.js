import { defineStore } from 'pinia'
import { authApi } from '../api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    refreshToken: localStorage.getItem('refresh_token') || '',
    user: null,
  }),
  getters: {
    isAdmin: (s) => s.user?.role === 'admin',
  },
  actions: {
    setTokens({ access_token, refresh_token }) {
      this.token = access_token
      this.refreshToken = refresh_token
      localStorage.setItem('token', access_token)
      localStorage.setItem('refresh_token', refresh_token)
    },
    async login(username, password) {
      const res = await authApi.login({ username, password })
      this.setTokens(res)
      await this.fetchMe()
    },
    async register(username, password) {
      await authApi.register({ username, password })
    },
    async fetchMe() {
      this.user = await authApi.me()
    },
    logout() {
      this.token = ''
      this.refreshToken = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('refresh_token')
    },
  },
})
