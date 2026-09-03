import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import {
  CreditCard,
  PiggyBank,
  Wallet,
  CalendarClock,
  ArrowRight,
  Sparkles,
  CheckCircle2,
  XCircle,
  ShieldCheck,
  Building2,
  Landmark,
  Clock,
  AlertCircle,
  FileCheck,
} from 'lucide-react'
import PageHeader from '@/components/common/PageHeader'
import StatCard from '@/components/common/StatCard'
import { StatCardSkeleton, ChartSkeleton, TableSkeleton } from '@/components/common/Skeletons'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import DataTable from '@/components/tables/DataTable'
import StatusBadge from '@/components/common/StatusBadge'
import TrendAreaChart from '@/components/charts/TrendAreaChart'
import TrendLineChart from '@/components/charts/TrendLineChart'
import CareerScoreGauge from './widgets/CareerScoreGauge'
import { useEmployeeSummary, useEmployeeTrends, useCareerScore } from '@/hooks/useEmployeeData'
import { useLoans } from '@/hooks/useLoans'
import { loanService } from '@/services/api/loanService'
import { formatCurrency, formatDate } from '@/utils/format'
import { toast } from '@/hooks/useToast'
import { ROUTES } from '@/constants'

const TIMELINE_STEPS = [
  { step: 1, key: 'SUBMITTED', title: '1. Application Submitted', desc: 'Borrower submitted details' },
  { step: 2, key: 'HR_REVIEW', title: '2. HR Review & Approval', desc: 'Employer HR verified employment' },
  { step: 3, key: 'LENDER_OFFER', title: '3. Lender Financing Offer', desc: 'Lender sets rate & terms' },
  { step: 4, key: 'EMPLOYEE_ACCEPTANCE', title: '4. Employee Acceptance', desc: 'Explicit consent & authorization' },
  { step: 5, key: 'PAYROLL_SETUP', title: '5. Payroll Mandate Setup', desc: 'Auto-debit mandate registered' },
  { step: 6, key: 'READY_DISBURSE', title: '6. Ready for Disbursement', desc: 'All backend gates passed' },
  { step: 7, key: 'DISBURSED', title: '7. Loan Disbursed', desc: 'Instant bank transfer executed' },
]

function getStageIndex(status) {
  const s = status?.toUpperCase() || ''
  if (['SUBMITTED', 'PENDING_HR_REVIEW', 'UNDER_AI_REVIEW'].includes(s)) return 1
  if (['HR_APPROVED', 'PENDING_LENDER_REVIEW', 'FORWARDED_TO_LENDER'].includes(s)) return 2
  if (['OFFER_SENT', 'LENDER_OFFER_CREATED', 'PENDING_EMPLOYEE_ACCEPTANCE'].includes(s)) return 3
  if (['EMPLOYEE_ACCEPTED', 'OFFER_ACCEPTED'].includes(s)) return 4
  if (['PAYROLL_SETUP_PENDING', 'PAYROLL_ACTIVE'].includes(s)) return 5
  if (['READY_FOR_DISBURSEMENT'].includes(s)) return 6
  if (['DISBURSED', 'ACTIVE'].includes(s)) return 7
  if (['HR_REJECTED', 'EMPLOYEE_REJECTED', 'PAYROLL_SETUP_FAILED', 'DISBURSEMENT_FAILED'].includes(s)) return -1
  return 1
}

const loanColumns = [
  { key: 'id', label: 'Loan Ref', render: (r) => <span className="font-mono text-xs font-semibold text-primary">{String(r.id).slice(0, 8)}...</span> },
  { key: 'purpose', label: 'Purpose', render: (r) => r.purpose || r.loan_type_id || 'Salary Advance' },
  { key: 'requested_amount', label: 'Amount', render: (row) => formatCurrency(row.requested_amount || row.amount || 0) },
  { key: 'submitted_at', label: 'Submitted Date', render: (row) => formatDate(row.submitted_at || row.created_at || new Date().toISOString()) },
  { key: 'status', label: 'Workflow Stage', render: (row) => <StatusBadge status={row.status} /> },
]

