import clsx from 'clsx'
import { Activity, UploadCloud, DownloadCloud } from 'lucide-react'
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import { useRef, useEffect, useState } from 'react'
import type { TrafficSnapshot } from '../types'

interface Point {
  t: string
  sent: number
  recv: number
}

function mbps(bytes: number) {
  return +(bytes / 1e6).toFixed(2)
}

interface Props {
  snapshot: TrafficSnapshot | null
  connected: boolean
}

export default function TrafficPanel({ snapshot, connected }: Props) {
  const historyRef = useRef<Point[]>([])
  const [history, setHistory] = useState<Point[]>([])

  useEffect(() => {
    if (!snapshot) return
    const point: Point = {
      t: new Date(snapshot.timestamp * 1000).toLocaleTimeString(),
      sent: mbps(snapshot.total_bytes_sent_rate),
      recv: mbps(snapshot.total_bytes_recv_rate),
    }
    historyRef.current = [...historyRef.current.slice(-29), point]
    setHistory([...historyRef.current])
  }, [snapshot])

  const sentRate = snapshot ? mbps(snapshot.total_bytes_sent_rate) : 0
  const recvRate = snapshot ? mbps(snapshot.total_bytes_recv_rate) : 0

  return (
    <div className="bg-panel border border-border rounded-xl p-5 flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-slate-300 font-semibold">
          <Activity size={18} className="text-cyan-400" />
          Live Traffic
        </div>
        <span
          className={clsx(
            'text-xs px-2 py-0.5 rounded-full font-mono',
            connected
              ? 'bg-emerald-900/50 text-emerald-400'
              : 'bg-red-900/50 text-red-400',
          )}
        >
          {connected ? 'LIVE' : 'RECONNECTING…'}
        </span>
      </div>

      {/* Rate badges */}
      <div className="grid grid-cols-2 gap-3">
        <div className="bg-surface rounded-lg p-3 flex items-center gap-2">
          <UploadCloud size={16} className="text-cyan-400" />
          <div>
            <div className="text-xs text-slate-500">Upload</div>
            <div className="text-lg font-semibold text-cyan-300">
              {sentRate} <span className="text-xs text-slate-400">MB/s</span>
            </div>
          </div>
        </div>
        <div className="bg-surface rounded-lg p-3 flex items-center gap-2">
          <DownloadCloud size={16} className="text-violet-400" />
          <div>
            <div className="text-xs text-slate-500">Download</div>
            <div className="text-lg font-semibold text-violet-300">
              {recvRate} <span className="text-xs text-slate-400">MB/s</span>
            </div>
          </div>
        </div>
      </div>

      {/* Chart */}
      <div className="h-40">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={history} margin={{ top: 4, right: 4, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="gradSent" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#22d3ee" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="gradRecv" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#a78bfa" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#a78bfa" stopOpacity={0} />
              </linearGradient>
            </defs>
            <XAxis dataKey="t" tick={false} axisLine={false} tickLine={false} />
            <YAxis tick={{ fontSize: 10, fill: '#64748b' }} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{ background: '#1a1d27', border: '1px solid #2a2d3a', fontSize: 12 }}
              labelStyle={{ color: '#94a3b8' }}
              formatter={(val: number, name: string) => [`${val} MB/s`, name === 'sent' ? 'Upload' : 'Download']}
            />
            <Area type="monotone" dataKey="sent" stroke="#22d3ee" strokeWidth={2} fill="url(#gradSent)" dot={false} />
            <Area type="monotone" dataKey="recv" stroke="#a78bfa" strokeWidth={2} fill="url(#gradRecv)" dot={false} />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Per-interface table */}
      {snapshot && snapshot.interfaces.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-slate-400">
            <thead>
              <tr className="text-slate-600 border-b border-border">
                <th className="text-left pb-1">Interface</th>
                <th className="text-right pb-1">↑ MB/s</th>
                <th className="text-right pb-1">↓ MB/s</th>
              </tr>
            </thead>
            <tbody>
              {snapshot.interfaces.map((iface) => (
                <tr key={iface.interface} className="border-b border-border/40">
                  <td className="py-1 font-mono text-slate-300">{iface.interface}</td>
                  <td className="py-1 text-right text-cyan-400">{mbps(iface.bytes_sent_rate)}</td>
                  <td className="py-1 text-right text-violet-400">{mbps(iface.bytes_recv_rate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
