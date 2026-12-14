<template>
  <el-container class="chat-page">
    <el-header class="header">
      <div class="logo">📚 课程知识库问答系统</div>
      <div class="header-right">
        <el-button
          v-if="auth.isAdmin"
          link
          type="primary"
          @click="$router.push('/admin/knowledge')"
        >
          知识库管理
        </el-button>
        <el-dropdown @command="onCommand">
          <span class="user">
            {{ auth.user?.username }}
            <el-icon><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="profile">修改密码</el-dropdown-item>
              <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>

    <el-container class="body">
      <el-aside width="260px" class="sidebar">
        <el-button type="primary" style="width: 100%" @click="newSession">
          <el-icon><Plus /></el-icon>&nbsp;新建会话
        </el-button>

        <div class="session-list">
          <div
            v-for="s in chat.sessions"
            :key="s.id"
            class="session-item"
            :class="{ active: s.id === chat.currentId }"
            @click="openSession(s.id)"
          >
            <div class="session-title" :title="s.title">{{ s.title }}</div>
            <div class="session-actions" @click.stop>
              <el-icon class="act" title="重命名" @click="renameSession(s)">
                <EditPen />
              </el-icon>
              <el-icon class="act" title="删除" @click="removeSession(s)">
                <Delete />
              </el-icon>
            </div>
          </div>
          <el-empty
            v-if="!chat.sessions.length"
            :image-size="70"
            description="暂无会话"
          />
        </div>
      </el-aside>

      <el-main class="main">
        <div class="messages" ref="messagesEl">
          <el-empty
            v-if="!chat.messages.length"
            class="empty-hint"
            description="向课程知识库提问吧，例如：这门课的实验三怎么做？"
          />
          <template v-else>
            <div
              v-for="m in chat.messages"
              :key="m.id"
              class="msg-row"
              :class="m.role"
            >
              <div class="avatar">{{ m.role === 'user' ? '我' : 'AI' }}</div>
              <div class="bubble">
                <div
                  v-if="m.role === 'assistant'"
                  class="answer"
                  v-html="renderAnswer(m.content)"
                  @click="onAnswerClick"
                ></div>
                <div v-else class="plain">{{ m.content }}</div>

                <div v-if="m.streaming && !m.content" class="typing">
                  <span></span><span></span><span></span>
                </div>

                <div v-if="m.citations?.length" class="citations">
                  <div class="citations-title">📎 参考来源</div>
                  <div
                    v-for="c in m.citations"
                    :key="c.index"
                    :id="`cite-${c.index}`"
                    class="cite-card"
                  >
                    <div class="cite-head">
                      <el-tag size="small" type="primary">[{{ c.index }}]</el-tag>
                      <span class="cite-src">
                        {{ c.document_title }}<template v-if="c.page != null"> · 第{{ c.page }}页</template>
                      </span>
                    </div>
                    <p class="cite-content">{{ c.content }}</p>
                  </div>
                </div>
              </div>
            </div>
          </template>
        </div>

        <div class="filter-bar">
          <el-select v-model="courseFilter" placeholder="全部课程" clearable style="width: 180px">
            <el-option label="全部课程" value="" />
            <el-option v-for="c in courses" :key="c" :label="c" :value="c" />
          </el-select>
          <el-select v-model="reviewMode" style="width: 130px">
            <el-option v-for="m in reviewModes" :key="m.value" :label="m.label" :value="m.value" />
          </el-select>
        </div>

        <div class="input-bar">
          <el-select
            v-model="llm.selected"
            class="provider-select"
            placeholder="选择模型"
            @change="(v) => llm.select(v)"
          >
            <el-option
              v-for="p in llm.providers"
              :key="p.id"
              :label="p.label"
              :value="p.id"
              :disabled="!p.available"
            >
              <div class="provider-option">
                <span>{{ p.label }}</span>
                <span class="provider-model">{{ p.available ? p.model : '未配置 Key' }}</span>
              </div>
            </el-option>
          </el-select>

          <el-input
            v-model="question"
            class="question-input"
            placeholder="请输入课程相关问题，Enter 发送，Shift+Enter 换行"
            type="textarea"
            :rows="1"
            :autosize="{ minRows: 1, maxRows: 5 }"
            @keydown.enter.exact.prevent="send"
          />
          <el-button
            type="primary"
            :icon="Promotion"
            :loading="streaming"
            :disabled="streaming"
            @click="send"
          >
            发送
          </el-button>
        </div>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown, Plus, Promotion, EditPen, Delete } from '@element-plus/icons-vue'
