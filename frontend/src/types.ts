export interface ChatMessage {
  role: 'user' | 'assistant' | 'system' | 'tool'
  content: string
  imageData?: string
  timestamp?: string
  pendingQuestions?: string[]
}

export interface NodeTraceItem {
  node_name: string
  status: string
  reasoning?: string
  timestamp: string
}

export interface ToolCallItem {
  tool_name: string
  inputs: Record<string, unknown>
  outputs: unknown
  duration_ms: number
  success: boolean
}

export interface DiagnosisData {
  condition?: string
  confidence?: number
  reasoning?: string
  differential?: string[]
  recommendations?: string[]
  red_flags?: string[]
}

export interface ReportData {
  markdown: string
  html?: string
}

export interface ChatResponse {
  thread_id: string
  status: string
  pending_questions?: string[]
  diagnosis?: DiagnosisData
  report?: ReportData
  node_trace: NodeTraceItem[]
  tool_calls_log: ToolCallItem[]
}

export interface SSEStatusEvent {
  status: string
  thread_id?: string
  message?: string
  pending_questions?: string[]
  feedback?: string
}

export interface SSENodeTraceEvent {
  node_name: string
  status: string
  reasoning?: string
  timestamp: string
}

export interface SSEToolCallEvent {
  tool_name: string
  inputs: Record<string, unknown>
  outputs: unknown
  duration_ms: number
  success: boolean
}

export interface SSEReportEvent {
  status: string
  markdown: string
  thread_id: string
}

export type SSEEventData =
  | { type: 'status'; data: SSEStatusEvent }
  | { type: 'node_trace'; data: NodeTraceItem }
  | { type: 'tool_call'; data: ToolCallItem }
  | { type: 'report'; data: SSEReportEvent }
  | { type: 'error'; data: { message: string } }
