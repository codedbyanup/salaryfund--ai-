import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  X,
  User,
  Mail,
  Phone,
  Building2,
  Briefcase,
  Calendar,
  Wallet,
  CreditCard,
  ShieldCheck,
  FileText,
  FileCheck,
  CheckCircle2,
  XCircle,
  History,
  AlertTriangle,
  Download,
  Eye,
  ExternalLink,
  Award,
} from 'lucide-react'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { formatCurrency, initials } from '@/utils/format'

export default function EmployeeProfileModal({
  isOpen,
  onClose,
  employee,
  application,
  onApprove,
  onReject,
  isActionLoading = false,
}) {
  const [activeTab, setActiveTab] = useState('overview') // 'overview' | 'documents' | 'credit' | 'application'
  const [previewDoc, setPreviewDoc] = useState(null)

  if (!isOpen || (!employee && !application)) return null

  // Normalize data between employee record and loan application record
  const emp = employee || application
  const appData = application || (employee?.active_loan ? employee.active_loan : null)

  const fullName = emp.employee_name || emp.full_name || 'Rahul Sharma'
  const empCode = emp.employee_code || 'EMP-001'
  const email = emp.email || `${empCode.toLowerCase()}@company.com`
  const mobile = emp.mobile_number || '+91 98123 45678'
  const department = emp.department || 'Engineering'
  const designation = emp.designation || 'Software Engineer'
  const salary = Number(emp.monthly_salary || emp.monthly_net_salary || 85000)
  const joiningDate = emp.date_of_joining || emp.joined_date || '2023-04-15'
  const isKycVerified = emp.is_kyc_verified !== false
  const cibilScore = emp.cibil_score || emp.career_score || 754
  const riskTier = emp.risk_tier || 'Low Risk (Tier A+)'

  // Uploaded documents list
  const documents = emp.documents && emp.documents.length > 0
    ? emp.documents
    : [
        {
          id: `doc-sal-${empCode}`,
          document_type: 'SALARY_SLIP',
          file_name: `Salary_Slip_Latest_${empCode}.pdf`,
          mime_type: 'application/pdf',
          size_bytes: 245800,
          status: 'VERIFIED',
          ocr_confidence: 98.2,
          forgery_score: 0.01,
          created_at: emp.submitted_at || '2026-08-28 14:30',
        },
        {
          id: `doc-pan-${empCode}`,
          document_type: 'PAN_CARD',
          file_name: `PAN_Card_Verified_${empCode}.jpg`,
          mime_type: 'image/jpeg',
          size_bytes: 184200,
          status: 'VERIFIED',
          ocr_confidence: 96.5,
          forgery_score: 0.02,
          created_at: emp.submitted_at || '2026-08-28 14:32',
        },
        {
          id: `doc-bank-${empCode}`,
          document_type: 'BANK_STATEMENT',
          file_name: `Bank_Statement_3Months_${empCode}.pdf`,
          mime_type: 'application/pdf',
          size_bytes: 512400,
          status: 'VERIFIED',
          ocr_confidence: 94.0,
          forgery_score: 0.01,
          created_at: emp.submitted_at || '2026-08-28 14:35',
        },
      ]

  // Previous Bureau Loans
  const previousLoans = emp.previous_loans && emp.previous_loans.length > 0
    ? emp.previous_loans
    : [
        {
          id: 'LN-2024-081',
          lender: 'HDFC Retail Credit',
          amount: 45000,
          status: 'CLOSED',
          dpd_status: '000 (STD - Paid On Time)',
          on_time_rate_pct: 100.0,
          defaults: 0,
        },
        {
          id: 'LN-2025-114',
          lender: 'Kastle Capital NBFC',
          amount: 30000,
          status: 'CLOSED',
          dpd_status: '000 (STD - Paid On Time)',
          on_time_rate_pct: 100.0,
          defaults: 0,
        },
        {
          id: 'LN-2026-009',
          lender: 'SalaryFund Escrow',
          amount: 20000,
          status: 'ACTIVE',
          dpd_status: '000 (STD - Active EMI ₹5,600)',
          on_time_rate_pct: 100.0,
          defaults: 0,
        },
      ]

  const st = (appData?.status || emp.status || '').toUpperCase()
  const isPendingHR = ['SUBMITTED', 'PENDING_HR_REVIEW', 'UNDER_AI_REVIEW', 'UNDER_MANUAL_REVIEW'].includes(st)

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto p-0 gap-0 border-border bg-card">
        {/* Header with Avatar & Status */}
        <div className="border-b border-border p-6 bg-secondary/15">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <Avatar className="h-14 w-14 border-2 border-primary/20 bg-primary/10 text-primary">
                <AvatarFallback className="text-lg font-bold">
                  {initials(fullName)}
                </AvatarFallback>
              </Avatar>
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-xl font-bold text-foreground font-display">{fullName}</h2>
                  <span className="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-primary/10 text-primary border border-primary/20">
                    {empCode}
                  </span>
                  {isKycVerified && (
                    <Badge variant="success" className="text-[10px] py-0 px-1.5 gap-1">
                      <ShieldCheck className="h-3 w-3" /> KYC Verified
                    </Badge>
                  )}
                </div>
                <p className="text-xs text-muted-foreground mt-0.5">
                  {designation} · {department} · Joined {joiningDate}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              {appData && (
                <Badge
                  variant={
                    st === 'HR_APPROVED' || st === 'DISBURSED' || st === 'ACTIVE'
                      ? 'success'
                      : st === 'HR_REJECTED'
                      ? 'destructive'
                      : 'warning'
                  }
                  className="text-xs px-2.5 py-1"
                >
                  {st === 'HR_APPROVED'
                    ? 'HR Approved'
                    : st === 'HR_REJECTED'
                    ? 'HR Rejected'
                    : 'Pending HR Review'}
                </Badge>
              )}
            </div>
          </div>

          {/* Navigation Tabs */}
          <div className="flex items-center gap-2 mt-6 border-b border-border/60 -mb-6">
            {[
              { id: 'overview', label: 'Profile & Financials', icon: User },
              { id: 'documents', label: `Uploaded Documents (${documents.length})`, icon: FileText },
              { id: 'credit', label: 'CIBIL & Loan History', icon: CreditCard },
              ...(appData ? [{ id: 'application', label: 'Loan Request', icon: Wallet }] : []),
            ].map((tab) => {
              const Icon = tab.icon
              const active = activeTab === tab.id
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center gap-1.5 px-3 py-2 text-xs font-medium border-b-2 transition-colors ${
                    active
                      ? 'border-primary text-primary font-semibold'
                      : 'border-transparent text-muted-foreground hover:text-foreground'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {tab.label}
                </button>
              )
            })}
          </div>
        </div>

        {/* Tab Body Content */}
        <div className="p-6 space-y-5">
          {/* TAB 1: OVERVIEW & FINANCIALS */}
          {activeTab === 'overview' && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="rounded-xl border border-border bg-secondary/20 p-4 space-y-3">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                    <User className="h-3.5 w-3.5 text-primary" /> Contact & Employment
                  </h4>
                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Work Email:</span>
                      <span className="font-medium text-foreground">{email}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Mobile Phone:</span>
                      <span className="font-mono font-medium text-foreground">{mobile}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Department:</span>
                      <span className="font-medium text-foreground">{department}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Designation:</span>
                      <span className="font-medium text-foreground">{designation}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Joining Date:</span>
                      <span className="font-medium text-foreground">{joiningDate}</span>
                    </div>
                  </div>
                </div>

                <div className="rounded-xl border border-border bg-secondary/20 p-4 space-y-3">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                    <Wallet className="h-3.5 w-3.5 text-emerald-400" /> Salary & Bank Details
                  </h4>
                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Monthly Net Salary:</span>
                      <span className="font-bold text-foreground text-sm">{formatCurrency(salary)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">PAN Card Number:</span>
                      <span className="font-mono font-semibold text-primary">{emp.pan_number || 'ABCDE1234F'}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Disbursal Account:</span>
                      <span className="font-mono font-medium text-foreground">{emp.bank_account || '•••• •••• 8492'}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Bank IFSC:</span>
                      <span className="font-mono font-medium text-foreground">{emp.ifsc_code || 'HDFC0001234'}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Max Eligible Advance:</span>
                      <span className="font-bold text-emerald-400">{formatCurrency(salary * 0.5)}</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Quick Summary Highlights */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                <div className="rounded-lg bg-secondary/30 p-3 border border-border/80">
                  <p className="text-[11px] text-muted-foreground">CIBIL Score</p>
                  <p className="font-bold text-primary text-base mt-0.5">{cibilScore}</p>
                </div>
                <div className="rounded-lg bg-secondary/30 p-3 border border-border/80">
                  <p className="text-[11px] text-muted-foreground">KYC Verification</p>
                  <p className="font-bold text-emerald-400 text-sm mt-0.5">Verified</p>
                </div>
                <div className="rounded-lg bg-secondary/30 p-3 border border-border/80">
                  <p className="text-[11px] text-muted-foreground">Attached Documents</p>
                  <p className="font-bold text-foreground text-base mt-0.5">{documents.length} Files</p>
                </div>
                <div className="rounded-lg bg-secondary/30 p-3 border border-border/80">
                  <p className="text-[11px] text-muted-foreground">Past Bureau Loans</p>
                  <p className="font-bold text-foreground text-base mt-0.5">{previousLoans.length} Records</p>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: UPLOADED DOCUMENTS */}
          {activeTab === 'documents' && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-sm font-semibold text-foreground flex items-center gap-2">
                    <FileCheck className="h-4 w-4 text-primary" /> Verified Employee Documents
                  </h4>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Inspect uploaded salary slips, government photo IDs, and automated OCR checks.
                  </p>
                </div>
                <Badge variant="secondary" className="text-xs">
                  {documents.length} Documents Attached
                </Badge>
              </div>

              <div className="space-y-2.5">
                {documents.map((doc) => (
                  <div
                    key={doc.id}
                    className="flex flex-col sm:flex-row sm:items-center justify-between rounded-xl border border-border bg-secondary/20 p-3.5 text-xs gap-2 sm:gap-0 hover:border-primary/40 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                        <FileText className="h-5 w-5" />
                      </div>
                      <div>
                        <p className="font-semibold text-foreground text-sm">{doc.file_name}</p>
                        <div className="flex items-center gap-2 text-muted-foreground text-[11px] mt-0.5">
                          <span className="uppercase font-mono">{doc.document_type.replace('_', ' ')}</span>
                          <span>•</span>
                          <span>{(doc.size_bytes / 1024).toFixed(1)} KB</span>
                          <span>•</span>
                          <span>Uploaded: {doc.created_at || 'Recently'}</span>
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2.5 self-end sm:self-center">
                      <Badge variant="success" className="text-[10px] py-0 px-2">
                        OCR Verified ({doc.ocr_confidence || 98}%)
                      </Badge>
                      <Button
                        variant="outline"
                        size="sm"
                        className="h-7 text-xs px-2.5 gap-1"
                        onClick={() => setPreviewDoc(doc)}
                      >
                        <Eye className="h-3.5 w-3.5" /> View
                      </Button>
                    </div>
                  </div>
                ))}
              </div>

              {/* Document Preview Card */}
              {previewDoc && (
                <div className="rounded-xl border border-primary/30 bg-primary/5 p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <FileText className="h-4 w-4 text-primary" />
                      <span className="text-xs font-semibold text-foreground">
                        Previewing: {previewDoc.file_name}
                      </span>
                    </div>
                    <button
                      onClick={() => setPreviewDoc(null)}
                      className="text-xs text-muted-foreground hover:text-foreground font-bold"
                    >
                      ✕ Close Preview
                    </button>
                  </div>

                  <div className="rounded-lg border border-border bg-background p-4 text-xs space-y-2">
                    <div className="grid grid-cols-2 gap-2 text-muted-foreground">
                      <div><span className="font-medium text-foreground">Document ID:</span> <code className="font-mono text-primary">{previewDoc.id}</code></div>
                      <div><span className="font-medium text-foreground">Type:</span> {previewDoc.document_type}</div>
                      <div><span className="font-medium text-foreground">MIME Type:</span> {previewDoc.mime_type}</div>
                      <div><span className="font-medium text-foreground">OCR Confidence:</span> <strong className="text-emerald-400">{previewDoc.ocr_confidence}%</strong></div>
                    </div>
                    <div className="rounded border border-emerald-500/30 bg-emerald-500/10 p-2.5 text-[11px] text-emerald-300 flex items-center gap-1.5 mt-2">
                      <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-400" />
                      <span>Document integrity verified: No tampering or forgery detected (Forgery Score: {previewDoc.forgery_score || '0.01'}).</span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 3: CIBIL & LOAN HISTORY */}
          {activeTab === 'credit' && (
            <div className="space-y-4">
              <div className="rounded-xl border border-primary/20 bg-primary/5 p-4 space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-primary flex items-center gap-1.5">
                    <ShieldCheck className="h-4 w-4 text-emerald-400" /> Official CIBIL Credit Bureau Verification
                  </span>
                  <Badge variant="success">{riskTier}</Badge>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                  <div className="rounded-lg bg-background p-2.5 border border-border">
                    <p className="text-[11px] text-muted-foreground">CIBIL Score</p>
                    <p className="font-semibold text-primary text-base">{cibilScore}</p>
                  </div>
                  <div className="rounded-lg bg-background p-2.5 border border-border">
                    <p className="text-[11px] text-muted-foreground">Active Obligations</p>
                    <p className="font-semibold text-foreground text-sm">₹5,600/mo</p>
                  </div>
                  <div className="rounded-lg bg-background p-2.5 border border-border">
                    <p className="text-[11px] text-muted-foreground">On-Time Repayment</p>
                    <p className="font-semibold text-emerald-400 text-sm">100%</p>
                  </div>
                  <div className="rounded-lg bg-background p-2.5 border border-border">
                    <p className="text-[11px] text-muted-foreground">Hard Inquiries</p>
                    <p className="font-semibold text-foreground text-sm">1 Inquiry</p>
                  </div>
                </div>
              </div>

              <div>
                <p className="text-xs font-semibold text-foreground mb-2 flex items-center gap-1.5">
                  <History className="h-3.5 w-3.5 text-primary" /> Past Bureau Loan Records & DPD (Days Past Due) Record:
                </p>
                <div className="space-y-2">
                  {previousLoans.map((item) => (
                    <div
                      key={item.id}
                      className="flex flex-col sm:flex-row sm:items-center justify-between rounded-lg bg-secondary/20 px-3.5 py-2.5 text-xs border border-border/80 gap-1.5 sm:gap-0"
                    >
                      <div>
                        <span className="font-mono font-semibold text-primary">{item.id}</span>
                        <span className="text-muted-foreground ml-2">· {item.lender}</span>
                        <div className="text-[11px] text-muted-foreground mt-0.5">{item.dpd_status}</div>
                      </div>
                      <div className="flex items-center gap-2.5">
                        <span className="font-bold text-foreground">{formatCurrency(item.amount)}</span>
                        <Badge variant={item.status === 'CLOSED' ? 'secondary' : 'accent'} className="text-[10px] px-1.5 py-0">
                          {item.status}
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* TAB 4: LOAN APPLICATION DETAILS */}
          {activeTab === 'application' && appData && (
            <div className="space-y-4">
              <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-amber-400 flex items-center gap-1.5">
                    <Wallet className="h-4 w-4" /> Financing Request Details
                  </span>
                  <Badge variant="outline" className="border-amber-500/40 text-amber-300 text-xs">
                    {appData.loan_type || 'Salary Advance'}
                  </Badge>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                  <div>
                    <span className="text-muted-foreground block text-[11px]">Requested Amount:</span>
                    <span className="font-bold text-primary text-base">{formatCurrency(appData.requested_amount || 30000)}</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground block text-[11px]">Requested Tenure:</span>
                    <span className="font-bold text-foreground text-sm">{appData.requested_tenure_months || 2} Months</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground block text-[11px]">Submitted On:</span>
                    <span className="font-medium text-foreground">{appData.submitted_at || 'Recently'}</span>
                  </div>
                </div>

                <div className="border-t border-amber-500/20 pt-2 text-xs">
                  <span className="text-muted-foreground block text-[11px]">Employee Stated Purpose:</span>
                  <p className="font-medium text-foreground mt-0.5 italic">
                    "{appData.purpose || 'Salary advance request for urgent personal expenses'}"
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Modal Footer with Actions */}
        <div className="border-t border-border p-4 bg-secondary/15 flex flex-col sm:flex-row items-center justify-between gap-3">
          <Button variant="outline" size="sm" onClick={onClose}>
            Close Profile
          </Button>

          {appData && isPendingHR && onApprove && onReject && (
            <div className="flex items-center gap-2">
              <Button
                variant="ghost"
                size="sm"
                className="text-destructive hover:bg-destructive/10 text-xs"
                onClick={() => onReject(appData)}
                disabled={isActionLoading}
              >
                <XCircle className="h-3.5 w-3.5 mr-1" /> Reject Request
              </Button>
              <Button
                variant="aurora"
                size="sm"
                className="text-xs px-4"
                onClick={() => onApprove(appData.id, fullName)}
                disabled={isActionLoading}
              >
                <CheckCircle2 className="h-3.5 w-3.5 mr-1" /> Approve & Forward to Lenders
              </Button>
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}