export default function EmployeeDashboard() {
  const { data: summary, isLoading } = useEmployeeSummary()
  const { data: trends, isLoading: trendsLoading } = useEmployeeTrends()
  const { data: careerScore } = useCareerScore()
  const { data: userLoans, isLoading: loansLoading, refetch: refetchLoans } = useLoans()

  const [offers, setOffers] = useState([])
  const [selectedOffer, setSelectedOffer] = useState(null)
  const [isOfferModalOpen, setIsOfferModalOpen] = useState(false)
  const [isConfirmingAccept, setIsConfirmingAccept] = useState(false)
  const [legalConsent, setLegalConsent] = useState(false)
  const [submittingAction, setSubmittingAction] = useState(false)

  useEffect(() => {
    loadOffers()
  }, [])

  async function loadOffers() {
    try {
      const data = await loanService.getMyOffers()
      setOffers(data || [])
    } catch (err) {
      console.error('Failed to load employee offers:', err)
      setOffers([])
    }
  }

  const activeOffer = offers.find((o) => o.status === 'PENDING_EMPLOYEE_ACCEPTANCE' || o.status === 'OFFER_SENT')
  const latestApplication = userLoans && userLoans.length > 0 ? userLoans[0] : null
  const currentStageIndex = latestApplication ? getStageIndex(latestApplication.status) : 0

  async function handleAcceptOffer() {
    if (!selectedOffer) return
    try {
      setSubmittingAction(true)
      const res = await loanService.acceptOffer(selectedOffer.id)
      toast({
        title: 'Offer Accepted Successfully!',
        description: 'You have accepted the financing offer. Payroll repayment mandate setup initiated.',
        variant: 'success',
      })
      setIsConfirmingAccept(false)
      setIsOfferModalOpen(false)
      loadOffers()
      refetchLoans()
    } catch (err) {
      toast({
        title: 'Acceptance Failed',
        description: err.response?.data?.detail || 'Could not process offer acceptance.',
        variant: 'destructive',
      })
    } finally {
      setSubmittingAction(false)
    }
  }

  async function handleRejectOffer() {
    if (!selectedOffer) return
    try {
      setSubmittingAction(true)
      await loanService.rejectOffer(selectedOffer.id)
      toast({
        title: 'Offer Declined',
        description: 'Financing offer declined. The workflow has been stopped.',
        variant: 'warning',
      })
      setIsOfferModalOpen(false)
      loadOffers()
      refetchLoans()
    } catch (err) {
      toast({
        title: 'Action Failed',
        description: err.response?.data?.detail || 'Could not decline offer.',
        variant: 'destructive',
      })
    } finally {
      setSubmittingAction(false)
    }
  }

  const employeeName = summary?.full_name || summary?.name || 'Employee'
  const currentSalary = summary?.monthly_net_salary ?? summary?.currentSalary ?? 0
  const availableLimit = summary?.available_limit ?? summary?.availableLoan ?? (currentSalary * 0.5)
  const activeLoansCount = summary?.active_loans_count ?? 0
  const creditScore = careerScore?.current || summary?.career_credit_score || summary?.careerCreditScore || 750

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${employeeName.split(' ')[0]}`}
        description="Monitor your loan approval lifecycle, lender offers, payroll repayment mandate, and credit health."
        actions={
          <Button asChild variant="aurora">
            <Link to={ROUTES.LOAN_APPLICATION}>
              <CreditCard className="h-4 w-4" /> Quick apply
            </Link>
          </Button>
        }
      />

      {/* Lender Offer Alert Banner */}
      {activeOffer && (
        <Card className="border-emerald-500/40 bg-emerald-500/10 shadow-lg shadow-emerald-500/5 animate-pulse-slow">
          <CardContent className="p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div className="flex items-center gap-3.5">
              <div className="h-10 w-10 rounded-full bg-emerald-500/20 flex items-center justify-center shrink-0 border border-emerald-500/30">
                <Sparkles className="h-5 w-5 text-emerald-400" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h4 className="font-semibold text-emerald-300 text-sm">Lender Financing Offer Ready for Your Review!</h4>
                  {activeOffer.offer_version && (
                    <Badge variant="outline" className="text-[10px] border-emerald-500/50 text-emerald-400">
                      Version {activeOffer.offer_version}
                    </Badge>
                  )}
                </div>
                <p className="text-xs text-muted-foreground mt-0.5">
                  Approved <span className="font-semibold text-foreground">{formatCurrency(activeOffer.offered_amount)}</span> at <span className="font-semibold text-emerald-400">{activeOffer.annual_interest_rate_pct}%</span> interest p.a. for {activeOffer.tenure_months} months (Monthly EMI: <span className="font-semibold text-foreground">{formatCurrency(activeOffer.monthly_emi)}</span>).
                </p>
              </div>
            </div>
            <Button
              variant="aurora"
              size="sm"
              className="shrink-0"
              onClick={() => {
                setSelectedOffer(activeOffer)
                setIsConfirmingAccept(false)
                setLegalConsent(false)
                setIsOfferModalOpen(true)
              }}
            >
              Review & Accept Offer
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Application Lifecycle Timeline */}
      {latestApplication && (
        <Card className="border-border/60 bg-secondary/10">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-sm font-semibold flex items-center gap-2">
                  <Clock className="h-4 w-4 text-primary" /> Active Loan Approval & Disbursement Timeline
                </CardTitle>
                <CardDescription className="text-xs">
                  Application <span className="font-mono font-medium text-foreground">{String(latestApplication.id).slice(0, 8)}</span> • {formatCurrency(latestApplication.requested_amount)}
                </CardDescription>
              </div>
              <StatusBadge status={latestApplication.status} />
            </div>
          </CardHeader>
          <CardContent className="pt-2">
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
              {TIMELINE_STEPS.map((step) => {
                const isPast = currentStageIndex >= step.step
                const isCurrent = currentStageIndex === step.step
                const isFailed = currentStageIndex === -1

                return (
                  <div
                    key={step.step}
                    className={`rounded-xl border p-2.5 flex flex-col justify-between transition-all ${
                      isFailed
                        ? 'border-destructive/30 bg-destructive/5 text-muted-foreground'
                        : isCurrent
                        ? 'border-primary bg-primary/10 shadow-sm'
                        : isPast
                        ? 'border-emerald-500/40 bg-emerald-500/5'
                        : 'border-border/40 bg-secondary/20 opacity-60'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1.5">
                      <span className="text-[10px] font-mono font-bold text-muted-foreground">0{step.step}</span>
                      {isPast ? (
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                      ) : isCurrent ? (
                        <div className="h-2 w-2 rounded-full bg-primary animate-ping" />
                      ) : (
                        <div className="h-2 w-2 rounded-full bg-border" />
                      )}
                    </div>
                    <div>
                      <p className={`text-[11px] font-semibold leading-tight ${isCurrent ? 'text-primary' : isPast ? 'text-foreground' : 'text-muted-foreground'}`}>
                        {step.title}
                      </p>
                      <p className="text-[9px] text-muted-foreground mt-0.5 line-clamp-1">{step.desc}</p>
                    </div>
                  </div>
                )
              })}
            </div>
          </CardContent>
        </Card>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {isLoading ? (
          Array.from({ length: 4 }).map((_, i) => <StatCardSkeleton key={i} />)
        ) : (
          <>
            <StatCard label="Current monthly net salary" value={formatCurrency(currentSalary)} icon={Wallet} accent="primary" />
            <StatCard label="Available advance limit" value={formatCurrency(availableLimit)} icon={CreditCard} accent="accent" />
            <StatCard label="Active loans" value={activeLoansCount} icon={PiggyBank} accent="warning" />
            <StatCard label="Total applications" value={summary?.total_loans_count ?? (userLoans ? userLoans.length : 0)} icon={CalendarClock} accent="success" />
          </>
        )}
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-5">
          {trendsLoading ? (
            <ChartSkeleton />
          ) : (
            <TrendAreaChart
              title="Salary trend"
              description="Pay cycles history"
              data={trends?.salaryTrend || []}
              dataKey="net"
              valueFormatter={formatCurrency}
            />
          )}

          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <TrendLineChart title="EMI trend" data={trends?.emiTrend || []} dataKey="paid" color="hsl(283 70% 62%)" valueFormatter={formatCurrency} height={220} />
            <TrendLineChart title="Repayment trend" data={trends?.repaymentTrend || []} dataKey="onTime" color="hsl(152 55% 48%)" valueFormatter={(v) => `${v}%`} height={220} />
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Application History</CardTitle>
              <CardDescription>All submitted financing applications and live workflow stages</CardDescription>
            </CardHeader>
            <CardContent>
              {loansLoading ? <TableSkeleton /> : <DataTable columns={loanColumns} data={userLoans || []} />}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-5">
          <CareerScoreGauge score={creditScore} riskLevel={careerScore?.riskLevel || 'Low Risk'} />

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-primary" /> Financial wellness
              </CardTitle>
              <CardDescription>Your overall wellness score</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="mb-2 flex items-end justify-between">
                <span className="font-display text-2xl font-semibold">{summary?.financial_wellness_score || summary?.financialWellnessScore || 78}</span>
                <span className="text-xs text-muted-foreground">out of 100</span>
              </div>
              <Progress value={summary?.financial_wellness_score || summary?.financialWellnessScore || 78} />
              <Button asChild variant="ghost" size="sm" className="mt-4 w-full justify-between">
                <Link to="/financial-wellness">
                  View breakdown <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Offer Review & Acceptance Gate Modal */}
      <Dialog open={isOfferModalOpen} onOpenChange={setIsOfferModalOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-lg font-semibold">
              <ShieldCheck className="h-5 w-5 text-emerald-400" /> Lender Financing Offer Details
            </DialogTitle>
            <DialogDescription>
              Review your customized loan terms before accepting. Acceptance activates the automated payroll mandate.
            </DialogDescription>
          </DialogHeader>

          {selectedOffer && (
            <div className="space-y-4 py-2 text-xs">
              {!isConfirmingAccept ? (
                <>
                  <div className="rounded-xl border border-border bg-secondary/20 p-4 space-y-3">
                    <div className="flex justify-between items-center border-b border-border/50 pb-2">
                      <span className="text-muted-foreground">Approved Loan Amount</span>
                      <span className="text-lg font-bold text-primary">{formatCurrency(selectedOffer.offered_amount)}</span>
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <span className="text-muted-foreground block">Annual Interest Rate</span>
                        <span className="font-semibold text-emerald-400 text-sm">{selectedOffer.annual_interest_rate_pct}% p.a.</span>
                      </div>
                      <div>
                        <span className="text-muted-foreground block">Tenure</span>
                        <span className="font-semibold text-foreground text-sm">{selectedOffer.tenure_months} Months</span>
                      </div>
                      <div>
                        <span className="text-muted-foreground block">Monthly Repayment (EMI)</span>
                        <span className="font-semibold text-foreground text-sm">{formatCurrency(selectedOffer.monthly_emi)}</span>
                      </div>
                      <div>
                        <span className="text-muted-foreground block">Processing Fee</span>
                        <span className="font-semibold text-foreground text-sm">{formatCurrency(selectedOffer.processing_fee)}</span>
                      </div>
                      <div>
                        <span className="text-muted-foreground block">Total Repayment Amount</span>
                        <span className="font-semibold text-foreground text-sm">{formatCurrency(selectedOffer.total_repayment_amount)}</span>
                      </div>
                      <div>
                        <span className="text-muted-foreground block">Payroll Deduction</span>
                        <span className="font-semibold text-emerald-400 text-sm">{formatCurrency(selectedOffer.monthly_emi)} / month</span>
                      </div>
                    </div>

                    <div className="border-t border-border/50 pt-2">
                      <span className="text-muted-foreground block">Terms & Conditions</span>
                      <p className="text-foreground mt-0.5 text-[11px] leading-relaxed">{selectedOffer.terms_and_conditions}</p>
                    </div>
                  </div>

                  <div className="flex justify-end gap-2 pt-2">
                    <Button variant="ghost" className="text-destructive hover:bg-destructive/10" onClick={handleRejectOffer} disabled={submittingAction}>
                      <XCircle className="mr-1 h-4 w-4" /> Reject Offer
                    </Button>
                    <Button variant="aurora" onClick={() => setIsConfirmingAccept(true)}>
                      <CheckCircle2 className="mr-1 h-4 w-4" /> Accept Offer
                    </Button>
                  </div>
                </>
              ) : (
                <div className="space-y-4 py-2">
                  <div className="mx-auto w-12 h-12 rounded-full bg-emerald-500/10 flex items-center justify-center border border-emerald-500/30">
                    <FileCheck className="h-6 w-6 text-emerald-400" />
                  </div>
                  <div className="text-center">
                    <h4 className="font-semibold text-base text-foreground">Explicit Offer & Payroll Authorization</h4>
                    <p className="text-xs text-muted-foreground mt-1 px-2">
                      You are accepting financing of <span className="font-semibold text-foreground">{formatCurrency(selectedOffer.offered_amount)}</span> at <span className="font-semibold text-emerald-400">{selectedOffer.annual_interest_rate_pct}% interest p.a.</span> over {selectedOffer.tenure_months} months (Monthly Repayment: <span className="font-semibold text-foreground">{formatCurrency(selectedOffer.monthly_emi)}</span>).
                    </p>
                  </div>

                  {/* Mandatory Explicit Consent Checkbox */}
                  <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4 space-y-2.5">
                    <div className="flex items-start space-x-3">
                      <Checkbox
                        id="legalConsent"
                        checked={legalConsent}
                        onCheckedChange={(checked) => setLegalConsent(!!checked)}
                        className="mt-0.5"
                      />
                      <label htmlFor="legalConsent" className="text-xs leading-relaxed text-foreground cursor-pointer select-none">
                        <strong>"By accepting, I agree to the displayed loan terms and authorize the required payroll repayment setup."</strong>
                      </label>
                    </div>
                    <p className="text-[10px] text-muted-foreground pl-7">
                      * Upon your acceptance, the system registers the payroll auto-debit deduction mandate and marks the loan ready for lender disbursement.
                    </p>
                  </div>

                  <div className="flex justify-center gap-3 pt-2">
                    <Button variant="outline" onClick={() => setIsConfirmingAccept(false)} disabled={submittingAction}>
                      Back to Review
                    </Button>
                    <Button
                      variant="aurora"
                      onClick={handleAcceptOffer}
                      disabled={!legalConsent || submittingAction}
                    >
                      {submittingAction ? 'Processing Acceptance…' : 'Authorize & Accept Offer'}
                    </Button>
                  </div>
                </div>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}


