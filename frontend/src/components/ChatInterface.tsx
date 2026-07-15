/**
 * ChatInterface — Conversational blueprint refinement with streaming SSE responses.
 */
import React, { useEffect, useRef, useState } from 'react'
import { Send, RotateCcw, MessageSquare } from 'lucide-react'
import clsx from 'clsx'
import { useChat } from '@/hooks/useChat'
import { nanoid } from '@/services/nanoid'
import { Spinner } from '@/components/ui/Primitives'

interface Props {
  projectId: string
}

const SUGGESTIONS = [
  'Make the financial model more conservative',
  'Add more competitors to the analysis',
  'Rewrite the pitch for a B2B focus',
  'What are the biggest legal risks?',
]

export default function ChatInterface({ projectId }: Props) {
  const sessionId = useRef(nanoid(36)).current
  const { messages, isLoading, sendMessage, clearHistory } = useChat(projectId, sessionId)
  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = () => {
    if (!input.trim() || isLoading) return
    sendMessage(input)
    setInput('')
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-border dark:border-slate-700/60">
        <div className="flex items-center gap-2">
          <MessageSquare size={15} className="text-brand-500" />
          <span className="text-sm font-semibold text-gray-900 dark:text-slate-100">Refine Blueprint</span>
        </div>
        {messages.length > 0 && (
          <button onClick={clearHistory} className="text-xs text-muted dark:text-slate-500 hover:text-gray-900 dark:hover:text-slate-100 flex items-center gap-1">
            <RotateCcw size={11} /> Clear
          </button>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3">
        {messages.length === 0 && (
          <div>
            <p className="text-xs text-muted dark:text-slate-500 mb-3">Ask me to refine any section of your blueprint:</p>
            <div className="space-y-1.5">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => sendMessage(s)}
                  className="block w-full text-left text-xs px-3 py-2 rounded-md border border-border dark:border-slate-700/60 hover:bg-surface dark:hover:bg-slate-800 transition-colors text-muted dark:text-slate-400 hover:text-gray-900 dark:hover:text-slate-100"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={clsx(
              'flex',
              msg.role === 'user' ? 'justify-end' : 'justify-start'
            )}
          >
            <div className={clsx(
              'max-w-[80%] rounded-lg px-3 py-2 text-xs',
              msg.role === 'user'
                ? 'bg-brand-500 text-white'
                : 'bg-surface dark:bg-slate-800 text-gray-900 dark:text-slate-100 border border-border dark:border-slate-700/60'
            )}>
              {msg.content}
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex justify-start">
            <div className="flex items-center gap-2 bg-surface dark:bg-slate-800 border border-border dark:border-slate-700/60 rounded-lg px-3 py-2">
              <Spinner size={14} />
              <span className="text-xs text-muted dark:text-slate-500">Refining blueprint…</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="px-4 py-3 border-t border-border dark:border-slate-700/60">
        <div className="flex gap-2">
          <input
            className="input flex-1 text-xs"
            placeholder="Ask me to refine any section…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
            disabled={isLoading}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isLoading}
            className="btn-primary px-3 py-2"
          >
            <Send size={14} />
          </button>
        </div>
      </div>
    </div>
  )
}
