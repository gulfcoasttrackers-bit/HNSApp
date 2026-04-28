import clsx from 'clsx'
import { ClipboardCheck, CheckCircle, AlertTriangle, XCircle, RefreshCw } from 'lucide-react'
import type { AuditReport, AuditStatus } from '../types'

const STATUS_CONFIG: Record<AuditStatus, { icon: React.ElementType; text: string; bg: string; border: string }> = {
  pass: { icon: CheckCircle,    text: 'text-emerald-400', bg: 'bg-emerald-900/30', border: 'border-emerald-800/50' },
  warn: { icon: AlertTriangle,  text: 'text-yellow-400',  bg: 'bg-yellow-900/30',  border: 'border-yellow-800/50' },
  fail: { icon: XCircle,        text: 'text-red-400',     bg: 'bg-red-900/30',     border: 'border-red-800/50' },
}

function ScoreRing({ score }: { score: number }) {
  const color = score >= 80 ? '#34d399' : score >= 50 ? '#fbbf24' : '#f87171'
  const r = 30
  const circumference = 2 * Math.PI * r
  const offset = circumference - (score / 100) * circumference

  return (
    <div className="relative flex items-center justify-center w-20 h-20">
      <svg width="80" height="80" className="-rotate-90">
        <circle cx="40" cy="40" r={r} stroke="#2a2d3a" strokeWidth="6" fill="none" />
        <circle
          cx="40" cy="40" r={r}
          stroke={color}
          strokeWidth="6"
          fill="none"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: 'stroke-dashoffset 0.6s ease' }}
        />
      </svg>
      <span className="absolute text-lg font-bold" style={{ color }}>{score}</span>
    </div>
  )
}

interface Props {
  data: AuditReport | null
  loading: boolean
  onRefresh: () => void
}

export default function AuditPanel({ data, loading, onRefresh }: Props) {
  return (
    <div className="bg-panel border border-border rounded-xl p-5 flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-slate-300 font-semibold">
          <ClipboardCheck size={18} className="text-indigo-400" />
          Security Audit
        </div>
        <button
          onClick={onRefresh}
          disabled={loading}
          className="flex items-center gap-1 text-xs text-slate-400 hover:text-slate-200 transition-colors disabled:opacity-50"
        >
          <RefreshCw size={13} className={clsx(loading && 'animate-spin')} />
          Re-scan
        </button>
      </div>

      {data && (
        <div className="flex items-center gap-5">
          <ScoreRing score={data.score} />
          <div className="flex flex-col gap-1 text-xs">
            <div className="flex items-center gap-2">
              <span className="text-emerald-400">✓</span>
              <span className="text-slate-400">{data.pass_count} passed</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-yellow-400">⚠</span>
              <span className="text-slate-400">{data.warn_count} warnings</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-red-400">✗</span>
              <span className="text-slate-400">{data.fail_count} failed</span>
            </div>
          </div>
        </div>
      )}

      {!data && !loading && (
        <div className="text-center py-8 text-slate-600 text-sm">No audit data</div>
      )}

      {loading && (
        <div className="text-center py-8 text-slate-500 text-sm flex items-center justify-center gap-2">
          <RefreshCw size={14} className="animate-spin" /> Running audit…
        </div>
      )}

      {data && (
        <div className="flex flex-col gap-2 max-h-96 overflow-y-auto pr-1">
          {/* Failures first, then warnings, then passes */}
          {[...data.findings]
            .sort((a, b) => {
              const order: AuditStatus[] = ['fail', 'warn', 'pass']
              return order.indexOf(a.status) - order.indexOf(b.status)
            })
            .map((finding) => {
              const cfg = STATUS_CONFIG[finding.status]
              const Icon = cfg.icon
              return (
                <details
                  key={finding.id}
                  className={clsx('rounded-lg border p-3 group', cfg.bg, cfg.border)}
                >
                  <summary className="flex items-center gap-2 cursor-pointer list-none">
                    <Icon size={14} className={cfg.text} />
                    <span className="text-sm text-slate-200 flex-1">{finding.title}</span>
                    <span className="text-xs text-slate-500">{finding.area}</span>
                  </summary>
                  <div className="mt-2 pl-5 flex flex-col gap-1">
                    <p className="text-xs text-slate-400">{finding.description}</p>
                    <p className="text-xs text-indigo-300 mt-1">
                      <span className="text-slate-600">→ </span>{finding.recommendation}
                    </p>
                  </div>
                </details>
              )
            })}
        </div>
      )}
    </div>
  )
}
