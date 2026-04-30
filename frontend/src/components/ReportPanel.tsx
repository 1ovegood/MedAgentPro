import { useMemo } from 'react'
import { Download, FileText, Eye } from 'lucide-react'
import { marked } from 'marked'
import type { ReportData } from '../types'
import { downloadReportUrl } from '../api'

interface Props {
  report?: ReportData
  threadId?: string
}

export default function ReportPanel({ report, threadId }: Props) {
  const html = useMemo(() => {
    if (!report?.markdown) return ''
    return marked.parse(report.markdown, { async: false }) as string
  }, [report?.markdown])

  if (!report) {
    return (
      <div className="h-full flex flex-col bg-white">
        <div className="px-4 py-3 border-b border-gray-200 flex items-center gap-2 text-sm font-semibold text-gray-800">
          <Eye size={18} className="text-primary-600" />
          报告预览
        </div>
        <div className="flex-1 flex items-center justify-center text-gray-400 text-sm">
          <div className="text-center">
            <FileText size={40} className="mx-auto mb-2 opacity-40" />
            诊断完成后将在此显示报告
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full flex flex-col bg-white">
      <div className="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-semibold text-gray-800">
          <Eye size={18} className="text-primary-600" />
          报告预览
        </div>
        {threadId && (
          <div className="flex items-center gap-1">
            {(['markdown', 'json', 'html'] as const).map((fmt) => (
              <a
                key={fmt}
                href={downloadReportUrl(threadId, fmt)}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-1 px-2 py-1 text-xs rounded-md bg-gray-100 text-gray-700 hover:bg-primary-50 hover:text-primary-700 transition-colors"
                title={`下载 ${fmt.toUpperCase()}`}
              >
                <Download size={12} />
                {fmt.toUpperCase()}
              </a>
            ))}
          </div>
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-6 scrollbar-thin">
        <div
          className="prose prose-sm max-w-none prose-headings:text-gray-800 prose-p:text-gray-700 prose-blockquote:border-l-primary-500 prose-blockquote:bg-primary-50 prose-blockquote:py-2 prose-blockquote:px-4 prose-blockquote:rounded-r-lg"
          dangerouslySetInnerHTML={{ __html: html }}
        />
      </div>
    </div>
  )
}
