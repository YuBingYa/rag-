<template>
  <el-container class="chat-page">
    <el-header class="header">
      <div class="logo">📚 课程知识库 · 期末复习</div>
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
        <el-button type="primary" class="new-session" @click="newSession">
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
          <div v-if="!chat.sessions.length" class="session-empty">
            🌱 还没有会话，点上面「新建会话」开始吧
          </div>
        </div>

        <div class="files-section">
          <div class="files-header">📁 我的资料</div>
          <div v-if="!myDocs.length" class="files-empty">上传的资料会显示在这里</div>
          <template v-else>
            <div v-for="group in docGroups" :key="group.type" class="file-group">
              <div class="file-group-title">{{ group.type }}</div>
              <div v-for="d in group.docs" :key="d.id" class="file-item">
                <div class="file-info">
                  <div class="file-name" :title="d.filename">{{ d.filename }}</div>
                  <div class="file-meta">
                    <span v-if="d.course_name" class="file-course">{{ d.course_name }}</span>
                    <span class="file-status" :class="d.status">{{ statusText(d.status) }}</span>
                  </div>
                </div>
                <el-icon class="file-del" title="删除" @click="removeDoc(d)"><Delete /></el-icon>
              </div>
            </div>
          </template>
        </div>
      </el-aside>

      <el-main class="main">
        <div class="messages" ref="messagesEl">
          <!-- 欢迎语 -->
          <div v-if="!chat.messages.length" class="welcome">
            <div class="welcome-icon">📖</div>
            <div class="welcome-title">期末复习，从这里开始</div>
            <div class="welcome-sub">选好课程和复习模式，把想问的知识点丢进来吧～</div>
            <div class="welcome-chips">
              <span
                v-for="q in exampleQuestions"
                :key="q"
                class="chip"
                @click="fillQuestion(q)"
              >
                {{ q }}
              </span>
            </div>
          </div>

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

                <div class="bubble-foot" v-if="m.role === 'assistant' && m.content">
                  <span
                    class="copy-btn"
                    :class="{ copying: copyState[m.id] }"
                    @click="copyMessage(m)"
                  >
                    <el-icon><CopyDocument /></el-icon>
                    {{ copyState[m.id] ? '已复制' : '复制' }}
                  </span>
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
                      <el-tag size="small" class="cite-tag">[{{ c.index }}]</el-tag>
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
          <el-select
            v-model="courseFilter"
            placeholder="全部课程"
            clearable
            filterable
            class="filter-select course-select"
            @change="onCourseFilterChange"
          >
            <template #prefix>
              <el-icon class="select-icon"><Reading /></el-icon>
            </template>
            <el-option label="全部课程" value="" />
            <el-option v-for="c in courses" :key="c" :label="c" :value="c" />
            <el-option label="＋ 添加课程" value="__add__" />
          </el-select>
          <el-select v-model="reviewMode" class="filter-select mode-select">
            <template #prefix>
              <el-icon class="select-icon"><EditPen /></el-icon>
            </template>
            <el-option v-for="m in reviewModes" :key="m.value" :label="m.label" :value="m.value" />
          </el-select>
          <el-button class="upload-btn" :icon="Upload" @click="openUpload">上传资料</el-button>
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
            placeholder="输入知识点或问题，Enter 发送，Shift+Enter 换行"
            type="textarea"
            :rows="1"
            :autosize="{ minRows: 1, maxRows: 5 }"
            @keydown.enter.exact.prevent="send"
          />
          <el-button
            type="primary"
            class="send-btn"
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

    <!-- 上传复习资料 -->
    <el-dialog v-model="uploadVisible" title="上传复习资料" width="480px">
      <el-select
        v-model="uploadCourseName"
        filterable
        allow-create
        default-first-option
        placeholder="选择或输入课程名"
        style="width: 100%; margin-bottom: 12px"
      >
        <el-option v-for="c in courses" :key="c" :label="c" :value="c" />
      </el-select>
      <el-select v-model="uploadDocType" style="width: 100%; margin-bottom: 12px">
        <el-option v-for="t in docTypes" :key="t" :label="t" :value="t" />
      </el-select>
      <el-upload
        ref="uploadRef"
        drag
        :auto-upload="false"
        :limit="1"
        :on-change="onFileChange"
        :on-remove="() => (uploadFile = null)"
        accept=".pdf,.docx,.md,.txt"
      >
        <el-icon class="upload-icon"><UploadFilled /></el-icon>
        <div class="el-upload__text">把文件拖到这里，或<em>点击选择</em></div>
        <template #tip>
          <div class="el-upload__tip">支持 PDF / Word / Markdown / 文本，上传后自动解析入库</div>
        </template>
      </el-upload>
      <div v-if="uploading" class="upload-progress">
        <el-progress :percentage="uploadProgress" :stroke-width="8" />
        <div class="upload-progress-text">正在上传… {{ uploadProgress }}%</div>
      </div>
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="doUpload">上传并解析</el-button>
      </template>
    </el-dialog>
  </el-container>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowDown,
  Plus,
  Promotion,
  EditPen,
  Delete,
  Reading,
  Upload,
  UploadFilled,
  CopyDocument,
} from '@element-plus/icons-vue'
import { marked } from 'marked'
import { useAuthStore } from '../stores/auth'
import { useLlmStore } from '../stores/llm'
import { useChatStore } from '../stores/chat'
import { courseApi, documentApi, streamChat } from '../api'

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
const copyState = reactive({})
const myDocs = ref([])
const uploadProgress = ref(0)
const uploadRef = ref(null)
let filePollTimer = null

