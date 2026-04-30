interface Props {
  status: string
}

export default function StatusBadge({ status }: Props) {
  const map: Record<string, { text: string; cls: string }> = {
    running: { text: '运行中', cls: 'bg-yellow-100 text-yellow-800 border-yellow-200' },
    success: { text: '成功', cls: 'bg-green-100 text-green-800 border-green-200' },
    error: { text: '失败', cls: 'bg-red-100 text-red-800 border-red-200' },
    processing: { text: '处理中', cls: 'bg-blue-100 text-blue-800 border-blue-200' },
    awaiting_input: { text: '等待输入', cls: 'bg-purple-100 text-purple-800 border-purple-200' },
    completed: { text: '已完成', cls: 'bg-green-100 text-green-800 border-green-200' },
    compliance_failed: { text: '合规未通过', cls: 'bg-orange-100 text-orange-800 border-orange-200' },
  }

  const { text, cls } = map[status] || { text: status, cls: 'bg-gray-100 text-gray-800 border-gray-200' }

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
      {text}
    </span>
  )
}
