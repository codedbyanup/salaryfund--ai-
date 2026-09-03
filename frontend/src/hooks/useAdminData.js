import { useQuery } from '@tanstack/react-query'
import { adminService } from '@/services/api/adminService'
import { QUERY_KEYS } from '@/constants'

export function useAdminSummary() {
  return useQuery({
    queryKey: [QUERY_KEYS.ADMIN_SUMMARY],
    queryFn: () => adminService.getSummary(),
  })
}

export function useRevenueTrend() {
  return useQuery({
    queryKey: [QUERY_KEYS.ADMIN_SUMMARY, 'revenue'],
    queryFn: () => adminService.getTransactions(),
  })
}

export function useAuditLogs() {
  return useQuery({
    queryKey: [QUERY_KEYS.ADMIN_SUMMARY, 'audit-logs'],
    queryFn: () => adminService.getAuditLogs(),
  })
}
