import { useQueryClient } from '@tanstack/react-query'
import { useLiveData } from './hooks/useLiveData'
import { useAudit } from './hooks/useAudit'
import Header from './components/Header'
import TrafficPanel from './components/TrafficPanel'
import ThreatsPanel from './components/ThreatsPanel'
import AuditPanel from './components/AuditPanel'
import TrafficSourcesPanel from './components/TrafficSourcesPanel'
import CyberSecurityChatPanel from './components/CyberSecurityChatPanel'

export default function App() {
  const { payload, status } = useLiveData()
  const { data: audit, isFetching: auditLoading, refetch: refetchAudit } = useAudit()
  const queryClient = useQueryClient()

  const handleAuditRefresh = () => {
    void queryClient.invalidateQueries({ queryKey: ['audit'] })
    void refetchAudit()
  }

  return (
    <div className="min-h-screen bg-surface flex flex-col">
      <Header wsStatus={status} />

      <main className="flex-1 p-5 grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5 max-w-7xl mx-auto w-full">
        {/* Traffic — spans 2 cols on xl */}
        <div className="xl:col-span-2">
          <TrafficPanel
            snapshot={payload?.traffic ?? null}
            connected={status === 'open'}
          />
        </div>

        {/* Threats */}
        <div>
          <ThreatsPanel data={payload?.threats ?? null} />
        </div>

        {/* Audit — full width */}
        <div className="md:col-span-2 xl:col-span-3">
          <AuditPanel
            data={audit ?? null}
            loading={auditLoading}
            onRefresh={handleAuditRefresh}
          />
        </div>

        {/* Traffic Sources — full width */}
        <div className="md:col-span-2 xl:col-span-3">
          <TrafficSourcesPanel />
        </div>

        {/* CyberSecurity Specialist Chat — full width */}
        <div className="md:col-span-2 xl:col-span-3">
          <CyberSecurityChatPanel />
        </div>
      </main>
    </div>
  )
}
