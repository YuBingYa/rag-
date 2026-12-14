import { defineStore } from 'pinia'
import { conversationApi } from '../api'

export const useChatStore = defineStore('chat', {
  state: () => ({
    sessions: [],
    currentId: null,
    messages: [],
  }),
  actions: {
    async loadSessions() {
      this.sessions = await conversationApi.list()
    },
    async openSession(id) {
      this.currentId = id
      this.messages = await conversationApi.messages(id)
    },
    async newSession() {
      const c = await conversationApi.create()
      this.currentId = c.id
      this.messages = []
      await this.loadSessions()
    },
    async renameSession(id, title) {
      await conversationApi.rename(id, title)
      await this.loadSessions()
    },
    async removeSession(id) {
      await conversationApi.remove(id)
      if (this.currentId === id) {
        this.currentId = null
        this.messages = []
      }
      await this.loadSessions()
    },
    reset() {
      this.sessions = []
      this.currentId = null
      this.messages = []
    },
  },
})
