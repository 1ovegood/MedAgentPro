import { useState, useCallback, useEffect, useRef } from 'react'
import ChatPanel from './components/ChatPanel'
import AgentTrace from './components/AgentTrace'
import ReportPanel from './components/ReportPanel'
import { useSSE } from './hooks/useSSE'
import type { ChatMessage, NodeTraceItem, ReportData, SSEEventData, ToolCallItem } from './types'

const API_BASE = '/api'

export default function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [threadId, setThreadId] = useState<string | undefined>()
  const [traces, setTraces] = useState<NodeTraceItem[]>([])
  const [toolCalls, setToolCalls] = useState<ToolCallItem[]>([])
  const [status, setStatus] = useState<string>('idle')
  const [report, setReport] = useState<ReportData>()
  const [pendingQuestions, setPendingQuestions] = useState<string[] | undefined>()
  const [loading, setLoading] = useState(false)

  const { events, connect, clear: clearSSE } = useSSE()
  const processedIdxRef = useRef(0)

  // 处理 SSE 事件（只处理新增，避免重复）
  useEffect(() => {
    const newEvents: SSEEventData[] = []
    for (let i = processedIdxRef.current; i < events.length; i++) {
      newEvents.push(events[i])
    }
    if (newEvents.length === 0) return
    processedIdxRef.current = events.length

    newEvents.forEach((evt) => {
      switch (evt.type) {
        case 'status':
          setStatus(evt.data.status)
          if ('pending_questions' in evt.data && evt.data.pending_questions) {
            const qs = evt.data.pending_questions as string[]
            setPendingQuestions(qs)
            setMessages((prev) => [
              ...prev,
              { role: 'assistant', content: `需要补充信息：\n${qs.join('\n')}` },
            ])
          }
          if (evt.data.status === 'completed') {
            setLoading(false)
          }
          if (evt.data.status === 'error') {
            setLoading(false)
          }
          break
        case 'node_trace':
          setTraces((prev) => [...prev, evt.data])
          break
        case 'tool_call':
          setToolCalls((prev) => [...prev, evt.data])
          break
        case 'report':
          setReport({ markdown: evt.data.markdown })
          setStatus('completed')
          setLoading(false)
          break
        case 'error':
          setLoading(false)
          setStatus('error')
          break
      }
    })
  }, [events])

  const startStream = useCallback(
    (message: string, imageData?: string, tid?: string) => {
      clearSSE()
      setLoading(true)
      setStatus('processing')
      setPendingQuestions(undefined)

      const params = new URLSearchParams()
      params.set('message', message)
      if (imageData) params.set('image_data', imageData)
      if (tid) params.set('thread_id', tid)

      const url = `${API_BASE}/chat/stream?${params.toString()}`
      connect(url)
    },
    [clearSSE, connect]
  )

  const handleSend = useCallback(
    async (text: string, image?: string) => {
      setMessages((prev) => [
        ...prev,
        { role: 'user', content: text, imageData: image },
      ])
      startStream(text, image, threadId)
    },
    [startStream, threadId]
  )

  const handleAnswerQuestions = useCallback(
    async (answers: string) => {
      if (!threadId) return
      setMessages((prev) => [
        ...prev,
        { role: 'user', content: answers },
      ])
      setPendingQuestions(undefined)
      setLoading(true)
      setStatus('processing')
      clearSSE()

      const params = new URLSearchParams()
      params.set('thread_id', threadId)
      params.set('answers', answers)
      const url = `${API_BASE}/chat/resume/stream?${params.toString()}`
      connect(url)
    },
    [threadId, clearSSE, connect]
  )

  // 当收到 status event 时提取 thread_id
  useEffect(() => {
    for (let i = events.length - 1; i >= 0; i--) {
      const e = events[i]
      if (e.type === 'status' && e.data.thread_id) {
        setThreadId(e.data.thread_id)
        break
      }
    }
  }, [events])

  const isBusy = loading || status === 'processing' || status === 'awaiting_input'

  return (
    <div className="h-screen w-screen flex flex-col bg-gray-50">
      {/* Top bar */}
      <div className="h-14 bg-white border-b border-gray-200 flex items-center px-4 justify-between flex-shrink-0">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-primary-600 flex items-center justify-center text-white font-bold text-sm">
            M
          </div>
          <div>
            <div className="text-sm font-bold text-gray-900">MedAgentPro</div>
            <div className="text-[10px] text-gray-500">多智能体皮肤并发症问诊系统</div>
          </div>
        </div>
        <div className="flex items-center gap-3 text-xs text-gray-500">
          <div className="flex items-center gap-1">
            <span className={`w-2 h-2 rounded-full ${status === 'processing' ? 'bg-primary-500 animate-pulse' : status === 'completed' ? 'bg-success' : 'bg-gray-300'}`} />
            {status === 'idle' ? '就绪' : status === 'processing' ? '诊断中...' : status === 'awaiting_input' ? '等待回答' : status === 'completed' ? '已完成' : status}
          </div>
          {threadId && (
            <div className="text-gray-400">ID: {threadId.slice(0, 8)}</div>
          )}
        </div>
      </div>

      {/* Main */}
      <div className="flex-1 flex overflow-hidden">
        <div className="w-1/3 min-w-[320px] max-w-[420px]">
          <ChatPanel
            messages={messages}
            onSend={handleSend}
            onAnswerQuestions={handleAnswerQuestions}
            pendingQuestions={pendingQuestions}
            loading={loading}
            disabled={isBusy && !pendingQuestions}
          />
        </div>
        <div className="w-1/3 min-w-[320px]">
          <AgentTrace traces={traces} toolCalls={toolCalls} currentStatus={status} />
        </div>
        <div className="w-1/3 min-w-[320px]">
          <ReportPanel report={report} threadId={threadId} />
        </div>
      </div>
    </div>
  )
}
