import { useQuery } from '@tanstack/react-query'
import { employerService } from '@/services/api/employerService'
import { QUERY_KEYS } from '@/constants'

export function useEmployerSummary() {
  return useQuery({
    queryKey: [QUERY_KEYS.EMPLOYER_SUMMARY],
    queryFn: () => employerService.getSummary(),
  })
}

export function useDepartmentAnalytics() {
  return useQuery({
    queryKey: [QUERY_KEYS.EMPLOYER_SUMMARY, 'departments'],
    queryFn: () => employerService.getDepartmentAnalytics(),
  })
}

export function useLoanTypeSplit() {
  return useQuery({
    queryKey: [QUERY_KEYS.EMPLOYER_SUMMARY, 'loan-split'],
    queryFn: async () => {
      const res = await employerService.getWellnessAnalytics()
      if (res?.wellnessBandDistribution) {
        return Object.entries(res.wellnessBandDistribution).map(([name, value]) => ({
          name: name.charAt(0) + name.slice(1).toLowerCase(),
          value,
        }))
      }
      return Array.isArray(res) ? res : []
    },
  })
}


