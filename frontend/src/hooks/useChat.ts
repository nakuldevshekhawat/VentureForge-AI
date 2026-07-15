import React, { useCallback, useRef, useState } from 'react'
import { streamChat } from '@/services/api'
import { nanoid } from '@/services/nanoid'

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
}

export function useChat(projectId: string, sessionId: string) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const abortRef = useRef<(() => void) | null>(null)

  const sendMessage = useCallback(
    (text: string) => {
      if (!text.trim() || isLoading) return

      const userMsg: ChatMessage = {
        id: nanoid(),
        role: 'user',
        content: text.trim(),
        timestamp: new Date(),
      }
      setMessages((prev) => [...prev, userMsg])
      setIsLoading(true)

      let assistantContent = ''
      const assistantId = nanoid()
      setMessages((prev) => [
        ...prev,
        { id: assistantId, role: 'assistant', content: '...', timestamp: new Date() },
      ])

      const abort = streamChat(
        projectId,
        { session_id: sessionId, message: text.trim() },
        {
          onEvent: ({ event, data }) => {
            if (event === 'chat_response') {
              assistantContent = data.response as string
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantId ? { ...m, content: assistantContent } : m
                )
              )
            } else if (event === 'section_updated') {
              const section = data.section as string
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantId
                    ? { ...m, content: `Blueprint updated: **${section.replace('_', ' ')}** section has been refined.` }
                    : m
                )
              )
            }
          },
          onDone: () => {
            setIsLoading(false)
          },
          onError: (err) => {
            setIsLoading(false)
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantId
                  ? { ...m, content: `Error: ${err.message}` }
                  : m
              )
            )
          },
        }
      )
      abortRef.current = abort
    },
    [projectId, sessionId, isLoading]
  )

  const clearHistory = useCallback(() => setMessages([]), [])

  return { messages, isLoading, sendMessage, clearHistory }
}
