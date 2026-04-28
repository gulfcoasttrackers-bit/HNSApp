import { useQuery } from '@tanstack/react-query'
import { api } from '../api'

export function useAudit() {
  return useQuery({
    queryKey: ['audit'],
    queryFn: api.getAudit,
    refetchInterval: 60_000, // re-audit every 60s
    staleTime: 30_000,
  })
}
