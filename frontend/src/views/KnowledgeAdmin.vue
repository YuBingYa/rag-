<template>
  <el-container class="chat-page">
    <el-header class="header">
      <div class="logo">📁 知识库管理（管理员）</div>
      <el-button link type="primary" @click="$router.push('/chat')">返回问答</el-button>
    </el-header>

    <el-main class="main">
      <div class="toolbar">
        <el-select
          v-model="courseName"
          filterable
          allow-create
          default-first-option
          clearable
          placeholder="选择或输入课程（可选）"
          style="width: 210px"
        >
          <el-option v-for="c in courses" :key="c" :label="c" :value="c" />
        </el-select>
        <el-select v-model="docType" placeholder="文档类型" style="width: 130px">
          <el-option v-for="t in docTypes" :key="t" :label="t" :value="t" />
        </el-select>
        <el-upload
          :show-file-list="false"
          :http-request="doUpload"
          accept=".pdf,.docx,.md,.txt"
        >
          <el-button type="primary" :icon="Upload">上传文档</el-button>
        </el-upload>
        <span class="tip">支持 PDF / Word / Markdown / 文本，上传后自动解析并向量化</span>
        <el-button :icon="Refresh" style="margin-left: auto" @click="load">刷新</el-button>
      </div>

      <el-table :data="docs" v-loading="loading" border>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="filename" label="文件名" min-width="200" show-overflow-tooltip />
        <el-table-column prop="course_name" label="课程" width="140" show-overflow-tooltip>
          <template #default="{ row }">{{ row.course_name || '-' }}</template>
        </el-table-column>
        <el-table-column prop="doc_type" label="类型" width="110">
          <template #default="{ row }">{{ row.doc_type || '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="chunk_count" label="分块数" width="90" />
        <el-table-column prop="created_at" label="上传时间" width="180">
          <template #default="{ row }">{{ fmt(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" :disabled="row.status !== 'ready'" @click="showChunks(row)">
              分块预览
            </el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-main>

    <el-dialog v-model="chunkVisible" title="分块预览" width="720px" top="6vh">
      <div v-if="chunks.length" class="chunks">
        <div v-for="c in chunks" :key="c.id" class="chunk-item">
          <div class="chunk-head">
            <el-tag size="small" type="info">#{{ c.chunk_index }}</el-tag>
            <span v-if="c.page != null" class="page">第 {{ c.page }} 页</span>
          </div>
          <p class="chunk-content">{{ c.content }}</p>
        </div>
      </div>
      <el-empty v-else description="暂无分块（可能仍在解析中）" />
    </el-dialog>
  </el-container>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Upload } from '@element-plus/icons-vue'
import { courseApi, documentApi } from '../api'

const docs = ref([])
const loading = ref(false)
const chunks = ref([])
const chunkVisible = ref(false)
const courseName = ref('')
const docType = ref('课件')
const courses = ref([])
const docTypes = ['课件', '实验指导', '往年试卷', '个人笔记']
let timer = null

onMounted(() => {
  load()
  loadCourses()
  // 有解析中的文档时轮询刷新状态
  timer = setInterval(() => {
    if (docs.value.some((d) => d.status === 'processing')) load()
  }, 3000)
})
onBeforeUnmount(() => clearInterval(timer))

async function load() {
  loading.value = true
  try {
    docs.value = await documentApi.list()
  } finally {
    loading.value = false
  }
}

async function loadCourses() {
  try {
    courses.value = await courseApi.list()
  } catch (e) {
    /* 错误已由拦截器提示 */
  }
}

async function doUpload({ file }) {
  try {
    await documentApi.upload(file, courseName.value, docType.value)
    ElMessage.success('已上传，正在解析…')
    courseName.value = ''
    load()
    loadCourses()
  } catch (e) {
    /* 错误已由拦截器提示 */
  }
}

function statusType(s) {
  return { ready: 'success', processing: 'warning', failed: 'danger' }[s] || 'info'
}
function statusText(s) {
  return { ready: '就绪', processing: '解析中', failed: '失败' }[s] || s
}
function fmt(t) {
  return t ? new Date(t).toLocaleString() : '-'
}

async function showChunks(row) {
  chunks.value = await documentApi.chunks(row.id)
  chunkVisible.value = true
}

async function remove(row) {
  await ElMessageBox.confirm(`确认删除「${row.filename}」及其全部分块？`, '删除确认', {
    type: 'warning',
  })
  await documentApi.remove(row.id)
  ElMessage.success('已删除')
  load()
}
</script>

<style scoped>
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
.main {
  background: transparent;
}
.toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}
.tip {
  color: #909399;
  font-size: 13px;
}
.chunks {
  max-height: 60vh;
  overflow-y: auto;
}
.chunk-item {
  padding: 12px;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  margin-bottom: 10px;
}
.chunk-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.page {
  color: #909399;
  font-size: 12px;
}
.chunk-content {
  color: #303133;
  font-size: 14px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
