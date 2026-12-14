import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  { path: '/login', component: () => import('../views/Login.vue'), meta: { public: true } },
  { path: '/register', component: () => import('../views/Register.vue'), meta: { public: true } },
  { path: '/', redirect: '/chat' },
  { path: '/chat', component: () => import('../views/Chat.vue') },
  { path: '/profile', component: () => import('../views/Profile.vue') },
  {
    path: '/admin/knowledge',
    component: () => import('../views/KnowledgeAdmin.vue'),
    meta: { admin: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (!to.meta.public && !auth.token) return { path: '/login' }
  if (to.meta.admin && auth.user?.role !== 'admin') return { path: '/chat' }
  return true
})

export default router