const reviewModes = [
  { label: '普通问答', value: 'default' },
  { label: '考点总结', value: 'summary' },
  { label: '背诵简答', value: 'recite' },
  { label: '生成考题', value: 'quiz' },
]
const docTypes = ['课件', '实验指导', '往年试卷', '个人笔记']
const exampleQuestions = ['这门课的重点是什么？', '把这一章整理成考点', '帮我出几道简答题']

// 上传弹窗
const uploadVisible = ref(false)
const uploadFile = ref(null)
const uploadCourseName = ref('')
const uploadDocType = ref('课件')
const uploading = ref(false)

onMounted(async () => {
  await auth.fetchMe()
  await llm.fetchProviders()
  await chat.loadSessions()
  loadCourses()
  loadMyDocs()
  if (chat.sessions.length) await chat.openSession(chat.sessions[0].id)
  filePollTimer = setInterval(() => {
    if (myDocs.value.some((d) => d.status === 'processing')) loadMyDocs()
  }, 3000)
})
onBeforeUnmount(() => clearInterval(filePollTimer))

async function loadCourses() {
  try {
    courses.value = await courseApi.list()
  } catch (e) {
    /* ignore */
  }
}

async function onCourseFilterChange(val) {
  if (val !== '__add__') return
  courseFilter.value = ''
  try {
    const { value } = await ElMessageBox.prompt('输入要添加的课程名', '添加课程', {
      inputValidator: (v) => (v && v.trim() ? true : '课程名不能为空'),
    })
    const name = value.trim()
    if (!courses.value.includes(name)) courses.value.push(name)
    courseFilter.value = name
  } catch (e) {
    /* 取消 */
  }
}

async function loadMyDocs() {
  try {
    myDocs.value = await documentApi.mine()
  } catch (e) {
    /* ignore */
  }
}

const docGroups = computed(() => {
  const map = {}
  for (const d of myDocs.value) {
    const key = d.doc_type || '未分类'
    ;(map[key] = map[key] || []).push(d)
  }
  const ordered = []
  for (const t of [...docTypes, '未分类']) {
    if (map[t]) ordered.push({ type: t, docs: map[t] })
  }
  for (const [t, docs] of Object.entries(map)) {
    if (!docTypes.includes(t) && t !== '未分类') ordered.push({ type: t, docs })
  }
  return ordered
})

function statusText(s) {
  return { ready: '就绪', processing: '解析中', failed: '失败' }[s] || s
}

