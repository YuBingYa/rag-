<template>
  <div class="auth-wrap">
    <el-card class="auth-card">
      <h2>注册账号</h2>
      <p class="sub">注册后即可进行课程知识库问答</p>
      <el-form @submit.prevent>
        <el-form-item>
          <el-input v-model="username" placeholder="用户名（3-32位）" :prefix-icon="User" />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="password"
            type="password"
            placeholder="密码（至少6位）"
            show-password
            :prefix-icon="Lock"
          />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="confirm"
            type="password"
            placeholder="确认密码"
            show-password
            :prefix-icon="Lock"
            @keyup.enter="onSubmit"
          />
        </el-form-item>
        <el-button type="primary" :loading="loading" style="width: 100%" @click="onSubmit">
          注册
        </el-button>
        <div class="link">
          <router-link to="/login">已有账号？去登录</router-link>
        </div>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()
const username = ref('')
const password = ref('')
const confirm = ref('')
const loading = ref(false)

async function onSubmit() {
  if (password.value !== confirm.value) return ElMessage.warning('两次输入的密码不一致')
  loading.value = true
  try {
    await auth.register(username.value, password.value)
    ElMessage.success('注册成功，请登录')
    router.push('/login')
  } catch (e) {
    /* 错误已由拦截器提示 */
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-wrap {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #eef2f7 0%, #dbe6f6 100%);
}
.auth-card {
  width: 380px;
}
.auth-card h2 {
  text-align: center;
  margin-bottom: 4px;
}
.sub {
  text-align: center;
  color: #909399;
  font-size: 13px;
  margin-bottom: 20px;
}
.link {
  text-align: center;
  margin-top: 12px;
  font-size: 14px;
}
</style>
