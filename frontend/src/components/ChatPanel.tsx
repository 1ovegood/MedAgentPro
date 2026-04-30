import { useState, useRef, useCallback } from 'react'
import { Send, ImagePlus, User, Bot, Loader2, HelpCircle } from 'lucide-react'
import type { ChatMessage } from '../types'

interface Props {
  messages: ChatMessage[]
  onSend: (text: string, image?: string) => void
  onAnswerQuestions: (answers: string) => void
  pendingQuestions?: string[]
  loading: boolean
  disabled: boolean
}

export default function ChatPanel({
  messages,
  onSend,
  onAnswerQuestions,
  pendingQuestions,
  loading,
  disabled,
}: Props) {
  const [input, setInput] = useState('')
  const [image, setImage] = useState<string | undefined>()
  const fileRef = useRef<HTMLInputElement>(null)
  const scrollRef = useRef<HTMLDivElement>(null)

  const handleSend = useCallback(() => {
    if (!input.trim() && !image) return
    onSend(input.trim(), image)
    setInput('')
    setImage(undefined)
  }, [input, image, onSend])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (file.size > 5 * 1024 * 1024) {
      alert('图片大小不能超过 5MB')
      return
    }
    const reader = new FileReader()
    reader.onload = () => {
      setImage(reader.result as string)
    }
    reader.readAsDataURL(file)
  }

  return (
    <div className="h-full flex flex-col bg-white border-r border-gray-200">
      {/* Header */}
      <div className="px-4 py-3 border-b border-gray-200 flex items-center gap-2">
        <div className="w-8 h-8 rounded-lg bg-primary-600 flex items-center justify-center text-white">
          <Bot size={18} />
        </div>
        <div>
          <div className="text-sm font-semibold text-gray-800">MedAgentPro</div>
          <div className="text-[10px] text-gray-500">智能皮肤问诊助手</div>
        </div>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4 scrollbar-thin">
        {messages.length === 0 && (
          <div className="text-center text-gray-400 text-sm mt-20">
            <Bot size={40} className="mx-auto mb-2 opacity-40" />
            请输入症状，开始智能问诊
          </div>
        )}

        {messages.map((msg, idx) => (
          <div key={idx} className={`flex gap-2 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
            <div
              className={`w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0 ${
                msg.role === 'user' ? 'bg-gray-200 text-gray-700' : 'bg-primary-100 text-primary-700'
              }`}
            >
              {msg.role === 'user' ? <User size={14} /> : <Bot size={14} />}
            </div>
            <div
              className={`max-w-[80%] rounded-2xl px-3 py-2 text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-primary-600 text-white rounded-br-none'
                  : 'bg-gray-100 text-gray-800 rounded-bl-none'
              }`}
            >
              {msg.imageData && (
                <img src={msg.imageData} alt="upload" className="max-w-full rounded-lg mb-2 max-h-40 object-cover" />
              )}
              <div className="whitespace-pre-wrap">{msg.content}</div>
            </div>
          </div>
        ))}

        {pendingQuestions && pendingQuestions.length > 0 && (
          <div className="bg-purple-50 border border-purple-200 rounded-xl p-4">
            <div className="flex items-center gap-2 text-purple-800 text-sm font-semibold mb-2">
              <HelpCircle size={16} />
              需要补充以下信息
            </div>
            <ul className="list-decimal list-inside text-sm text-purple-900 space-y-1 mb-3">
              {pendingQuestions.map((q, i) => (
                <li key={i}>{q}</li>
              ))}
            </ul>
            <div className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="请回答上述问题..."
                className="flex-1 px-3 py-2 text-sm border border-purple-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-300 bg-white"
              />
              <button
                onClick={() => {
                  if (!input.trim()) return
                  onAnswerQuestions(input.trim())
                  setInput('')
                }}
                className="px-3 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition-colors"
              >
                <Send size={16} />
              </button>
            </div>
          </div>
        )}

        {loading && !pendingQuestions && (
          <div className="flex items-center gap-2 text-gray-500 text-sm">
            <Loader2 size={16} className="animate-spin" />
            思考中...
          </div>
        )}
      </div>

      {/* Input */}
      {!pendingQuestions && (
        <div className="p-3 border-t border-gray-200">
          {image && (
            <div className="relative inline-block mb-2">
              <img src={image} alt="preview" className="h-16 rounded-lg border border-gray-200" />
              <button
                onClick={() => setImage(undefined)}
                className="absolute -top-1 -right-1 w-5 h-5 bg-gray-800 text-white rounded-full text-[10px] flex items-center justify-center"
              >
                ×
              </button>
            </div>
          )}
          <div className="flex items-center gap-2">
            <button
              onClick={() => fileRef.current?.click()}
              className="p-2 text-gray-500 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors"
              title="上传图片"
            >
              <ImagePlus size={18} />
            </button>
            <input ref={fileRef} type="file" accept="image/*" className="hidden" onChange={handleImageChange} />
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  handleSend()
                }
              }}
              placeholder={disabled ? '请等待当前问诊完成...' : '描述症状，支持上传图片...'}
              disabled={disabled || loading}
              rows={1}
              className="flex-1 px-3 py-2 text-sm border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-300 resize-none bg-white disabled:bg-gray-50"
              style={{ minHeight: 36, maxHeight: 120 }}
            />
            <button
              onClick={handleSend}
              disabled={disabled || loading || (!input.trim() && !image)}
              className="p-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <Send size={18} />
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
