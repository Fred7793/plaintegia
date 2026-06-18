import { useEffect, useRef, useCallback } from 'react'
import { getToken } from './useAuth'

export interface WsNotification {
  type: string
  id: number
  priority: string
  score: number
}

export function useWebSocket(onNotification: (n: WsNotification) => void) {
  const wsRef = useRef<WebSocket | null>(null)
  const onNotifRef = useRef(onNotification)
  onNotifRef.current = onNotification

  const connect = useCallback(() => {
    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const host = import.meta.env.VITE_API_URL?.replace(/^https?:\/\//, '') || window.location.host
    const ws = new WebSocket(`${proto}://${host}/ws/notifications`)
    wsRef.current = ws

    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        if (data.type === 'new_complaint') onNotifRef.current(data)
      } catch {}
    }

    ws.onclose = () => {
      // Reconnect after 3s
      setTimeout(connect, 3000)
    }
  }, [])

  useEffect(() => {
    connect()
    const ping = setInterval(() => wsRef.current?.send('ping'), 30000)
    return () => {
      clearInterval(ping)
      wsRef.current?.close()
    }
  }, [connect])
}
