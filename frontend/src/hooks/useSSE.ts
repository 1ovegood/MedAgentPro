import { useCallback, useEffect, useRef, useState } from 'react'
import type { SSEEventData } from '../types'

export function useSSE() {
  const [events, setEvents] = useState<SSEEventData[]>([])
  const [connected, setConnected] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const esRef = useRef<EventSource | null>(null)

  const clear = useCallback(() => {
    setEvents([])
    setError(null)
    setConnected(false)
  }, [])

  const connect = useCallback((url: string) => {
    clear()

    const es = new EventSource(url)
    esRef.current = es

    es.onopen = () => {
      setConnected(true)
      setError(null)
    }

    es.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        const eventType = e.lastEventId || e.type
        setEvents((prev) => [...prev, { type: eventType as any, data }])
      } catch {
        // ignore parse error
      }
    }

    es.addEventListener('status', (e: MessageEvent) => {
      const data = JSON.parse(e.data)
      setEvents((prev) => [...prev, { type: 'status', data }])
    })

    es.addEventListener('node_trace', (e: MessageEvent) => {
      const data = JSON.parse(e.data)
      setEvents((prev) => [...prev, { type: 'node_trace', data }])
    })

    es.addEventListener('tool_call', (e: MessageEvent) => {
      const data = JSON.parse(e.data)
      setEvents((prev) => [...prev, { type: 'tool_call', data }])
    })

    es.addEventListener('report', (e: MessageEvent) => {
      const data = JSON.parse(e.data)
      setEvents((prev) => [...prev, { type: 'report', data }])
    })

    es.addEventListener('error', (e: MessageEvent) => {
      const data = JSON.parse(e.data)
      setEvents((prev) => [...prev, { type: 'error', data }])
      setError(data.message || 'SSE 错误')
      es.close()
    })

    es.onerror = () => {
      setConnected(false)
      es.close()
    }

    return () => {
      es.close()
    }
  }, [clear])

  const disconnect = useCallback(() => {
    esRef.current?.close()
    setConnected(false)
  }, [])

  useEffect(() => {
    return () => {
      esRef.current?.close()
    }
  }, [])

  return { events, connected, error, connect, disconnect, clear }
}
