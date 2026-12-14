<template>
  <div class="auth-wrap">
    <el-card class="auth-card">
      <h2>修改密码</h2>
      <p class="sub">当前账号：{{ auth.user?.username }}</p>
      <el-form @submit.prevent>
        <el-form-item>
          <el-input v-model="oldPassword" type="password" placeholder="原密码" show-password :prefix-icon="Lock" />
        </el-form-item>
        <el-form-item>
          <el-input v-model="newPassword" type="password" placeholder="新密码（至少6位）" show-password :prefix-icon="Lock" />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="confirm"
            type="password"
            placeholder="确认新密码"
            show-password
            :prefix-icon="Lock"
            @keyup.enter="onSubmit"
          />
        </el-form-item>
        <el-button type="primary" :loading="loading" style="width: 100%" @click="onSubmit">
          确认修改
        </el-button>
        <div class="link">
          <router-link to="/chat">返回问答</router-link>
        </div>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock } from '@element-plus/icons-vue'
import { authApi } from '../api'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()
const oldPassword = ref('')
const newPassword = ref('')
const confirm = ref('')
const loading = ref(false)

async function onSubmit() {
  if (newPassword.value !== confirm.value) return ElMessage.warning('两次输入的密码不一致')
  loading.value = true
  try {
    await authApi.changePassword({
      old_password: oldPassword.value,
      new_password: newPassword.value,
    })
    ElMessage.success('密码修改成功，请重新登录')
    auth.logout()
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
