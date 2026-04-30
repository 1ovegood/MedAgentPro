import axios from 'axios'

const API_BASE = '/api'

export async function sendChat(message: string, imageData?: string, threadId?: string) {
  const res = await axios.post(`${API_BASE}/chat`, {
    message,
    image_data: imageData,
    thread_id: threadId,
  })
  return res.data
}

export async function resumeChat(threadId: string, answers: string) {
  const res = await axios.post(`${API_BASE}/chat/resume`, {
    thread_id: threadId,
    answers,
  })
  return res.data
}

export function downloadReportUrl(threadId: string, format: string) {
  return `${API_BASE}/report/download?thread_id=${threadId}&format=${format}`
}