async function removeDoc(d) {
  try {
    await ElMessageBox.confirm(`删除「${d.filename}」及其全部知识片段？`, '删除确认', {
      type: 'warning',
    })
    await documentApi.remove(d.id)
    ElMessage.success('已删除')
    await loadMyDocs()
    await loadCourses()
  } catch (e) {
    /* 取消或错误 */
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

function fillQuestion(q) {
  question.value = q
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

async function copyMessage(m) {
  try {
    await navigator.clipboard.writeText(m.content)
  } catch (e) {
    const ta = document.createElement('textarea')
    ta.value = m.content
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
  }
  copyState[m.id] = true
  ElMessage.success('已复制')
  setTimeout(() => (copyState[m.id] = false), 1500)
}

function scrollBottom() {
  nextTick(() => {
    if (messagesEl.value) messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  })
}

function openUpload() {
  uploadCourseName.value = courseFilter.value || ''
  uploadFile.value = null
  uploadRef.value?.clearFiles()
  uploadVisible.value = true
}

function onFileChange(file) {
  uploadFile.value = file.raw
}

async function doUpload() {
  if (!uploadFile.value) return ElMessage.warning('请先选择文件')
  uploading.value = true
  uploadProgress.value = 0
  try {
    await documentApi.upload(
      uploadFile.value,
      uploadCourseName.value,
      uploadDocType.value,
      (p) => (uploadProgress.value = p),
    )
    uploadProgress.value = 100
    ElMessage.success('上传成功，正在解析入库…')
    uploadRef.value?.clearFiles()
    uploadFile.value = null
    uploadVisible.value = false
    if (uploadCourseName.value) courseFilter.value = uploadCourseName.value
    await loadCourses()
    await loadMyDocs()
  } catch (e) {
    /* 错误已由拦截器提示 */
  } finally {
    uploading.value = false
  }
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
/* ===== 整体配色：浅蓝 + 浅橙，柔和清新 ===== */
.chat-page {
  height: 100vh;
  background: linear-gradient(180deg, #eef5fe 0%, #fff8f1 100%);
}
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: linear-gradient(90deg, #f2f8ff 0%, #fff6ec 100%);
  border-bottom: 1px solid #e6eef8;
}
.logo {
  font-size: 18px;
  font-weight: 700;
  color: #4a6fa5;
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
  color: #5b6b83;
}
.body {
  height: calc(100vh - 60px);
}
.sidebar {
  background: #f6faff;
  border-right: 1px solid #e6eef8;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.new-session {
  background: linear-gradient(135deg, #7fb5f5, #5b9bec);
  border: none;
}
.new-session:hover {
  opacity: 0.92;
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
  border-radius: 10px;
  cursor: pointer;
  margin-bottom: 4px;
  color: #3d4c63;
  transition: background 0.2s ease;
}
.session-item:hover {
  background: #e9f2ff;
}
.session-item.active {
  background: linear-gradient(135deg, #e3efff, #dcecff);
  color: #4a8ce0;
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
  color: #9aa7b8;
  transition: color 0.2s ease;
}
.act:hover {
  color: #5b9bec;
}
.session-empty {
  color: #aab5c4;
  font-size: 13px;
  text-align: center;
  margin-top: 24px;
  line-height: 1.6;
}
.files-section {
  border-top: 1px solid #e6eef8;
  padding-top: 12px;
  max-height: 40%;
  overflow-y: auto;
}
.files-header {
  font-size: 13px;
  font-weight: 600;
  color: #7a8ca6;
  margin-bottom: 8px;
}
.files-empty {
  color: #b8c3d1;
  font-size: 12px;
  padding: 6px 0;
}
.file-group-title {
  font-size: 12px;
  color: #9aa7b8;
  margin: 8px 0 4px;
}
.file-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 8px;
  border-radius: 8px;
  transition: background 0.2s ease;
}
.file-item:hover {
  background: #eef4ff;
}
.file-info {
  flex: 1;
  min-width: 0;
}
.file-name {
  font-size: 13px;
  color: #3d4c63;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.file-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 2px;
}
.file-course {
  font-size: 11px;
  color: #5b9bec;
  background: #eaf3ff;
  padding: 0 6px;
  border-radius: 8px;
}
.file-status {
  font-size: 11px;
  color: #9aa7b8;
}
.file-status.processing {
  color: #e6a23c;
}
.file-status.ready {
  color: #67c23a;
}
.file-status.failed {
  color: #f56c6c;
}
.file-del {
  cursor: pointer;
  color: #c0cad7;
  flex-shrink: 0;
  transition: color 0.2s ease;
}
.file-del:hover {
  color: #f56c6c;
}
.main {
  display: flex;
  flex-direction: column;
  background: transparent;
  padding: 0;
}
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 28px 32px;
}
/* ===== 欢迎语 ===== */
.welcome {
  text-align: center;
  margin-top: 12vh;
}
.welcome-icon {
  font-size: 44px;
}
.welcome-title {
  font-size: 22px;
  font-weight: 700;
  color: #4a6fa5;
  margin: 10px 0 6px;
}
.welcome-sub {
  font-size: 14px;
  color: #8a97a8;
  margin-bottom: 20px;
}
.welcome-chips {
  display: flex;
  gap: 10px;
  justify-content: center;
  flex-wrap: wrap;
}
.chip {
  padding: 8px 16px;
  border-radius: 20px;
  background: #fff;
  border: 1px solid #dce9fb;
  color: #5b9bec;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s ease;
}
.chip:hover {
  background: #eef5ff;
  border-color: #bcd6f7;
  transform: translateY(-1px);
}
/* ===== 消息气泡 ===== */
.msg-row {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
  animation: fadeIn 0.25s ease;
}
@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(4px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}
.msg-row.user {
  flex-direction: row-reverse;
}
.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  color: #fff;
  flex-shrink: 0;
  font-weight: 600;
}
.msg-row.user .avatar {
  background: linear-gradient(135deg, #7fb5f5, #5b9bec);
}
.msg-row.assistant .avatar {
  background: linear-gradient(135deg, #ffc184, #ffa94d);
}
.bubble {
  max-width: 72%;
  padding: 12px 16px;
  border-radius: 16px;
  font-size: 14px;
  line-height: 1.7;
}
.msg-row.user .bubble {
  background: linear-gradient(135deg, #6fa9f0, #4a8ce0);
  color: #fff;
  border-top-right-radius: 4px;
}
.msg-row.assistant .bubble {
  background: #fff;
  color: #3d4c63;
  border: 1px solid #e6eef8;
  border-top-left-radius: 4px;
  box-shadow: 0 1px 4px rgba(90, 130, 190, 0.08);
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
  background: #f4f7fb;
  padding: 10px;
  border-radius: 8px;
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
  color: #5b9bec;
  cursor: pointer;
  font-weight: 600;
  padding: 0 1px;
}
.answer :deep(sup.cite:hover) {
  text-decoration: underline;
}
.bubble-foot {
  display: flex;
  justify-content: flex-end;
  margin-top: 6px;
}
.copy-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #aab5c4;
  cursor: pointer;
  transition: color 0.2s ease;
}
.copy-btn:hover {
  color: #5b9bec;
}
.copy-btn.copying {
  color: #67c23a;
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
  background: #b7c6d9;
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
    opacity: 0.25;
  }
  40% {
    opacity: 1;
  }
}
/* ===== 引用卡片：柔和底色 + 轻圆角，无厚重阴影 ===== */
.citations {
  margin-top: 12px;
  border-top: 1px dashed #e6eef8;
  padding-top: 10px;
}
.citations-title {
  font-size: 13px;
  color: #aab5c4;
  margin-bottom: 8px;
}
.cite-card {
  padding: 10px 14px;
  border-left: 3px solid #ffa94d;
  background: #fff7ee;
  border-radius: 10px;
  margin-bottom: 8px;
}
.cite-card:nth-child(even) {
  border-left-color: #5b9bec;
  background: #f2f7ff;
}
.cite-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}
.cite-tag {
  background: #ffe3c4;
  color: #d97b1e;
  border: none;
}
.cite-src {
  font-size: 13px;
  color: #5b6b83;
  font-weight: 500;
}
.cite-content {
  font-size: 13px;
  color: #6b7a8f;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  margin: 0;
}
/* ===== 过滤栏 + 输入栏 ===== */
.filter-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px 0;
}
.filter-select {
  width: 180px;
}
.mode-select {
  width: 140px;
}
.select-icon {
  color: #ffa94d;
}
.upload-btn {
  background: #fff;
  border: 1px solid #dce9fb;
  color: #5b9bec;
}
.upload-btn:hover {
  background: #eef5ff;
  border-color: #bcd6f7;
}
.input-bar {
  display: flex;
  gap: 8px;
  padding: 16px;
  align-items: flex-end;
}
.provider-select {
  width: 170px;
  flex-shrink: 0;
}
.question-input {
  flex: 1;
}
.send-btn {
  background: linear-gradient(135deg, #7fb5f5, #5b9bec);
  border: none;
}
.send-btn:hover {
  opacity: 0.92;
}
.provider-option {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}
.provider-model {
  color: #aab5c4;
  font-size: 12px;
}
.upload-icon {
  font-size: 42px;
  color: #c3d6f0;
}
.upload-progress {
  margin-top: 12px;
}
.upload-progress-text {
  font-size: 12px;
  color: #8a97a8;
  text-align: center;
  margin-top: 6px;
}
</style>