import { marked } from 'marked'
import { useAuthStore } from '../stores/auth'
import { useLlmStore } from '../stores/llm'
import { useChatStore } from '../stores/chat'
import { courseApi, streamChat } from '../api'

marked.setOptions({ gfm: true, breaks: true })

const router = useRouter()
const auth = useAuthStore()
const llm = useLlmStore()
const chat = useChatStore()

const question = ref('')
const streaming = ref(false)
const messagesEl = ref(null)
const courseFilter = ref('')
const reviewMode = ref('default')
const courses = ref([])
const reviewModes = [
  { label: '普通问答', value: 'default' },
  { label: '考点总结', value: 'summary' },
  { label: '背诵简答', value: 'recite' },
  { label: '生成考题', value: 'quiz' },
]

onMounted(async () => {
  await auth.fetchMe()
  await llm.fetchProviders()
  await chat.loadSessions()
  loadCourses()
  if (chat.sessions.length) await chat.openSession(chat.sessions[0].id)
})

async function loadCourses() {
  try {
    courses.value = await courseApi.list()
  } catch (e) {
    /* ignore */
  }
}

function onCommand(cmd) {
  if (cmd === 'profile') router.push('/profile')
  if (cmd === 'logout') {
    auth.logout()
    chat.reset()
    router.push('/login')
  }
}

async function newSession() {
  await chat.newSession()
  scrollBottom()
}

async function openSession(id) {
  if (streaming.value) return
  if (id === chat.currentId) return
  await chat.openSession(id)
  scrollBottom()
}

async function renameSession(s) {
  try {
    const { value } = await ElMessageBox.prompt('请输入新的会话标题', '重命名', {
      inputValue: s.title,
      inputValidator: (v) => (v && v.trim() ? true : '标题不能为空'),
    })
    await chat.renameSession(s.id, value.trim())
  } catch (e) {
    /* 取消 */
  }
}

async function removeSession(s) {
  try {
    await ElMessageBox.confirm(`确认删除会话「${s.title}」及其全部消息？`, '删除确认', {
      type: 'warning',
    })
    await chat.removeSession(s.id)
  } catch (e) {
    /* 取消 */
  }
}

