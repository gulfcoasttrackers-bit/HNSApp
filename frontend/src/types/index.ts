// ── Traffic ───────────────────────────────────────────────────────────────────

export interface InterfaceStats {
  interface: string
  bytes_sent: number
  bytes_recv: number
  packets_sent: number
  packets_recv: number
  bytes_sent_rate: number
  bytes_recv_rate: number
}

export interface TrafficSnapshot {
  timestamp: number
  interfaces: InterfaceStats[]
  total_bytes_sent_rate: number
  total_bytes_recv_rate: number
}

export interface TrafficSource {
  protocol: string
  local_addr: string
  local_port: number
  remote_addr: string | null
  remote_port: number | null
  status: string
  pid: number | null
  process_name: string | null
}

export interface TrafficSourceList {
  sources: TrafficSource[]
  total: number
  timestamp: number
}

// ── Threats ───────────────────────────────────────────────────────────────────

export type ThreatLevel = 'low' | 'medium' | 'high' | 'critical'

export interface Threat {
  id: string
  level: ThreatLevel
  category: string
  source_ip: string | null
  description: string
  detected_at: number
  active: boolean
}

export interface ThreatList {
  threats: Threat[]
  critical_count: number
  high_count: number
  medium_count: number
  low_count: number
}

// ── Audit ─────────────────────────────────────────────────────────────────────

export type AuditStatus = 'pass' | 'warn' | 'fail'

export interface AuditFinding {
  id: string
  area: string
  status: AuditStatus
  title: string
  description: string
  recommendation: string
  last_checked: number
}

export interface AuditReport {
  findings: AuditFinding[]
  pass_count: number
  warn_count: number
  fail_count: number
  score: number
}

// ── WebSocket live payload ────────────────────────────────────────────────────

export interface LivePayload {
  type: 'live'
  timestamp: number
  traffic: TrafficSnapshot
  threats: ThreatList
}

// ── Orbit Agent Chat ─────────────────────────────────────────────────────────

export interface AgentChatRequest {
  agent_code: 'CY'
  message: string
}

export interface AgentChatResponse {
  reply: string
  agent_code: string
}

export interface AgentHistoryMessage {
  author: string
  text: string
  created_at: string
}

export interface AgentHistoryResponse {
  agent_code: string
  history: AgentHistoryMessage[]
}
