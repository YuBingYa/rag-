import http from './http'

export const authApi = {
  register: (data) => http.post('/auth/register', data),
  login: (data) => http.post('/auth/login', data),
  me: () => http.get('/auth/me'),
  changePassword: (data) => http.post('/auth/change-password', data),
}

export const llmApi = {
  providers: () => http.get('/llm/providers'),
}

export const documentApi = {
  upload: (file, courseName = '', docType = '', onProgress) => {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('course_name', courseName)
    fd.append('doc_type', docType)
    return http.post('/documents', fd, {
      onUploadProgress: (e) => {
        if (onProgress && e.total) onProgress(Math.round((e.loaded / e.total) * 100))
      },
    })
  },
  list: () => http.get('/documents'),
  mine: () => http.get('/documents/mine'),
  chunks: (id) => http.get(`/documents/${id}/chunks`),
  remove: (id) => http.delete(`/documents/${id}`),
}

export const courseApi = {
  list: () => http.get('/courses'),
}

export const conversationApi = {
  list: () => http.get('/conversations'),
  create: (data = {}) => http.post('/conversations', data),
  rename: (id, title) => http.patch(`/conversations/${id}`, { title }),
  remove: (id) => http.delete(`/conversations/${id}`),
  messages: (id) => http.get(`/conversations/${id}/messages`),
}

// SSE 流式问答（axios 不适合读流，用 fetch + ReadableStream 解析）
export async function streamChat(payload, { onToken, onCitations, onDone, onError }) {
  const token = localStorage.getItem('token')
  const res = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
    body: JSON.stringify(payload),
  })

  if (!res.ok) {
    let msg = '请求失败'
    try {
      const j = await res.json()
      msg = j.detail || msg
    } catch (e) {
      /* ignore */
    }
    throw new Error(msg)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buf = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buf += decoder.decode(value, { stream: true })
    let idx
    while ((idx = buf.indexOf('\n\n')) >= 0) {
      const raw = buf.slice(0, idx)
      buf = buf.slice(idx + 2)
      for (const line of raw.split('\n')) {
        if (!line.startsWith('data:')) continue
        let obj
        try {
          obj = JSON.parse(line.slice(5).trim())
        } catch (e) {
          continue
        }
        if (obj.type === 'token') onToken?.(obj.content)
        else if (obj.type === 'citations') onCitations?.(obj.citations)
        else if (obj.type === 'done') onDone?.(obj)
        else if (obj.type === 'error') onError?.(new Error(obj.message))
      }
    }
  }
}
