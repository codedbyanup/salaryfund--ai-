import { useState, useEffect } from 'react'
import {
  Users,
  Wallet,
  Clock,
  ShieldAlert,
  CheckCircle2,
  XCircle,
  ShieldCheck,
  AlertTriangle,
  FileText,
  ChevronRight,
  Eye,
  UserCheck,
} from 'lucide-react'
import PageHeader from '@/components/common/PageHeader'
import StatCard from '@/components/common/StatCard'
import { StatCardSkeleton, ChartSkeleton } from '@/components/common/Skeletons'
import DistributionBarChart from '@/components/charts/DistributionBarChart'
import SplitPieChart from '@/components/charts/SplitPieChart'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Textarea } from '@/components/ui/textarea'
import EmployeeProfileModal from '@/components/employees/EmployeeProfileModal'
import PayrollMandatesTable from '@/components/employer/PayrollMandatesTable'
import { useEmployerSummary, useDepartmentAnalytics, useLoanTypeSplit } from '@/hooks/useEmployerData'
import { loanService } from '@/services/api/loanService'
import { formatCurrency, formatPercent } from '@/utils/format'
import { toast } from '@/hooks/useToast'

export default function EmployerDashboard() {
  const { data: summary, isLoading } = useEmployerSummary()
  const { data: departments, isLoading: deptLoading } = useDepartmentAnalytics()
  const { data: loanSplit } = useLoanTypeSplit()

  const [pendingLoans, setPendingLoans] = useState([])
  const [loadingLoans, setLoadingLoans] = useState(true)
  const [rejectModalOpen, setRejectModalOpen] = useState(false)
  const [selectedLoan, setSelectedLoan] = useState(null)
  const [rejectionReason, setRejectionReason] = useState('')
  const [submittingAction, setSubmittingAction] = useState(false)
  const [profileModalOpen, setProfileModalOpen] = useState(false)
  const [viewingEmployee, setViewingEmployee] = useState(null)

  useEffect(() => {
    loadPendingLoans()
  }, [])

  async function loadPendingLoans() {
    try {
      setLoadingLoans(true)
      const data = await loanService.getEmployerPendingLoans()
      setPendingLoans(data || [])
    } catch (err) {
      console.error('Failed to load pending employer loans:', err)
      setPendingLoans([])
    } finally {
      setLoadingLoans(false)
    }
  }

  async function handleApprove(applicationId, employeeName) {
    try {
      setSubmittingAction(true)
      await loanService.hrApprove(applicationId)
      toast({
        title: 'Application Approved by HR',
        description: `Loan application for ${employeeName} has been approved and forwarded to lenders for underwriting.`,
        variant: 'success',
      })
      setProfileModalOpen(false)
      loadPendingLoans()
    } catch (err) {
      toast({
        title: 'Approval Failed',
        description: err.response?.data?.detail || 'Could not approve application.',
        variant: 'destructive',
      })
    } finally {
      setSubmittingAction(false)
    }
  }

  async function handleRejectSubmit() {
    if (!selectedLoan) return
    try {
      setSubmittingAction(true)
      await loanService.hrReject(selectedLoan.id, rejectionReason || 'Does not meet company lending policy criteria')
      toast({
        title: 'Application Rejected',
        description: `Application for ${selectedLoan.employee_name} has been rejected.`,
        variant: 'warning',
      })
      setRejectModalOpen(false)
      setProfileModalOpen(false)
      setRejectionReason('')
      loadPendingLoans()
    } catch (err) {
      toast({
        title: 'Rejection Failed',
        description: err.response?.data?.detail || 'Could not reject application.',
        variant: 'destructive',
      })
    } finally {
      setSubmittingAction(false)
    }
  }

  function handleOpenProfile(loan) {
    setViewingEmployee(loan)
    setProfileModalOpen(true)
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={summary?.companyName || 'Employer HR Dashboard'}
        description="Review incoming employee loan applications, inspect complete employee profiles and uploaded documents, verify payroll deduction mandates, and manage organizational lending."
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {isLoading ? (
          Array.from({ length: 4 }).map((_, i) => <StatCardSkeleton key={i} />)
        ) : (
          <>
            <StatCard label="Total employees" value={(summary?.totalEmployees ?? 0).toLocaleString('en-IN')} icon={Users} accent="primary" />
            <StatCard label="Active loans" value={summary?.activeLoans ?? pendingLoans.filter(l => l.status === 'ACTIVE' || l.status === 'DISBURSED').length} icon={Wallet} accent="accent" />
            <StatCard label="Pending HR Review" value={pendingLoans.filter(l => ['SUBMITTED', 'PENDING_HR_REVIEW', 'UNDER_AI_REVIEW'].includes(l.status?.toUpperCase())).length} icon={Clock} accent="warning" />
            <StatCard label="Default risk" value={formatPercent(summary?.defaultRiskRate ?? 0)} icon={ShieldAlert} accent="success" />
          </>
        )}
      </div>

      {/* ⭐ Mandate-First Protocol: Employer HR Payroll Verification Queue */}
      <PayrollMandatesTable onMandateVerified={() => loadPendingLoans()} />

      {/* Employee Requests Review Queue */}
      <Card className="border-amber-500/20 bg-amber-500/5">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Clock className="h-5 w-5 text-amber-400" /> Step 2: Employee Loan Applications (HR Review Queue)
              </CardTitle>
              <CardDescription className="text-xs mt-0.5">
                Inspect employee profiles, salary, credit history, and uploaded documents before approving or rejecting applications.
              </CardDescription>
            </div>
            <Badge variant="outline" className="border-amber-500/40 text-amber-300">
              {pendingLoans.length} Total Applications
            </Badge>
          </div>
        </CardHeader>
        <CardContent>
          {loadingLoans ? (
            <p className="text-sm text-muted-foreground">Loading applications queue...</p>
          ) : pendingLoans.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border p-6 text-center text-sm text-muted-foreground">
              No employee financing requests currently in the queue.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-border text-[11px] font-semibold uppercase text-muted-foreground">
                  <tr>
                    <th className="py-3 px-3">Date</th>
                    <th className="py-3 px-3">Employee</th>
                    <th className="py-3 px-3">Monthly Net Salary</th>
                    <th className="py-3 px-3">Requested Amount</th>
                    <th className="py-3 px-3">Tenure</th>
                    <th className="py-3 px-3">Credit & KYC</th>
                    <th className="py-3 px-3">Profile & Docs</th>
                    <th className="py-3 px-3">Workflow State</th>
                    <th className="py-3 px-3 text-right">HR Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/40 text-xs">
                  {pendingLoans.map((loan) => {
                    const st = loan.status?.toUpperCase()
                    const isPendingHR = ['SUBMITTED', 'PENDING_HR_REVIEW', 'UNDER_AI_REVIEW', 'UNDER_MANUAL_REVIEW'].includes(st)
                    const isHRApproved = ['HR_APPROVED', 'PENDING_LENDER_REVIEW', 'FORWARDED_TO_LENDER', 'OFFER_SENT', 'LENDER_OFFER_CREATED', 'PENDING_EMPLOYEE_ACCEPTANCE', 'EMPLOYEE_ACCEPTED', 'READY_FOR_DISBURSEMENT', 'DISBURSED'].includes(st)
                    const isHRRejected = st === 'HR_REJECTED'

                    return (
                      <tr key={loan.id} className="hover:bg-secondary/20 transition-colors">
                        <td className="py-3.5 px-3 text-muted-foreground whitespace-nowrap">{loan.submitted_at}</td>
                        <td className="py-3.5 px-3">
                          <button
                            onClick={() => handleOpenProfile(loan)}
                            className="font-semibold text-foreground hover:text-primary transition-colors text-left flex items-center gap-1 group"
                          >
                            <span>{loan.employee_name}</span>
                            <Eye className="h-3 w-3 text-muted-foreground group-hover:text-primary opacity-0 group-hover:opacity-100 transition-opacity" />
                          </button>
                          <div className="text-[11px] text-muted-foreground">{loan.employee_code} • {loan.purpose}</div>
                        </td>
                        <td className="py-3.5 px-3 font-semibold text-foreground">{formatCurrency(loan.monthly_salary)}</td>
                        <td className="py-3.5 px-3 font-bold text-primary">{formatCurrency(loan.requested_amount)}</td>
                        <td className="py-3.5 px-3">{loan.requested_tenure_months} Mo</td>
                        <td className="py-3.5 px-3">
                          <div className="flex items-center gap-1.5">
                            <Badge variant="outline" className="text-[10px] py-0 px-1.5">
                              CIBIL: {loan.cibil_score || loan.career_score || 754}
                            </Badge>
                            {loan.is_kyc_verified && (
                              <Badge variant="success" className="text-[10px] py-0 px-1.5">
                                KYC Verified
                              </Badge>
                            )}
                          </div>
                        </td>
                        <td className="py-3.5 px-3">
                          <Button
                            variant="outline"
                            size="sm"
                            className="h-6 text-[11px] px-2 gap-1 border-primary/30 text-primary hover:bg-primary/10"
                            onClick={() => handleOpenProfile(loan)}
                          >
                            <FileText className="h-3 w-3" /> View Profile & Docs
                          </Button>
                        </td>
                        <td className="py-3.5 px-3">
                          <Badge
                            variant={
                              isHRApproved ? 'success' : isHRRejected ? 'destructive' : 'warning'
                            }
                          >
                            {isHRApproved
                              ? 'HR Approved'
                              : isHRRejected
                              ? 'HR Rejected'
                              : 'Pending HR Review'}
                          </Badge>
                        </td>
                        <td className="py-3.5 px-3 text-right whitespace-nowrap">
                          {isPendingHR ? (
                            <div className="flex items-center justify-end gap-1.5">
                              <Button
                                variant="ghost"
                                size="sm"
                                className="h-7 text-xs px-2 text-destructive hover:bg-destructive/10"
                                onClick={() => {
                                  setSelectedLoan(loan)
                                  setRejectionReason('')
                                  setRejectModalOpen(true)
                                }}
                                disabled={submittingAction}
                              >
                                <XCircle className="mr-1 h-3.5 w-3.5" /> Reject
                              </Button>
                              <Button
                                variant="aurora"
                                size="sm"
                                className="h-7 text-xs px-3"
                                onClick={() => handleApprove(loan.id, loan.employee_name)}
                                disabled={submittingAction}
                              >
                                <CheckCircle2 className="mr-1 h-3.5 w-3.5" /> Approve & Forward
                              </Button>
                            </div>
                          ) : (
                            <span className="text-[11px] text-muted-foreground font-medium">
                              {isHRApproved ? 'Passed to Lenders' : 'Review Finished'}
                            </span>
                          )}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className="lg:col-span-2">
          {deptLoading ? (
            <ChartSkeleton height={300} />
          ) : (
            <DistributionBarChart
              title="Department analytics"
              description="Active loans by department"
              data={departments || []}
              dataKey="activeLoans"
              xKey="department"
            />
          )}
        </div>
        <SplitPieChart title="Loan type mix" description="Share of total disbursed loans" data={loanSplit || []} />
      </div>

      {/* HR Rejection Dialog */}
      <Dialog open={rejectModalOpen} onOpenChange={setRejectModalOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-destructive font-semibold">
              <AlertTriangle className="h-5 w-5" /> Reject Employee Application
            </DialogTitle>
            <DialogDescription>
              Provide the specific reason for rejecting this loan application. The employee will be notified and the workflow will stop immediately.
            </DialogDescription>
          </DialogHeader>
          {selectedLoan && (
            <div className="space-y-4 py-2">
              <div className="rounded-lg border border-border bg-secondary/30 p-3 text-xs space-y-1">
                <div><span className="text-muted-foreground">Employee:</span> <strong className="text-foreground">{selectedLoan.employee_name}</strong> ({selectedLoan.employee_code})</div>
                <div><span className="text-muted-foreground">Requested:</span> <strong className="text-primary">{formatCurrency(selectedLoan.requested_amount)}</strong> for {selectedLoan.requested_tenure_months} months</div>
              </div>

              <div>
                <label className="text-xs font-medium text-foreground block mb-1.5">
                  Rejection Reason (Required)
                </label>
                <Textarea
                  placeholder="e.g. Probation period incomplete / Ineligible credit criteria..."
                  value={rejectionReason}
                  onChange={(e) => setRejectionReason(e.target.value)}
                  className="text-xs"
                  rows={3}
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <Button variant="outline" size="sm" onClick={() => setRejectModalOpen(false)} disabled={submittingAction}>
                  Cancel
                </Button>
                <Button variant="destructive" size="sm" onClick={handleRejectSubmit} disabled={submittingAction}>
                  {submittingAction ? 'Rejecting...' : 'Confirm Rejection'}
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Complete Employee Profile & Uploaded Documents Modal */}
      <EmployeeProfileModal
        isOpen={profileModalOpen}
        onClose={() => setProfileModalOpen(false)}
        employee={viewingEmployee}
        application={viewingEmployee}
        onApprove={handleApprove}
        onReject={(loan) => {
          setSelectedLoan(loan)
          setRejectionReason('')
          setRejectModalOpen(true)
        }}
        isActionLoading={submittingAction}
      />
    </div>
  )
}

