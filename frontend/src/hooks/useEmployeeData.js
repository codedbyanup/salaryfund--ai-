import { useQuery } from '@tanstack/react-query'
import { employeeService } from '@/services/api/employeeService'
import { QUERY_KEYS } from '@/constants'

export function useEmployeeSummary() {
  return useQuery({
    queryKey: [QUERY_KEYS.EMPLOYEE_SUMMARY],
    queryFn: () => employeeService.getSummary(),
  })
}

export function useEmployeeTrends() {
  return useQuery({
    queryKey: [QUERY_KEYS.EMPLOYEE_SUMMARY, 'trends'],
    queryFn: () => employeeService.getSalaryTrend(),
  })
}

export function useCareerScore() {
  return useQuery({
    queryKey: [QUERY_KEYS.CAREER_SCORE],
    queryFn: async () => {
      const data = await employeeService.getCareerScore()
      return { current: data?.score, history: data?.history || [], riskLevel: data?.band }
    },
  })
}

export function useFinancialWellness() {
  return useQuery({
    queryKey: [QUERY_KEYS.FINANCIAL_WELLNESS],
    queryFn: () => employeeService.getFinancialWellness(),
  })
}

