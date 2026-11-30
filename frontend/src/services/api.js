import axios from 'axios'

const origin = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '')
const apiBase = `${origin}/api`
const api = axios.create({ baseURL: apiBase, timeout: 12000 })

export async function getHealth(signal) {
  const { data } = await api.get('/health', { signal, params: { probe: true } })
  return data
}

export async function getDocuments(signal) {
  const { data } = await api.get('/documents', { signal })
  return data
}

export async function uploadDocument(file, onUploadProgress) {
  const body = new FormData()
  body.append('files', file)
  const { data } = await api.post('/documents/upload', body, { onUploadProgress, timeout: 300000 })
  if (!data?.documents?.length) throw new Error(data?.errors?.[0]?.detail ?? 'The PDF could not be indexed.')
  return data.documents[0]
}

export function deleteDocument(documentId) {
  return api.delete(`/documents/${encodeURIComponent(documentId)}`, { timeout: 30000 })
}

export function documentUrl(documentId, page) {
  const fragment = page ? `#page=${encodeURIComponent(page)}` : ''
  return `${apiBase}/documents/${encodeURIComponent(documentId)}/file${fragment}`
}

export async function askQuestion(question, signal) {
  const { data } = await api.post('/chat', { question }, { signal, timeout: 45000 })
  return data
}

export function errorMessage(error, fallback) {
  if (!axios.isAxiosError(error)) return error instanceof Error ? error.message : fallback
  const data = error.response?.data
  const detail = data?.errors?.[0]?.detail ?? data?.detail
  if (typeof detail === 'string') return detail
  if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
    return 'The request took too long. Please try again.'
  }
  if (!error.response) return 'Could not reach DocuMind. Check that the backend is running.'
  return fallback
}
