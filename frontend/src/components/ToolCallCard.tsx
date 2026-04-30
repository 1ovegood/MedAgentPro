import { useState } from 'react'
import { ChevronDown, ChevronUp, Wrench, CheckCircle, XCircle } from 'lucide-react'
import type { ToolCallItem } from '../types'

interface Props {
  tool: ToolCallItem
}

export default function ToolCallCard({ tool }: Props) {
  const [open, setOpen] = useState(false)

  return (
    <div className="mt-2 rounded-lg border border-gray-200 bg-white overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between px-3 py-2 text-sm hover:bg-gray-50 transition-colors"
      >
        <div className="flex items-center gap-2">
          <Wrench size={14} className="text-primary-600" />
          <span className="font-medium text-gray-700">{tool.tool_name}</span>
          {tool.success ? (
            <CheckCircle size={14} className="text-success" />
          ) : (
            <XCircle size={14} className="text-danger" />
          )}
        </div>
        <div className="flex items-center gap-2 text-xs text-gray-500">
          <span>{tool.duration_ms.toFixed(0)}ms</span>
          {open ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </div>
      </button>
      {open && (
        <div className="px-3 pb-3 text-xs space-y-2 bg-gray-50">
          <div>
            <div className="text-gray-500 mb-1 font-medium">输入</div>
            <pre className="bg-white border border-gray-200 rounded p-2 overflow-x-auto text-gray-700">
              {JSON.stringify(tool.inputs, null, 2)}
            </pre>
          </div>
          <div>
            <div className="text-gray-500 mb-1 font-medium">输出</div>
            <pre className="bg-white border border-gray-200 rounded p-2 overflow-x-auto text-gray-700">
              {typeof tool.outputs === 'string' ? tool.outputs : JSON.stringify(tool.outputs, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  )
}
