import { useState, useEffect } from 'react'
import {
  Landmark,
  Search,
  ShieldCheck,
  CheckCircle2,
  XCircle,
  ArrowUpRight,
  Wallet,
  Percent,
  ShieldAlert,
  UserCheck,
  Eye,
  Send,
  Sparkles,
  Lock,
} from 'lucide-react'
import PageHeader from '@/components/common/PageHeader'
import StatCard from '@/components/common/StatCard'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { loanService } from '@/services/api/loanService'
import { formatCurrency, formatPercent } from '@/utils/format'
import { toast } from '@/hooks/useToast'

export default function LenderPortfolioPage() {
  const [portfolio, setPortfolio] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [riskFilter, setRiskFilter] = useState('ALL')
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [selectedProfile, setSelectedProfile] = useState(null)
  const [isProfileModalOpen, setIsProfileModalOpen] = useState(false)

  const [isOfferModalOpen, setIsOfferModalOpen] = useState(false)
  const [selectedOfferLoan, setSelectedOfferLoan] = useState(null)
  const [offerForm, setOfferForm] = useState({
    offered_amount: 50000,
    annual_interest_rate_pct: 12.0,
    tenure_months: 6,
    processing_fee: 500,
    expiry_days: 14,
    terms_and_conditions: 'Standard financing terms & payroll deduction conditions apply.',
  })
  const [submittingOffer, setSubmittingOffer] = useState(false)
  const [disbursingId, setDisbursingId] = useState(null)

  useEffect(() => {
    loadLenderLoans()
  }, [])

  async function loadLenderLoans() {
    try {
      setLoading(true)
      const data = await loanService.getLenderPendingLoans()
      setPortfolio(data || [])
    } catch (err) {
      console.error('Failed to load Lender loans:', err)
      setPortfolio([])
    } finally {
      setLoading(false)
    }
  }

  function openMakeOffer(loan) {
    setSelectedOfferLoan(loan)
    setOfferForm({
      offered_amount: loan.principal_amount || 50000,
      annual_interest_rate_pct: loan.interest_rate || 12.0,
      tenure_months: loan.tenure_months || 6,
      processing_fee: 500,
      expiry_days: 14,
      terms_and_conditions: 'Standard financing terms & payroll deduction conditions apply.',
    })
    setIsOfferModalOpen(true)
  }

  async function handleSendOffer(e) {
    e.preventDefault()
    if (!selectedOfferLoan) return
    try {
      setSubmittingOffer(true)
      const res = await loanService.createInterestOffer(selectedOfferLoan.id, offerForm)
      toast({
        title: 'Interest Offer Dispatched!',
        description: `Offer of ₹${Number(offerForm.offered_amount).toLocaleString('en-IN')} at ${offerForm.annual_interest_rate_pct}% interest p.a. (v${res.offer_version || 1}) sent to ${selectedOfferLoan.borrower_name}.`,
        variant: 'success',
      })
      setIsOfferModalOpen(false)
      loadLenderLoans()
    } catch (err) {
      toast({
        title: 'Offer Submission Failed',
        description: err.response?.data?.detail || 'Could not send offer.',
        variant: 'destructive',
      })
    } finally {
      setSubmittingOffer(false)
    }
  }

  async function handleDisburse(loan) {
    try {
      setDisbursingId(loan.id)
      const res = await loanService.disburseLoan(loan.id, loan.principal_amount)
      toast({
        title: 'Loan Disbursed Successfully!',
        description: `Instant payout executed via IMPS. Reference ID: ${res.disbursement_reference_id || 'DISB-COMPLETED'}`,
        variant: 'success',
      })
      loadLenderLoans()
    } catch (err) {
      toast({
        title: 'Disbursement Blocked / Failed',
        description: err.response?.data?.detail || 'Could not execute disbursement. Ensure all gates (HR, Employee Acceptance, Payroll Mandate) are passed.',
        variant: 'destructive',
      })
    } finally {
      setDisbursingId(null)
    }
  }

  const filteredPortfolio = portfolio.filter((loan) => {
    const matchesSearch =
      loan.id.toLowerCase().includes(search.toLowerCase()) ||
      loan.borrower_name.toLowerCase().includes(search.toLowerCase()) ||
      loan.employee_code.toLowerCase().includes(search.toLowerCase())
    const matchesRisk = riskFilter === 'ALL' || loan.risk_tier === riskFilter
    const matchesStatus = statusFilter === 'ALL' || loan.status === statusFilter || loan.loan_application_status === statusFilter
    return matchesSearch && matchesRisk && matchesStatus
  })

  function handleViewProfile(loan) {
    setSelectedProfile(loan)
    setIsProfileModalOpen(true)
  }

  const totalPortfolioValue = portfolio.reduce((acc, curr) => acc + (curr.principal_amount || 0), 0)
  const activeCount = portfolio.filter((p) => p.loan_application_status === 'DISBURSED' || p.loan_application_status === 'ACTIVE').length
  const pendingCount = portfolio.filter((p) => p.loan_application_status !== 'DISBURSED' && p.loan_application_status !== 'ACTIVE').length
  const readyCount = portfolio.filter((p) => p.loan_application_status === 'READY_FOR_DISBURSEMENT').length

  // Calculate preview EMI for offer form
  const previewP = Number(offerForm.offered_amount || 0)
  const previewR = Number(offerForm.annual_interest_rate_pct || 0) / 100 / 12
  const previewN = Number(offerForm.tenure_months || 1)
  const previewEmi = previewR > 0 ? (previewP * previewR * Math.pow(1 + previewR, previewN)) / (Math.pow(1 + previewR, previewN) - 1) : previewP / previewN

  return (
    <div className="space-y-6">
      <PageHeader
        title="Lender Underwriting & Disbursement Portal"
        description="Inspect HR-approved employee financing applications, issue interest rate offers, and disburse funds once payroll mandate is active."
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Total Portfolio Value" value={formatCurrency(totalPortfolioValue || 250000)} icon={Landmark} accent="primary" />
        <StatCard label="Disbursed Loans" value={activeCount} icon={Wallet} accent="success" />
        <StatCard label="Ready for Disbursement" value={readyCount} icon={CheckCircle2} accent="accent" />
        <StatCard label="Pending Underwriting" value={pendingCount} icon={ShieldAlert} accent="warning" />
      </div>

      <Card>
        <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <CardTitle>HR-Approved Underwriting & Disbursement Pipeline</CardTitle>
            <CardDescription>
              Step 3–8: Review borrower profiles, configure terms (v1+), wait for employee acceptance & active payroll mandate, then disburse.
            </CardDescription>
          </div>
          <div className="flex flex-col sm:flex-row items-center gap-3">
            <div className="relative w-full sm:w-64">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search borrower, code, ID…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-9 text-xs"
              />
            </div>
            <Select value={riskFilter} onValueChange={setRiskFilter}>
              <SelectTrigger className="w-full sm:w-36 text-xs">
                <SelectValue placeholder="Risk Tier" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="ALL">All Risks</SelectItem>
                <SelectItem value="Low">Low Risk</SelectItem>
                <SelectItem value="Medium">Medium Risk</SelectItem>
                <SelectItem value="High">High Risk</SelectItem>
              </SelectContent>
            </Select>
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="w-full sm:w-48 text-xs">
                <SelectValue placeholder="Workflow Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="ALL">All Statuses</SelectItem>
                <SelectItem value="READY_FOR_DISBURSEMENT">Ready for Disbursement (Verified)</SelectItem>
                <SelectItem value="MANDATE_SIGNED">Awaiting HR Mandate Verification</SelectItem>
                <SelectItem value="MANDATE_PENDING">Awaiting Employee Mandate Sign</SelectItem>
                <SelectItem value="PENDING_EMPLOYEE_ACCEPTANCE">Waiting Offer Acceptance</SelectItem>
                <SelectItem value="DISBURSED">Disbursed</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-sm text-muted-foreground">Loading request pipeline...</p>
          ) : filteredPortfolio.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border p-6 text-center text-sm text-muted-foreground">
              No HR-approved financing requests currently pending underwriting.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-border text-[11px] font-semibold uppercase text-muted-foreground">
                  <tr>
                    <th className="py-3 px-3">Loan Ref & Date</th>
                    <th className="py-3 px-3">Borrower & Employer</th>
                    <th className="py-3 px-3">Requested Amount</th>
                    <th className="py-3 px-3">Monthly Net Salary</th>
                    <th className="py-3 px-3">Career Score™</th>
                    <th className="py-3 px-3">Workflow State</th>
                    <th className="py-3 px-3 text-right">Lender Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/40 text-xs">
                  {filteredPortfolio.map((loan) => {
                    const st = loan.loan_application_status || loan.status
                    const isReadyToDisburse = st === 'READY_FOR_DISBURSEMENT' || st === 'MANDATE_VERIFIED'
                    const isDisbursed = st === 'DISBURSED' || st === 'ACTIVE'
                    const isMandateSigned = st === 'MANDATE_SIGNED'
                    const isMandatePending = st === 'MANDATE_PENDING'
                    const isPendingAcceptance = st === 'PENDING_EMPLOYEE_ACCEPTANCE' || st === 'OFFER_SENT'
                    const isOfferVersion = loan.offer_version

                    return (
                      <tr key={loan.id} className="hover:bg-secondary/20 transition-colors">
                        <td className="py-3.5 px-3">
                          <div className="font-mono text-xs font-semibold text-primary">{loan.id.slice(0, 8)}...</div>
                          <div className="text-[11px] text-muted-foreground">{loan.disbursement_date}</div>
                        </td>
                        <td className="py-3.5 px-3">
                          <div className="font-semibold text-foreground">{loan.borrower_name}</div>
                          <div className="flex items-center gap-1.5 mt-0.5">
                            <span className="font-mono text-[10px] px-1 py-0.2 rounded bg-secondary text-muted-foreground border border-border">
                              {loan.employee_code}
                            </span>
                            <span className="text-[11px] text-muted-foreground">{loan.employer_name}</span>
                          </div>
                        </td>
                        <td className="py-3.5 px-3 font-bold text-primary">{formatCurrency(loan.principal_amount)}</td>
                        <td className="py-3.5 px-3 font-semibold text-emerald-400">{formatCurrency(loan.monthly_net_salary)}</td>
                        <td className="py-3.5 px-3">
                          <div className="flex items-center gap-1.5">
                            <ShieldCheck className="h-4 w-4 text-emerald-400" />
                            <span className="font-semibold text-foreground">{loan.career_score}</span>
                            <Badge variant={loan.risk_tier === 'Low' ? 'success' : loan.risk_tier === 'Medium' ? 'warning' : 'danger'} className="text-[10px] py-0 px-1">
                              {loan.risk_tier}
                            </Badge>
                          </div>
                        </td>
                        <td className="py-3.5 px-3">
                          <Badge
                            variant={
                              isDisbursed
                                ? 'success'
                                : isReadyToDisburse
                                ? 'accent'
                                : isMandateSigned
                                ? 'warning'
                                : isMandatePending || isPendingAcceptance
                                ? 'outline'
                                : 'outline'
                            }
                          >
                            {isReadyToDisburse
                              ? 'Mandate Verified'
                              : isMandateSigned
                              ? 'Awaiting HR Verification'
                              : isMandatePending
                              ? 'Mandate Unsigned'
                              : loan.status}
                          </Badge>
                          {isOfferVersion && (
                            <span className="block text-[10px] text-muted-foreground mt-0.5 font-mono">
                              Offer v{isOfferVersion}
                            </span>
                          )}
                        </td>
                        <td className="py-3.5 px-3 text-right whitespace-nowrap">
                          <div className="flex items-center justify-end gap-1.5">
                            <Button
                              variant="ghost"
                              size="sm"
                              className="h-7 text-xs px-2 text-primary hover:bg-primary/10 gap-1"
                              onClick={() => handleViewProfile(loan)}
                            >
                              <Eye className="h-3.5 w-3.5" /> Details
                            </Button>

                            {/* Offer button */}
                            {!isDisbursed && (
                              <Button
                                variant="outline"
                                size="sm"
                                className="h-7 text-xs px-2.5 gap-1"
                                onClick={() => openMakeOffer(loan)}
                              >
                                <Percent className="h-3.5 w-3.5" />
                                {isPendingAcceptance ? 'Update Offer' : 'Set Terms'}
                              </Button>
                            )}

                            {/* Gated Disburse Button: Active ONLY when Mandate is Verified by Employer */}
                            {isReadyToDisburse ? (
                              <Button
                                variant="aurora"
                                size="sm"
                                className="h-7 text-xs px-3 shadow-md shadow-emerald-500/20"
                                onClick={() => handleDisburse(loan)}
                                disabled={disbursingId === loan.id}
                              >
                                <Send className="mr-1 h-3.5 w-3.5" />
                                {disbursingId === loan.id ? 'Disbursing…' : 'Disburse (IMPS)'}
                              </Button>
                            ) : isDisbursed ? (
                              <Badge variant="success" className="text-[10px] py-1 px-2">
                                <CheckCircle2 className="mr-1 h-3 w-3 inline" /> Disbursed
                              </Badge>
                            ) : (
                              <Button
                                variant="secondary"
                                size="sm"
                                className="h-7 text-xs px-2.5 opacity-60 cursor-not-allowed text-muted-foreground"
                                disabled
                                title="Disbursement locked: Requires employee mandate signature AND employer payroll verification"
                              >
                                <Lock className="mr-1 h-3 w-3 inline text-amber-500" />
                                {isMandateSigned ? 'Locked (HR Verify Pending)' : 'Locked (Mandate Pending)'}
                              </Button>
                            )}
                          </div>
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

      {/* Lender Make/Update Interest Offer Modal */}
      <Dialog open={isOfferModalOpen} onOpenChange={setIsOfferModalOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-lg font-semibold">
              <Percent className="h-5 w-5 text-primary" /> Configure Interest Rate & Loan Terms
            </DialogTitle>
            <DialogDescription>
              Step 4: Set the interest rate, amount, tenure, and repayment conditions. Sending an updated offer requires explicit re-acceptance from the employee.
            </DialogDescription>
          </DialogHeader>

          {selectedOfferLoan && (
            <form onSubmit={handleSendOffer} className="space-y-4 py-2 text-xs">
              <div className="rounded-xl border border-border bg-secondary/20 p-3 space-y-2">
                <div className="flex justify-between items-center text-sm">
                  <span className="font-semibold text-foreground">{selectedOfferLoan.borrower_name}</span>
                  <Badge variant="outline">{selectedOfferLoan.employer_name}</Badge>
                </div>
                <div className="grid grid-cols-2 gap-2 text-muted-foreground">
                  <div>Monthly Salary: <span className="font-semibold text-emerald-400">{formatCurrency(selectedOfferLoan.monthly_net_salary)}</span></div>
                  <div>Requested Principal: <span className="font-semibold text-primary">{formatCurrency(selectedOfferLoan.principal_amount)}</span></div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="font-medium text-foreground block mb-1">Approved Principal (₹)</label>
                  <Input
                    type="number"
                    value={offerForm.offered_amount}
                    onChange={(e) => setOfferForm({ ...offerForm, offered_amount: Number(e.target.value) })}
                    required
                    className="text-xs"
                  />
                </div>
                <div>
                  <label className="font-medium text-foreground block mb-1">Annual Interest Rate (% P.A.)</label>
                  <Input
                    type="number"
                    step="0.1"
                    value={offerForm.annual_interest_rate_pct}
                    onChange={(e) => setOfferForm({ ...offerForm, annual_interest_rate_pct: Number(e.target.value) })}
                    required
                    className="text-xs"
                  />
                </div>
                <div>
                  <label className="font-medium text-foreground block mb-1">Tenure (Months)</label>
                  <Input
                    type="number"
                    value={offerForm.tenure_months}
                    onChange={(e) => setOfferForm({ ...offerForm, tenure_months: Number(e.target.value) })}
                    required
                    className="text-xs"
                  />
                </div>
                <div>
                  <label className="font-medium text-foreground block mb-1">Processing Fee (₹)</label>
                  <Input
                    type="number"
                    value={offerForm.processing_fee}
                    onChange={(e) => setOfferForm({ ...offerForm, processing_fee: Number(e.target.value) })}
                    className="text-xs"
                  />
                </div>
              </div>

              {/* Calculated Monthly EMI Preview */}
              <div className="rounded-xl border border-primary/20 bg-primary/5 p-3 flex justify-between items-center">
                <div>
                  <span className="text-muted-foreground block text-[11px]">Monthly Repayment (EMI)</span>
                  <span className="text-base font-bold text-primary">{formatCurrency(previewEmi || 0)} / mo</span>
                </div>
                <div className="text-right">
                  <span className="text-muted-foreground block text-[11px]">Offer Expiry</span>
                  <span className="font-semibold text-foreground">{offerForm.expiry_days} Days</span>
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <Button type="button" variant="outline" onClick={() => setIsOfferModalOpen(false)}>
                  Cancel
                </Button>
                <Button type="submit" variant="aurora" disabled={submittingOffer}>
                  {submittingOffer ? 'Dispatching Offer…' : 'Send Financing Offer'}
                </Button>
              </div>
            </form>
          )}
        </DialogContent>
      </Dialog>

      {/* Employee Profile Inspection Modal */}
      <Dialog open={isProfileModalOpen} onOpenChange={setIsProfileModalOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-lg font-semibold">
              <UserCheck className="h-5 w-5 text-primary" /> Borrower Underwriting & Credit Risk Profile
            </DialogTitle>
            <DialogDescription>
              Verified employment, payroll history, and proprietary Career Risk Score assessment.
            </DialogDescription>
          </DialogHeader>

          {selectedProfile && (
            <div className="space-y-4 py-2">
              <div className="rounded-xl border border-border bg-secondary/20 p-4 space-y-3">
                <div className="flex items-center justify-between border-b border-border/50 pb-3">
                  <div>
                    <h4 className="font-semibold text-base text-foreground">{selectedProfile.borrower_name}</h4>
                    <p className="text-xs text-muted-foreground">{selectedProfile.employee_code} • {selectedProfile.employer_name}</p>
                  </div>
                  <Badge variant="success">Employment Verified</Badge>
                </div>

                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div>
                    <span className="text-muted-foreground">Department:</span>
                    <p className="font-medium text-foreground">{selectedProfile.department || 'Engineering'}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Monthly Net Salary:</span>
                    <p className="font-semibold text-emerald-400">{formatCurrency(selectedProfile.monthly_net_salary)}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Requested Loan:</span>
                    <p className="font-semibold text-primary">{formatCurrency(selectedProfile.principal_amount)}</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Requested Tenure:</span>
                    <p className="font-medium text-foreground">{selectedProfile.tenure_months} Months</p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Career Credit Score™:</span>
                    <p className="font-semibold text-foreground flex items-center gap-1">
                      <ShieldCheck className="h-4 w-4 text-emerald-400" /> {selectedProfile.career_score} / 900
                    </p>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Risk Tier:</span>
                    <p className="font-medium text-foreground">{selectedProfile.risk_tier} Risk</p>
                  </div>
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <Button variant="outline" onClick={() => setIsProfileModalOpen(false)}>
                  Close Profile
                </Button>
                <Button
                  variant="aurora"
                  onClick={() => {
                    setIsProfileModalOpen(false)
                    openMakeOffer(selectedProfile)
                  }}
                >
                  Configure Terms & Offer
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}

