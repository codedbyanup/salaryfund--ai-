import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { loanService } from '@/services/api/loanService'
import { QUERY_KEYS } from '@/constants'

export function useLoans(params) {
  return useQuery({
    queryKey: [QUERY_KEYS.LOANS, params],
    queryFn: () => loanService.getLoans(params),
  })
}

export function useLoanEligibility() {
  return useMutation({
    mutationFn: (payload) => loanService.checkEligibility(payload),
  })
}

export function useApplyLoan() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload) => loanService.applyLoan(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.LOANS] }),
  })
}

