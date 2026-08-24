import clsx from 'clsx'
import { Shield, Wifi } from 'lucide-react'

interface Props {
  wsStatus: 'connecting' | 'open' | 'closed' | 'error'
}

export default function Header({ wsStatus }: Props) {
  return (
    <header className="border-b border-border px-6 py-4 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <Shield size={22} className="text-cyan-400" />
        <div>
          <h1 className="text-base font-semibold text-slate-100 leading-none">HNS</h1>
          <p className="text-xs text-slate-500 leading-none mt-0.5">Home Network Security</p>
        </div>
      </div>
      <div className="flex items-center gap-3">
        <a
          href="http://127.0.0.1:8787/Launcher/index.html"
          target="_blank"
          rel="noopener noreferrer"
          className="text-[11px] font-semibold tracking-wide uppercase text-cyan-300 border border-cyan-600/50 rounded px-2 py-1 hover:bg-cyan-500/10 transition-colors"
        >
          App Launcher
        </a>
        <div className="flex items-center gap-2 text-xs font-mono">
        <Wifi
          size={14}
          className={clsx(
            wsStatus === 'open' ? 'text-emerald-400' : 'text-red-400',
          )}
        />
        <span
          className={clsx(
            wsStatus === 'open' ? 'text-emerald-400' : 'text-red-400',
          )}
        >
          {wsStatus === 'open' ? 'Connected' : wsStatus === 'connecting' ? 'Connecting…' : 'Offline'}
        </span>
        </div>
      </div>
    </header>
  )
}
