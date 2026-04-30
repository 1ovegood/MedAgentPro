import { useRef, useEffect } from 'react'
import { Activity, Brain, ShieldCheck, FileText, Stethoscope } from 'lucide-react'
import type { NodeTraceItem, ToolCallItem } from '../types'
import StatusBadge from './StatusBadge'
import ToolCallCard from './ToolCallCard'

interface Props {
  traces: NodeTraceItem[]
  toolCalls: ToolCallItem[]
  currentStatus: string
}

const NODE_META: Record<string, { icon: React.ReactNode; label: string; color: string }> = {
  input_rewrite: { icon: <Activity size={16} />, label: '输入改写', color: 'bg-blue-500' },
  attending_physician: { icon: <Stethoscope size={16} />, label: '主治医生', color: 'bg-primary-600' },
  compliance_review: { icon: <ShieldCheck size={16} />, label: '合规审查', color: 'bg-warning' },
  report_generation: { icon: <FileText size={16} />, label: '报告生成', color: 'bg-success' },
}

export default function AgentTrace({ traces, toolCalls, currentStatus }: Props) {
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [traces, toolCalls])

  const nodeToolMap = new Map<string, ToolCallItem[]>()
  // 简单按时间顺序分配：每个 node_trace 后紧跟的 tool_calls 归为该节点
  let currentNodeIdx = -1
  toolCalls.forEach((tc) => {
    // 这里简化处理：将 tool call 与最近的 trace 关联
    // 实际可以 backend 传更精确的关联信息
    const idx = Math.max(0, currentNodeIdx)
    const arr = nodeToolMap.get(String(idx)) || []
    arr.push(tc)
    nodeToolMap.set(String(idx), arr)
  })

  return (
    <div className="h-full flex flex-col bg-gray-50 border-r border-gray-200">
      <div className="px-4 py-3 border-b border-gray-200 bg-white flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-semibold text-gray-800">
          <Brain size={18} className="text-primary-600" />
          执行追踪
        </div>
        <StatusBadge status={currentStatus} />
      </div>

      <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4 scrollbar-thin">
        {traces.length === 0 && (
          <div className="text-center text-gray-400 text-sm mt-20">
            <Activity size={32} className="mx-auto mb-2 opacity-50" />
            等待问诊开始...
          </div>
        )}

        {traces.map((trace, idx) => {
          const meta = NODE_META[trace.node_name] || {
            icon: <Activity size={16} />,
            label: trace.node_name,
            color: 'bg-gray-500',
          }
          const tools = nodeToolMap.get(String(idx)) || []

          return (
            <div key={`${trace.node_name}-${idx}`} className="relative pl-6">
              {/* 时间线 */}
              {idx < traces.length - 1 && (
                <div className="absolute left-[11px] top-7 bottom-[-16px] w-0.5 bg-gray-200" />
              )}

              {/* 节点圆点 */}
              <div className={`absolute left-0 top-1 w-6 h-6 rounded-full ${meta.color} flex items-center justify-center text-white shadow-sm`}>
                {meta.icon}
              </div>

              {/* 卡片 */}
              <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-3">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm font-semibold text-gray-800">{meta.label}</span>
                  <StatusBadge status={trace.status} />
                </div>

                {trace.reasoning && (
                  <div className="mt-2 text-xs text-gray-600 bg-gray-50 rounded-lg p-2 leading-relaxed whitespace-pre-wrap">
                    {trace.reasoning.length > 300
                      ? trace.reasoning.slice(0, 300) + '...'
                      : trace.reasoning}
                  </div>
                )}

                {tools.length > 0 && (
                  <div className="mt-2">
                    <div className="text-xs text-gray-500 font-medium mb-1">工具调用 ({tools.length})</div>
                    {tools.map((tc, tidx) => (
                      <ToolCallCard key={tidx} tool={tc} />
                    ))}
                  </div>
                )}

                <div className="mt-2 text-[10px] text-gray-400">
                  {new Date(trace.timestamp).toLocaleTimeString()}
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
