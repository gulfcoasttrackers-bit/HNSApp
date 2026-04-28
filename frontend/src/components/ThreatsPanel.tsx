import clsx from 'clsx'
import { ShieldAlert, ShieldCheck } from 'lucide-react'
import type { ThreatList, ThreatLevel } from '../types'

const LEVEL_CONFIG: Record<ThreatLevel, { label: string; bg: string; text: string; dot: string }> = {
  critical: { label: 'CRITICAL', bg: 'bg-red-900/40', text: 'text-red-400', dot: 'bg-red-500' },
  high:     { label: 'HIGH',     bg: 'bg-orange-900/40', text: 'text-orange-400', dot: 'bg-orange-500' },
  medium:   { label: 'MEDIUM',   bg: 'bg-yellow-900/40', text: 'text-yellow-400', dot: 'bg-yellow-500' },
  low:      { label: 'LOW',      bg: 'bg-slate-800',     text: 'text-slate-400',  dot: 'bg-slate-500' },
}

interface Props {
  data: ThreatList | null
}

export default function ThreatsPanel({ data }: Props) {
  const totalActive = data?.threats.filter((t) => t.active).length ?? 0
  const hasThreats = totalActive > 0

  return (
    <div className="bg-panel border border-border rounded-xl p-5 flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-slate-300 font-semibold">
          {hasThreats ? (
            <ShieldAlert size={18} className="text-red-400" />
          ) : (
            <ShieldCheck size={18} className="text-emerald-400" />
          )}
          Security Threats
        </div>
        {data && (
          <div className="flex gap-2 text-xs font-mono">
            {data.critical_count > 0 && (
              <span className="bg-red-900/50 text-red-400 px-2 py-0.5 rounded-full">
                {data.critical_count} critical
              </span>
            )}
            {data.high_count > 0 && (
              <span className="bg-orange-900/50 text-orange-400 px-2 py-0.5 rounded-full">
                {data.high_count} high
              </span>
            )}
          </div>
        )}
      </div>

      {!data || totalActive === 0 ? (
        <div className="flex flex-col items-center justify-center py-8 gap-2 text-emerald-400/60">
          <ShieldCheck size={32} />
          <span className="text-sm">No active threats detected</span>
        </div>
      ) : (
        <div className="flex flex-col gap-2 max-h-80 overflow-y-auto pr-1">
          {data.threats
            .filter((t) => t.active)
            .sort((a, b) => {
              const order: ThreatLevel[] = ['critical', 'high', 'medium', 'low']
              return order.indexOf(a.level) - order.indexOf(b.level)
            })
            .map((threat) => {
              const cfg = LEVEL_CONFIG[threat.level]
              return (
                <div
                  key={threat.id}
                  className={clsx('rounded-lg p-3 flex flex-col gap-1 border border-border/50', cfg.bg)}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className={clsx('w-2 h-2 rounded-full animate-pulse', cfg.dot)} />
                      <span className={clsx('text-xs font-bold', cfg.text)}>{cfg.label}</span>
                      <span className="text-xs text-slate-400">{threat.category}</span>
                    </div>
                    {threat.source_ip && (
                      <span className="text-xs font-mono text-slate-500">{threat.source_ip}</span>
                    )}
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed">{threat.description}</p>
                  <span className="text-xs text-slate-600">
                    {new Date(threat.detected_at * 1000).toLocaleTimeString()}
                  </span>
                </div>
              )
            })}
        </div>
      )}
    </div>
  )
}
