import { RefreshCw, Download } from 'lucide-react'
import { useState, useEffect } from 'react'
import PageHeader from '@/components/common/PageHeader'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import StatusBadge from '@/components/common/StatusBadge'
import DataTable from '@/components/tables/DataTable'
import { formatCurrency, formatDate } from '@/utils/format'
import { payrollService } from '@/services/api/payrollService'
import { TableSkeleton } from '@/components/common/Skeletons'

const columns = [
  { key: 'id', label: 'Payroll Record ID', render: (r) => <span className="font-mono text-xs">{String(r.id).slice(0, 8)}...</span> },
  { key: 'pay_period_start', label: 'Period', render: (r) => formatDate(r.pay_period_start || r.period || new Date().toISOString(), { month: 'long', year: 'numeric' }) },
  { key: 'gross_salary', label: 'Gross', render: (r) => formatCurrency(r.gross_salary || r.gross || 0) },
  { key: 'net_salary', label: 'Net pay', render: (r) => formatCurrency(r.net_salary || r.net || 0) },
  { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status || 'synced'} /> },
  {
    key: 'action',
    label: '',
    render: () => (
      <button className="flex items-center gap-1 text-sm text-primary hover:underline">
        <Download className="h-3.5 w-3.5" /> Download
      </button>
    ),
  },
]

export default function Payroll() {
  const [payrolls, setPayrolls] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadPayroll()
  }, [])

  async function loadPayroll() {
    try {
      setLoading(true)
      const data = await payrollService.getMyPayroll()
      setPayrolls(data || [])
    } catch (err) {
      console.error('Failed to load payroll:', err)
      setPayrolls([])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <PageHeader
        title="Payroll & Payslip History"
        description="Verified employee salary statements and payroll sync history."
        actions={
          <Button variant="outline" onClick={loadPayroll} disabled={loading}>
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} /> Refresh payroll
          </Button>
        }
      />
      <Card>
        <CardContent className="p-5">
          {loading ? (
            <TableSkeleton />
          ) : payrolls.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border p-8 text-center text-sm text-muted-foreground">
              No payroll records found for current account.
            </div>
          ) : (
            <DataTable columns={columns} data={payrolls} />
          )}
        </CardContent>
      </Card>
    </div>
  )
}

