import { useState } from 'react'
import { Download, FileBarChart, Loader2, Plus } from 'lucide-react'
import PageHeader from '@/components/common/PageHeader'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import DataTable from '@/components/tables/DataTable'
import StatusBadge from '@/components/common/StatusBadge'
import { toast } from '@/hooks/useToast'
import { formatDate } from '@/utils/format'
import { reportService } from '@/services/api/reportService'

const columns = [
  { key: 'id', label: 'Report ID', render: (r) => <span className="font-mono text-xs">{String(r.id).slice(0, 8)}...</span> },
  { key: 'name', label: 'Name', render: (r) => <span className="flex items-center gap-2"><FileBarChart className="h-4 w-4 text-muted-foreground" />{r.name || 'Monthly Portfolio Report'}</span> },
  { key: 'type', label: 'Type', render: (r) => r.type || 'MONTHLY_PORTFOLIO' },
  { key: 'date', label: 'Generated on', render: (r) => formatDate(r.date || new Date().toISOString()) },
  { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status || 'QUEUED'} /> },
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

export default function Reports() {
  const [reports, setReports] = useState([])
  const [generating, setGenerating] = useState(false)

  async function generateReport() {
    setGenerating(true)
    try {
      const res = await reportService.generateReport({ report_type: 'MONTHLY_PORTFOLIO' })
      setReports((prev) => [
        { id: res.report_id || `RPT-${Date.now()}`, name: 'Monthly Portfolio Report', type: 'MONTHLY_PORTFOLIO', date: new Date().toISOString(), status: res.status || 'QUEUED' },
        ...prev,
      ])
      toast({ title: 'Report job queued', description: `Report ID: ${res.report_id || 'Queued'}`, variant: 'success' })
    } catch (err) {
      toast({ title: 'Report generation failed', description: err.response?.data?.detail || 'Error requesting report from backend.', variant: 'destructive' })
    } finally {
      setGenerating(false)
    }
  }

  return (
    <div>
      <PageHeader
        title="Reports & Analytics Generation"
        description="Queue and download automated portfolio, payroll, and risk reports."
        actions={
          <Button variant="aurora" onClick={generateReport} disabled={generating}>
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
            Generate report
          </Button>
        }
      />
      <Card>
        <CardContent className="p-5">
          {reports.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border p-8 text-center text-sm text-muted-foreground">
              No generated reports yet. Click "Generate report" to queue a new background report task.
            </div>
          ) : (
            <DataTable columns={columns} data={reports} />
          )}
        </CardContent>
      </Card>
    </div>
  )
}

