import { useQuery } from '@tanstack/react-query'
import { lenderService } from '@/services/api/lenderService'
import { QUERY_KEYS } from '@/constants'

export function useLenderSummary() {
  return useQuery({
    queryKey: [QUERY_KEYS.LENDER_SUMMARY],
    queryFn: () => lenderService.getSummary(),
  })
}

export function useRiskDistribution() {
  return useQuery({
    queryKey: [QUERY_KEYS.LENDER_SUMMARY, 'risk'],
    queryFn: () => lenderService.getDefaultRisk(),
  })
}

