import { useEffect, useRef, useState, useCallback } from 'react'
import type { LivePayload } from '../types'

type Status = 'connecting' | 'open' | 'closed' | 'error'

export function useLiveData() {
  const [payload, setPayload] = useState<LivePayload | null>(null)
  const [status, setStatus] = useState<Status>('connecting')
  const wsRef = useRef<WebSocket | null>(null)
  const retryRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  const connect = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(`${protocol}://${window.location.host}/ws/live`)
    wsRef.current = ws

    ws.onopen = () => setStatus('open')
    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data as string) as LivePayload
        setPayload(data)
      } catch {
        // ignore malformed frames
      }
    }
    ws.onclose = () => {
      setStatus('closed')
      retryRef.current = setTimeout(connect, 3000)
    }
    ws.onerror = () => {
      setStatus('error')
      ws.close()
    }
  }, [])

  useEffect(() => {
    connect()
    return () => {
      if (retryRef.current) clearTimeout(retryRef.current)
      wsRef.current?.close()
    }
  }, [connect])

  return { payload, status }
}