function renderAnswer(text) {
  if (!text) return ''
  const safe = (text || '').replace(/<script[\s\S]*?<\/script>/gi, '')
  const withCite = safe.replace(/\[(\d+)\](?!\()/g, '<sup class="cite" data-i="$1">[$1]</sup>')
  return marked.parse(withCite)
}

function onAnswerClick(e) {
  const el = e.target?.closest?.('.cite')
  if (!el) return
  const i = el.getAttribute('data-i')
  document.getElementById(`cite-${i}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })
}

function scrollBottom() {
  nextTick(() => {
    if (messagesEl.value) messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  })
}

async function send() {
  const q = question.value.trim()
  if (!q) return ElMessage.warning('请输入问题')
  if (streaming.value) return
  if (!llm.current) return ElMessage.warning('请先选择模型')

  if (!chat.currentId) await chat.newSession()

  chat.messages.push({ id: `u-${Date.now()}`, role: 'user', content: q })
  const assistant = {
    id: `a-${Date.now()}`,
    role: 'assistant',
    content: '',
    citations: [],
    streaming: true,
  }
  chat.messages.push(assistant)
  question.value = ''
  streaming.value = true
  scrollBottom()

  try {
    await streamChat(
      {
        question: q,
        conversation_id: chat.currentId,
        provider: llm.selected,
        course_filter: courseFilter.value,
        review_mode: reviewMode.value,
      },
      {
        onToken: (t) => {
          assistant.content += t
          scrollBottom()
        },
        onCitations: (c) => {
          assistant.citations = c
        },
        onDone: () => {
          assistant.streaming = false
          chat.loadSessions()
        },
        onError: (e) => {
          assistant.streaming = false
          if (!assistant.content) assistant.content = '生成失败：' + e.message
          ElMessage.error(e.message)
        },
      },
    )
  } catch (e) {
    assistant.streaming = false
    if (!assistant.content) assistant.content = '生成失败：' + e.message
  } finally {
    streaming.value = false
    assistant.streaming = false
    scrollBottom()
  }
}
</script>

<style scoped>
.chat-page {
  height: 100vh;
}
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
}
.logo {
  font-size: 18px;
  font-weight: 600;
}
.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.user {
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 14px;
}
.body {
  height: calc(100vh - 60px);
}
.sidebar {
  background: #f7f8fa;
  border-right: 1px solid #e4e7ed;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.session-list {
  flex: 1;
  overflow-y: auto;
}
.session-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-radius: 6px;
  cursor: pointer;
  margin-bottom: 4px;
  color: #303133;
}
.session-item:hover {
  background: #e9edf3;
}
.session-item.active {
  background: #d9ecff;
  color: #409eff;
}
.session-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
}
.session-actions {
  display: none;
  gap: 6px;
}
.session-item:hover .session-actions {
  display: flex;
}
.act {
  cursor: pointer;
  color: #909399;
}
.act:hover {
  color: #409eff;
}
.main {
  display: flex;
  flex-direction: column;
  background: #fff;
  padding: 0;
}
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px 32px;
  background: #fafafa;
}
.empty-hint {
  margin-top: 20vh;
}
.msg-row {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
}
.msg-row.user {
  flex-direction: row-reverse;
}
.avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  color: #fff;
  flex-shrink: 0;
}
.msg-row.user .avatar {
  background: #409eff;
}
.msg-row.assistant .avatar {
  background: #67c23a;
}
.bubble {
  max-width: 72%;
  padding: 12px 16px;
  border-radius: 10px;
  font-size: 14px;
  line-height: 1.7;
}
.msg-row.user .bubble {
  background: #409eff;
  color: #fff;
  border-top-right-radius: 2px;
}
.msg-row.assistant .bubble {
  background: #fff;
  color: #303133;
  border: 1px solid #e4e7ed;
  border-top-left-radius: 2px;
}
.plain {
  white-space: pre-wrap;
  word-break: break-word;
}
.answer {
  word-break: break-word;
}
.answer :deep(p) {
  margin: 0 0 8px;
}
.answer :deep(pre) {
  background: #f5f7fa;
  padding: 10px;
  border-radius: 6px;
  overflow-x: auto;
  margin: 8px 0;
}
.answer :deep(code) {
  font-family: Consolas, Monaco, monospace;
  font-size: 13px;
}
.answer :deep(ul),
.answer :deep(ol) {
  padding-left: 20px;
  margin: 4px 0 8px;
}
.answer :deep(sup.cite) {
  color: #409eff;
  cursor: pointer;
  font-weight: 600;
  padding: 0 1px;
}
.answer :deep(sup.cite:hover) {
  text-decoration: underline;
}
.typing {
  display: flex;
  gap: 4px;
  padding: 4px 0;
}
.typing span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #909399;
  animation: blink 1.2s infinite both;
}
.typing span:nth-child(2) {
  animation-delay: 0.2s;
}
.typing span:nth-child(3) {
  animation-delay: 0.4s;
}
@keyframes blink {
  0%,
  80%,
  100% {
    opacity: 0.2;
  }
  40% {
    opacity: 1;
  }
}
.citations {
  margin-top: 12px;
  border-top: 1px dashed #e4e7ed;
  padding-top: 10px;
}
.citations-title {
  font-size: 13px;
  color: #909399;
  margin-bottom: 8px;
}
.cite-card {
  padding: 8px 12px;
  border-left: 3px solid #409eff;
  background: #f7f9fc;
  border-radius: 4px;
  margin-bottom: 8px;
}
.cite-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}
.cite-src {
  font-size: 13px;
  color: #606266;
  font-weight: 500;
}
.cite-content {
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  margin: 0;
}
.filter-bar {
  display: flex;
  gap: 8px;
  padding: 12px 16px 0;
}
.input-bar {
  display: flex;
  gap: 8px;
  padding: 16px;
  border-top: 1px solid #e4e7ed;
  align-items: flex-end;
}
.provider-select {
  width: 170px;
  flex-shrink: 0;
}
.question-input {
  flex: 1;
}
.provider-option {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}
.provider-model {
  color: #909399;
  font-size: 12px;
}
</style>
