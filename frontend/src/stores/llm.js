import { defineStore } from 'pinia'
import { llmApi } from '../api'

export const useLlmStore = defineStore('llm', {
  state: () => ({
    providers: [],
    selected: localStorage.getItem('llm_provider') || '',
    default: '',
  }),
  getters: {
    current: (s) => s.providers.find((p) => p.id === s.selected) || null,
  },
  actions: {
    async fetchProviders() {
      const res = await llmApi.providers()
      this.providers = res.providers
      this.default = res.default
      if (!this.selected || !this.providers.some((p) => p.id === this.selected)) {
        this.selected = res.default
      }
    },
    select(id) {
      this.selected = id
      localStorage.setItem('llm_provider', id)
    },
  },
})
