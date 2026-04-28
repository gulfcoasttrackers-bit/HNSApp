import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Network, RefreshCw, ChevronUp, ChevronDown } from 'lucide-react'
import clsx from 'clsx'
import { api } from '../api'
import type { TrafficSource } from '../types'

type SortKey = 'process_name' | 'remote_addr' | 'status' | 'protocol'

const STATUS_COLOR: Record<string, string> = {
  ESTABLISHED: 'text-emerald-400',
  LISTEN: 'text-cyan-400',
  TIME_WAIT: 'text-amber-400',
  CLOSE_WAIT: 'text-amber-400',
  SYN_SENT: 'text-violet-400',
  FIN_WAIT1: 'text-slate-400',
  FIN_WAIT2: 'text-slate-400',
  NONE: 'text-slate-500',
}

function statusColor(s: string) {
  return STATUS_COLOR[s] ?? 'text-slate-400'
}

export default function TrafficSourcesPanel() {
  const [showAll, setShowAll] = useState(false)
  const [sortKey, setSortKey] = useState<SortKey>('status')
  const [sortAsc, setSortAsc] = useState(true)

  const { data, isFetching, refetch } = useQuery({
    queryKey: ['traffic-sources'],
    queryFn: api.getTrafficSources,
    refetchInterval: 5000,
  })

  const sources = data?.sources ?? []

  // Filter to established+listen unless showAll
  const filtered = showAll
    ? sources
    : sources.filter((s) => s.status === 'ESTABLISHED' || s.status === 'LISTEN')

  const sorted = [...filtered].sort((a, b) => {
    const av = (a[sortKey] ?? '') as string
    const bv = (b[sortKey] ?? '') as string
    return sortAsc ? av.localeCompare(bv) : bv.localeCompare(av)
  })

  function toggleSort(key: SortKey) {
    if (sortKey === key) setSortAsc((v) => !v)
    else { setSortKey(key); setSortAsc(true) }
  }

  function SortIcon({ k }: { k: SortKey }) {
    if (sortKey !== k) return null
    return sortAsc
      ? <ChevronUp size={11} className="inline ml-0.5 text-cyan-400" />
      : <ChevronDown size={11} className="inline ml-0.5 text-cyan-400" />
  }

  const established = sources.filter((s) => s.status === 'ESTABLISHED').length
  const listening = sources.filter((s) => s.status === 'LISTEN').length

  return (
    <div className="bg-panel border border-border rounded-xl p-5 flex flex-col gap-4">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center gap-2 text-slate-300 font-semibold">
          <Network size={18} className="text-cyan-400" />
          Traffic Sources
          <span className="text-xs font-normal text-slate-500 ml-1">
            ({data?.total ?? 0} connections)
          </span>
        </div>
        <div className="flex items-center gap-3">
          {/* Summary badges */}
          <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-900/40 text-emerald-400">
            {established} active
          </span>
          <span className="text-xs px-2 py-0.5 rounded-full bg-cyan-900/40 text-cyan-400">
            {listening} listening
          </span>
          <button
            onClick={() => void refetch()}
            className="text-slate-500 hover:text-cyan-400 transition-colors"
            title="Refresh now"
          >
            <RefreshCw size={14} className={clsx(isFetching && 'animate-spin')} />
          </button>
        </div>
      </div>

      {/* Toggle */}
      <div className="flex items-center gap-2">
        <button
          onClick={() => setShowAll((v) => !v)}
          className={clsx(
            'text-xs px-3 py-1 rounded-full border transition-colors',
            showAll
              ? 'border-cyan-600 bg-cyan-900/30 text-cyan-300'
              : 'border-border text-slate-500 hover:text-slate-300',
          )}
        >
          {showAll ? 'Showing all' : 'Active & Listening only'}
        </button>
        <span className="text-xs text-slate-600">{sorted.length} shown</span>
      </div>

      {/* Table */}
      <div className="overflow-x-auto max-h-72 overflow-y-auto">
        <table className="w-full text-xs text-slate-400 min-w-[540px]">
          <thead className="sticky top-0 bg-panel z-10">
            <tr className="text-slate-600 border-b border-border">
              <th
                className="text-left pb-2 pr-3 cursor-pointer hover:text-slate-300 select-none"
                onClick={() => toggleSort('process_name')}
              >
                Process <SortIcon k="process_name" />
              </th>
              <th
                className="text-left pb-2 pr-3 cursor-pointer hover:text-slate-300 select-none"
                onClick={() => toggleSort('protocol')}
              >
                Proto <SortIcon k="protocol" />
              </th>
              <th
                className="text-left pb-2 pr-3 cursor-pointer hover:text-slate-300 select-none"
                onClick={() => toggleSort('remote_addr')}
              >
                Remote <SortIcon k="remote_addr" />
              </th>
              <th className="text-right pb-2 pr-3">Local port</th>
              <th
                className="text-right pb-2 cursor-pointer hover:text-slate-300 select-none"
                onClick={() => toggleSort('status')}
              >
                Status <SortIcon k="status" />
              </th>
            </tr>
          </thead>
          <tbody>
            {sorted.length === 0 && (
              <tr>
                <td colSpan={5} className="py-6 text-center text-slate-600">
                  {isFetching ? 'Loading…' : 'No connections found'}
                </td>
              </tr>
            )}
            {sorted.map((src, i) => (
              <SourceRow key={i} src={src} />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function SourceRow({ src }: { src: TrafficSource }) {
  const remote = src.remote_addr
    ? `${src.remote_addr}:${src.remote_port}`
    : '—'

  return (
    <tr className="border-b border-border/30 hover:bg-white/[0.02] transition-colors">
      <td className="py-1.5 pr-3 font-mono text-slate-300">
        {src.process_name ?? <span className="text-slate-600">—</span>}
        {src.pid && (
          <span className="ml-1 text-slate-600 text-[10px]">({src.pid})</span>
        )}
      </td>
      <td className="py-1.5 pr-3 uppercase text-[10px] font-semibold text-slate-500">
        {src.protocol}
      </td>
      <td className="py-1.5 pr-3 font-mono">
        {src.remote_addr ? (
          <span className="text-violet-300">{remote}</span>
        ) : (
          <span className="text-slate-600">—</span>
        )}
      </td>
      <td className="py-1.5 pr-3 text-right font-mono text-slate-400">
        {src.local_port}
      </td>
      <td className={clsx('py-1.5 text-right font-semibold', statusColor(src.status))}>
        {src.status}
      </td>
    </tr>
  )
}
