import type {
  AgentChatRequest,
  AgentChatResponse,
  AgentHistoryResponse,
  AuditReport,
  TrafficSnapshot,
  ThreatList,
  TrafficSourceList,
} from '../types'

const BASE = '/api/v1'

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json() as Promise<T>
}

async function post<T, P>(path: string, payload: P): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json() as Promise<T>
}

export const api = {
  getTraffic: () => get<TrafficSnapshot>('/traffic'),
  getThreats: () => get<ThreatList>('/threats'),
  getAudit: () => get<AuditReport>('/audit'),
  getTrafficSources: () => get<TrafficSourceList>('/traffic/sources'),
  chatCyberSecurity: (payload: AgentChatRequest) =>
    post<AgentChatResponse, AgentChatRequest>('/orbit/agent-chat', payload),
  getCyberSecurityHistory: () => get<AgentHistoryResponse>('/orbit/agent-history/CY'),
}
