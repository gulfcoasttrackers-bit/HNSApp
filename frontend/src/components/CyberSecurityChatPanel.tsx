import { FormEvent, useEffect, useState } from 'react'
import { Shield, Send, Loader2 } from 'lucide-react'
import clsx from 'clsx'
import { api } from '../api'

interface ChatMessage {
  author: 'user' | 'cy'
  text: string
  at: number
}

const STARTER_PROMPTS = [
  'What are the known threats right now?',
  'Any critical issues I should fix first?',
  'Give me top mitigation steps for current risks.',
]

export default function CyberSecurityChatPanel() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      author: 'cy',
      text: 'CyberSecurity Specialist online. Ask about known threats, risk levels, or mitigations.',
      at: Date.now(),
    },
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)

  useEffect(() => {
    let active = true

    async function loadHistory() {
      try {
        const data = await api.getCyberSecurityHistory()
        if (!active) return

        if (data.history.length === 0) return

        const history: ChatMessage[] = data.history.map((item) => ({
          author: item.author === 'user' ? 'user' : 'cy',
          text: item.text,
          at: Number(new Date(item.created_at)),
        }))

        setMessages(history)
      } catch {
        // Keep default starter message if history is unavailable.
      }
    }

    void loadHistory()

    return () => {
      active = false
    }
  }, [])

  async function sendMessage(raw: string) {
    const text = raw.trim()
    if (!text || sending) return

    const now = Date.now()
    setMessages((prev) => [...prev, { author: 'user', text, at: now }])
    setInput('')
    setSending(true)

    try {
      const res = await api.chatCyberSecurity({
        agent_code: 'CY',
        message: text,
      })
      setMessages((prev) => [
        ...prev,
        { author: 'cy', text: res.reply, at: Date.now() },
      ])
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Chat request failed'
      setMessages((prev) => [
        ...prev,
        {
          author: 'cy',
          text: `Unable to get response right now (${message}).`,
          at: Date.now(),
        },
      ])
    } finally {
      setSending(false)
    }
  }

  function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    void sendMessage(input)
  }

  return (
    <div className="bg-panel border border-border rounded-xl p-5 flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-slate-300 font-semibold">
          <Shield size={18} className="text-emerald-400" />
          CyberSecurity Specialist Chat
        </div>
        <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-900/40 text-emerald-400">
          Project Orbit
        </span>
      </div>

      <div className="flex flex-wrap gap-2">
        {STARTER_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            onClick={() => void sendMessage(prompt)}
            disabled={sending}
            className="text-xs px-2.5 py-1 rounded-full border border-border text-slate-400 hover:text-slate-200 hover:border-slate-600 disabled:opacity-50"
          >
            {prompt}
          </button>
        ))}
      </div>

      <div className="bg-surface rounded-lg border border-border/50 p-3 h-64 overflow-y-auto flex flex-col gap-2">
        {messages.map((msg, idx) => (
          <div
            key={`${msg.at}-${idx}`}
            className={clsx(
              'max-w-[90%] rounded-lg px-3 py-2 text-sm',
              msg.author === 'user'
                ? 'self-end bg-cyan-900/35 text-cyan-100 border border-cyan-700/40'
                : 'self-start bg-emerald-900/25 text-slate-200 border border-emerald-700/30',
            )}
          >
            <div className="text-[10px] uppercase tracking-wide mb-1 text-slate-400">
              {msg.author === 'user' ? 'You' : 'CyberSecurity Specialist'}
            </div>
            <p className="leading-relaxed whitespace-pre-wrap">{msg.text}</p>
          </div>
        ))}
      </div>

      <form onSubmit={onSubmit} className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about known threats, risk level, or mitigations..."
          maxLength={400}
          className="flex-1 bg-surface border border-border rounded-lg px-3 py-2 text-sm text-slate-200 placeholder:text-slate-500 focus:outline-none focus:ring-1 focus:ring-cyan-500"
        />
        <button
          type="submit"
          disabled={!input.trim() || sending}
          className="px-3 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 disabled:cursor-not-allowed text-white text-sm font-medium flex items-center gap-2"
        >
          {sending ? <Loader2 size={14} className="animate-spin" /> : <Send size={14} />}
          Send
        </button>
      </form>
    </div>
  )
}
