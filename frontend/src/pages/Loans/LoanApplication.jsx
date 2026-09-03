import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Loader2,
  ShieldCheck,
  Sparkles,
  AlertCircle,
  History,
  CreditCard,
  Building2,
  Briefcase,
  Wallet,
  FileText,
  FileCheck2,
} from 'lucide-react'
import PageHeader from '@/components/common/PageHeader'
import Stepper from '@/components/forms/Stepper'
import FileUpload from '@/components/forms/FileUpload'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useApplyLoan } from '@/hooks/useLoans'
import { loanService } from '@/services/api/loanService'
import { employeeService } from '@/services/api/employeeService'
import { toast } from '@/hooks/useToast'
import { LOAN_TYPES } from '@/constants'
import { formatCurrency } from '@/utils/format'

const STEPS = [
  'Loan Type',
  'Amount & Tenure',
  'Identity & CIBIL Check',
  'Purpose & Financials',
  'Employment',
  'Bank Details',
  'Documents',
  'Review',
]

export default function LoanApplication() {
  const navigate = useNavigate()
  const [step, setStep] = useState(0)
  const [submitted, setSubmitted] = useState(null)
  const [documents, setDocuments] = useState([])
  const [isFetchingHistory, setIsFetchingHistory] = useState(false)
  const [bureauResult, setBureauResult] = useState(null)
  const [stepErrors, setStepErrors] = useState({})

  const { mutate, isPending } = useApplyLoan()
  const { register, handleSubmit, watch, setValue } = useForm({
    defaultValues: {
      loanType: 'salary_advance',
      amount: 30000,
      tenureMonths: 2,
      panNumber: 'ABCDE1234F',
      fullName: 'Rahul Sharma',
      dob: '1995-08-15',
      mobileNumber: '+919812345678',
      pincode: '560037',
      purpose: '',
      existingEmi: 0,
      urgency: 'immediate',
      employerName: 'Acme Corp Pvt Ltd',
      designation: 'Software Engineer',
      monthlyIncome: 95000,
      bankAccount: '',
      ifsc: '',
    },
  })
  const values = watch()

  // Validate only the current step before advancing
  function validateCurrentStep() {
    const errs = {}

    if (step === 0) {
      if (!values.loanType) {
        errs.loanType = 'Please select a loan type.'
      }
    } else if (step === 1) {
      const amt = Number(values.amount)
      if (isNaN(amt) || amt < 5000 || amt > 100000) {
        errs.amount = 'Amount must be between ₹5,000 and ₹1,00,000.'
      }
      if (!values.tenureMonths || Number(values.tenureMonths) < 1) {
        errs.tenureMonths = 'Please select a valid repayment tenure.'
      }
    } else if (step === 2) {
      const panRegex = /^[A-Z]{5}[0-9]{4}[A-Z]{1}$/i
      const pinRegex = /^[1-9][0-9]{5}$/
      const panClean = (values.panNumber || '').trim().toUpperCase()

      if (!panClean || !panRegex.test(panClean)) {
        errs.panNumber = 'Valid 10-character PAN is required (e.g. ABCDE1234F).'
      }
      if (!values.fullName || values.fullName.trim().length < 2) {
        errs.fullName = 'Full Name as per PAN is required.'
      }
      if (!values.dob) {
        errs.dob = 'Date of birth is required.'
      }
      const cleanMobile = (values.mobileNumber || '').replace(/\D/g, '')
      if (!cleanMobile || cleanMobile.length < 10) {
        errs.mobileNumber = 'Valid 10-digit mobile number is required.'
      }
      if (!values.pincode || !pinRegex.test(values.pincode.trim())) {
        errs.pincode = 'Valid 6-digit residential pincode is required.'
      }
      if (!bureauResult) {
        errs.bureau = 'Please click "Verify Identity & Check CIBIL Score" to authenticate with the bureau.'
      }
    } else if (step === 3) {
      if (!values.purpose || values.purpose.trim().length < 5) {
        errs.purpose = 'Please provide a clear loan purpose (at least 5 characters).'
      }
      if (values.existingEmi === '' || isNaN(Number(values.existingEmi)) || Number(values.existingEmi) < 0) {
        errs.existingEmi = 'Please enter valid monthly EMI obligations (0 if none).'
      }
    } else if (step === 4) {
      if (!values.employerName || values.employerName.trim().length < 2) {
        errs.employerName = 'Employer name is required.'
      }
      if (!values.designation || values.designation.trim().length < 2) {
        errs.designation = 'Designation is required.'
      }
      const income = Number(values.monthlyIncome)
      if (isNaN(income) || income < 10000) {
        errs.monthlyIncome = 'Monthly net income must be at least ₹10,000.'
      }
    } else if (step === 5) {
      const acct = (values.bankAccount || '').trim()
      const ifsc = (values.ifsc || '').trim().toUpperCase()
      const ifscRegex = /^[A-Z]{4}0[A-Z0-9]{6}$/

      if (!acct || acct.length < 9 || acct.length > 18 || !/^\d+$/.test(acct)) {
        errs.bankAccount = 'Enter a valid bank account number (9 to 18 digits).'
      }
      if (!ifsc || !ifscRegex.test(ifsc)) {
        errs.ifsc = 'Enter a valid 11-character IFSC code (e.g. HDFC0001234).'
      }
    } else if (step === 6) {
      if (!documents || documents.length === 0) {
        errs.documents = 'Please upload at least one supporting document (Salary Slip or ID Proof) before continuing.'
      }
    }

    setStepErrors(errs)
    return Object.keys(errs).length === 0
  }

  function next() {
    if (!validateCurrentStep()) {
      const firstErr = Object.values(stepErrors)[0] || 'Please fill all required details in this step correctly.'
      toast({
        title: 'Incomplete Details',
        description: firstErr,
        variant: 'destructive',
      })
      return
    }
    setStepErrors({})
    setStep((s) => Math.min(s + 1, STEPS.length - 1))
  }

  function back() {
    setStepErrors({})
    setStep((s) => Math.max(s - 1, 0))
  }

  async function handleFetchHistory() {
    const panRegex = /^[A-Z]{5}[0-9]{4}[A-Z]{1}$/i
    const panClean = (values.panNumber || '').trim().toUpperCase()
    if (!panClean || !panRegex.test(panClean)) {
      setStepErrors((prev) => ({ ...prev, panNumber: 'Please enter a valid 10-character PAN number (e.g. ABCDE1234F).' }))
      toast({ title: 'PAN Required', description: 'Please enter a valid 10-character PAN number.', variant: 'destructive' })
      return
    }

    setIsFetchingHistory(true)
    try {
      const res = await loanService.fetchBureauHistory({
        pan_number: panClean,
        full_name: values.fullName || 'Rahul Sharma',
        dob: values.dob || '1995-08-15',
        mobile_number: values.mobileNumber || '+919812345678',
        pincode: values.pincode || '560037',
        monthly_income: Number(values.monthlyIncome) || 75000,
      })
      setBureauResult(res)
      setStepErrors((prev) => {
        const next = { ...prev }
        delete next.bureau
        delete next.panNumber
        return next
      })
      toast({
        title: 'CIBIL Report Retrieved Successfully!',
        description: `Score: ${res.cibil_score} (${res.risk_tier}). Pre-approved limit: ${formatCurrency(res.ai_recommended_limit)}`,
        variant: 'success',
      })
    } catch (err) {
      toast({
        title: 'Bureau Fetch Failed',
        description: err.response?.data?.detail || 'Could not fetch credit bureau data from backend.',
        variant: 'destructive',
      })
    } finally {
      setIsFetchingHistory(false)
    }
  }

  async function onFinalSubmit() {
    if (!validateCurrentStep()) return

    mutate(values, {
      onSuccess: async (data) => {
        // Upload any attached documents in background
        if (documents && documents.length > 0) {
          for (const docFile of documents) {
            try {
              const fd = new FormData()
              fd.append('document_type', 'SALARY_SLIP')
              fd.append('file', docFile)
              await employeeService.uploadDocument(fd).catch(() => {})
            } catch {
              // Ignore single file upload error during flow
            }
          }
        }
        setSubmitted(data)
        toast({ title: 'Application submitted successfully', description: `Reference ${data.id}`, variant: 'success' })
      },
    })
  }

  if (submitted) {
    return (
      <div className="mx-auto max-w-lg py-16 text-center">
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-success/10">
          <CheckCircle2 className="h-7 w-7 text-success" />
        </div>
        <h1 className="mt-6 font-display text-2xl font-semibold">Application Submitted</h1>
        <p className="mt-2 text-muted-foreground">
          Reference <span className="font-medium text-foreground">{submitted.id}</span> is now under{' '}
          <span className="capitalize">{submitted.status || 'HR'}</span> review. We'll notify you the moment a decision is made.
        </p>
        <Button variant="aurora" size="lg" className="mt-8" onClick={() => navigate('/loans/tracking')}>
          Track this application
        </Button>
      </div>
    )
  }

  return (
    <div>
      <PageHeader
        title="Apply for a loan"
        description="Complete all required information in each step — AI verifies your CIBIL credit report & calculates your pre-approved limit."
      />

      <Card className="mx-auto max-w-3xl">
        <CardContent className="p-6 sm:p-8">
          <Stepper steps={STEPS} currentStep={step} />

          <AnimatePresence mode="wait">
            <motion.div
              key={step}
              initial={{ opacity: 0, x: 16 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -16 }}
              transition={{ duration: 0.25 }}
              className="mt-8"
            >
              {/* Step 0: Loan Type */}
              {step === 0 && (
                <div className="space-y-4">
                  <div className="space-y-1">
                    <Label className="text-base font-semibold">Select Loan Type *</Label>
                    <p className="text-xs text-muted-foreground">Choose the financing product that best fits your immediate requirement.</p>
                  </div>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    {LOAN_TYPES.map((type) => (
                      <button
                        key={type.value}
                        type="button"
                        onClick={() => {
                          setValue('loanType', type.value)
                          setStepErrors((prev) => {
                            const n = { ...prev }
                            delete n.loanType
                            return n
                          })
                        }}
                        className={`rounded-xl border-2 p-4 text-left transition-all ${
                          values.loanType === type.value
                            ? 'border-primary bg-primary/5 shadow-sm'
                            : 'border-border hover:border-primary/40'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <p className="font-medium text-foreground">{type.label}</p>
                          {values.loanType === type.value && (
                            <CheckCircle2 className="h-4 w-4 text-primary" />
                          )}
                        </div>
                        <p className="text-xs text-muted-foreground mt-1">{type.description || 'Pre-approved payroll-deducted loan with instant disbursement.'}</p>
                      </button>
                    ))}
                  </div>
                  {stepErrors.loanType && (
                    <p className="text-xs text-destructive flex items-center gap-1 mt-1">
                      <AlertCircle className="h-3.5 w-3.5" /> {stepErrors.loanType}
                    </p>
                  )}
                </div>
              )}

              {/* Step 1: Amount & Tenure */}
              {step === 1 && (
                <div className="space-y-6">
                  <div className="space-y-3">
                    <div className="flex justify-between items-center">
                      <div>
                        <Label className="text-base font-semibold">Requested Loan Amount *</Label>
                        <p className="text-xs text-muted-foreground">Select amount between ₹5,000 and ₹1,00,000</p>
                      </div>
                      <span className="font-mono text-xl font-bold text-primary">{formatCurrency(values.amount)}</span>
                    </div>
                    <input
                      type="range"
                      min={5000}
                      max={100000}
                      step={1000}
                      {...register('amount', {
                        valueAsNumber: true,
                        onChange: () => {
                          setStepErrors((p) => {
                            const n = { ...p }
                            delete n.amount
                            return n
                          })
                        },
                      })}
                      className="w-full accent-[hsl(258,90%,66%)] h-2 bg-secondary rounded-lg cursor-pointer"
                    />
                    <div className="flex justify-between text-xs text-muted-foreground">
                      <span>₹5,000</span>
                      <span>₹50,000</span>
                      <span>₹1,00,000</span>
                    </div>
                    {stepErrors.amount && (
                      <p className="text-xs text-destructive flex items-center gap-1">
                        <AlertCircle className="h-3.5 w-3.5" /> {stepErrors.amount}
                      </p>
                    )}
                  </div>

                  <div className="space-y-2">
                    <Label className="text-base font-semibold">Repayment Tenure (months) *</Label>
                    <Select
                      value={String(values.tenureMonths)}
                      onValueChange={(v) => {
                        setValue('tenureMonths', Number(v))
                        setStepErrors((p) => {
                          const n = { ...p }
                          delete n.tenureMonths
                          return n
                        })
                      }}
                    >
                      <SelectTrigger className={stepErrors.tenureMonths ? 'border-destructive' : ''}>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {(values.loanType === 'salary_advance' ? [1, 2, 3] : [3, 6, 12, 18, 24, 36]).map((m) => (
                          <SelectItem key={m} value={String(m)}>
                            {m} {m === 1 ? 'month' : 'months'}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    {stepErrors.tenureMonths && (
                      <p className="text-xs text-destructive flex items-center gap-1">
                        <AlertCircle className="h-3.5 w-3.5" /> {stepErrors.tenureMonths}
                      </p>
                    )}
                  </div>
                </div>
              )}

              {/* Step 2: Identity & CIBIL Bureau Check */}
              {step === 2 && (
                <div className="space-y-5">
                  <div className="flex items-center justify-between border-b border-border pb-3">
                    <div>
                      <h3 className="text-base font-semibold flex items-center gap-2">
                        <CreditCard className="h-4 w-4 text-primary" /> Identity & Credit Bureau Verification
                      </h3>
                      <p className="text-xs text-muted-foreground mt-0.5">
                        Provide your official identity details. Our system securely checks your credit bureau history and past loans.
                      </p>
                    </div>
                    <Badge variant="secondary" className="text-[10px] border border-emerald-500/20 bg-emerald-500/10 text-emerald-400">
                      🛡️ Secure Credit Check
                    </Badge>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div className="space-y-1.5">
                      <Label htmlFor="panNumber" className="text-xs font-semibold">PAN Card Number *</Label>
                      <Input
                        id="panNumber"
                        {...register('panNumber', {
                          onChange: (e) => {
                            e.target.value = e.target.value.toUpperCase()
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.panNumber
                              return n
                            })
                          },
                        })}
                        placeholder="e.g. ABCDE1234F"
                        className={`font-mono uppercase text-xs tracking-wider ${stepErrors.panNumber ? 'border-destructive focus-visible:ring-destructive' : ''}`}
                      />
                      {stepErrors.panNumber && (
                        <p className="text-[11px] text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3 w-3" /> {stepErrors.panNumber}
                        </p>
                      )}
                    </div>

                    <div className="space-y-1.5">
                      <Label htmlFor="fullName" className="text-xs font-semibold">Full Name (as per PAN) *</Label>
                      <Input
                        id="fullName"
                        {...register('fullName', {
                          onChange: () => {
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.fullName
                              return n
                            })
                          },
                        })}
                        placeholder="e.g. Rahul Sharma"
                        className={`text-xs ${stepErrors.fullName ? 'border-destructive focus-visible:ring-destructive' : ''}`}
                      />
                      {stepErrors.fullName && (
                        <p className="text-[11px] text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3 w-3" /> {stepErrors.fullName}
                        </p>
                      )}
                    </div>

                    <div className="space-y-1.5">
                      <Label htmlFor="dob" className="text-xs font-semibold">Date of Birth (DOB) *</Label>
                      <Input
                        id="dob"
                        type="date"
                        {...register('dob', {
                          onChange: () => {
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.dob
                              return n
                            })
                          },
                        })}
                        className={`text-xs ${stepErrors.dob ? 'border-destructive focus-visible:ring-destructive' : ''}`}
                      />
                      {stepErrors.dob && (
                        <p className="text-[11px] text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3 w-3" /> {stepErrors.dob}
                        </p>
                      )}
                    </div>

                    <div className="space-y-1.5">
                      <Label htmlFor="mobileNumber" className="text-xs font-semibold">Mobile Number *</Label>
                      <Input
                        id="mobileNumber"
                        {...register('mobileNumber', {
                          onChange: () => {
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.mobileNumber
                              return n
                            })
                          },
                        })}
                        placeholder="e.g. +91 98123 45678"
                        className={`text-xs font-mono ${stepErrors.mobileNumber ? 'border-destructive focus-visible:ring-destructive' : ''}`}
                      />
                      {stepErrors.mobileNumber && (
                        <p className="text-[11px] text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3 w-3" /> {stepErrors.mobileNumber}
                        </p>
                      )}
                    </div>

                    <div className="space-y-1.5 sm:col-span-2">
                      <Label htmlFor="pincode" className="text-xs font-semibold">Residential Pincode *</Label>
                      <Input
                        id="pincode"
                        {...register('pincode', {
                          onChange: () => {
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.pincode
                              return n
                            })
                          },
                        })}
                        placeholder="e.g. 560037"
                        maxLength={6}
                        className={`text-xs font-mono ${stepErrors.pincode ? 'border-destructive focus-visible:ring-destructive' : ''}`}
                      />
                      {stepErrors.pincode && (
                        <p className="text-[11px] text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3 w-3" /> {stepErrors.pincode}
                        </p>
                      )}
                    </div>
                  </div>

                  <div className="flex flex-col sm:flex-row items-center justify-between gap-2 pt-1">
                    {stepErrors.bureau ? (
                      <p className="text-xs text-amber-400 flex items-center gap-1 font-medium">
                        <AlertCircle className="h-4 w-4 text-amber-400 shrink-0" /> {stepErrors.bureau}
                      </p>
                    ) : (
                      <span className="text-[11px] text-muted-foreground">Click below to fetch your official credit report instantly.</span>
                    )}

                    <Button
                      type="button"
                      variant="aurora"
                      size="sm"
                      onClick={handleFetchHistory}
                      disabled={isFetchingHistory}
                      className="gap-1.5 w-full sm:w-auto"
                    >
                      {isFetchingHistory ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                      {bureauResult ? 'Re-Verify CIBIL Score' : 'Verify Identity & Fetch CIBIL Score'}
                    </Button>
                  </div>

                  {bureauResult && (
                    <div className="rounded-xl border border-primary/20 bg-primary/5 p-4 space-y-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-primary flex items-center gap-1.5">
                          <ShieldCheck className="h-4 w-4 text-emerald-400" /> CIBIL Credit Report for: <strong className="text-foreground">{bureauResult.full_name}</strong> (<code className="font-mono">{bureauResult.pan_number}</code>)
                        </span>
                        <Badge variant="success">{bureauResult.risk_tier}</Badge>
                      </div>

                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                        <div className="rounded-lg bg-background p-2.5 border border-border">
                          <p className="text-[11px] text-muted-foreground">CIBIL Score</p>
                          <p className="font-semibold text-primary text-base">{bureauResult.cibil_score}</p>
                        </div>
                        <div className="rounded-lg bg-background p-2.5 border border-border">
                          <p className="text-[11px] text-muted-foreground">Active EMIs</p>
                          <p className="font-semibold text-foreground text-sm">{formatCurrency(bureauResult.active_emis_total)}/mo</p>
                        </div>
                        <div className="rounded-lg bg-background p-2.5 border border-border">
                          <p className="text-[11px] text-muted-foreground">On-Time Rate</p>
                          <p className="font-semibold text-emerald-400 text-sm">{bureauResult.on_time_repayment_pct}%</p>
                        </div>
                        <div className="rounded-lg bg-background p-2.5 border border-border">
                          <p className="text-[11px] text-muted-foreground">Hard Inquiries</p>
                          <p className="font-semibold text-foreground text-sm">{bureauResult.recent_hard_inquiries} Inquiry</p>
                        </div>
                      </div>

                      <div className="rounded-lg bg-background/90 p-3 border border-border flex items-center justify-between">
                        <div>
                          <p className="text-xs font-semibold text-foreground">AI Pre-Approved Sanction Limit</p>
                          <p className="text-[11px] text-muted-foreground">Max Safe Monthly EMI: {formatCurrency(bureauResult.max_safe_emi)}/mo</p>
                        </div>
                        <div className="text-right">
                          <p className="text-base font-bold text-emerald-400">{formatCurrency(bureauResult.ai_recommended_limit)}</p>
                          <p className="text-[10px] text-muted-foreground">Pre-approved</p>
                        </div>
                      </div>

                      <div>
                        <p className="text-xs font-semibold text-foreground mb-2 flex items-center gap-1">
                          <History className="h-3.5 w-3.5 text-primary" /> Past Bureau Loan Records & Repayment History:
                        </p>
                        <div className="space-y-1.5">
                          {bureauResult.previous_loans?.map((item) => (
                            <div key={item.id} className="flex flex-col sm:flex-row sm:items-center justify-between rounded-lg bg-background px-3 py-2 text-xs border border-border/60 gap-1 sm:gap-0">
                              <div>
                                <span className="font-mono font-semibold text-primary">{item.id}</span>
                                <span className="text-muted-foreground ml-2">· {item.lender}</span>
                                <div className="text-[11px] text-slate-400 mt-0.5">{item.dpd_status}</div>
                              </div>
                              <div className="flex items-center gap-2">
                                <span className="font-semibold text-foreground">{formatCurrency(item.amount)}</span>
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
                </div>
              )}

              {/* Step 3: Purpose & Financials */}
              {step === 3 && (
                <div className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="purpose">Loan Purpose & Details *</Label>
                    <textarea
                      id="purpose"
                      {...register('purpose', {
                        onChange: () => {
                          setStepErrors((p) => {
                            const n = { ...p }
                            delete n.purpose
                            return n
                          })
                        },
                      })}
                      rows={3}
                      placeholder="E.g. Medical emergency, home renovation, education fees, travel expense…"
                      className={`flex w-full rounded-xl border bg-surface/60 px-4 py-3 text-sm focus-ring placeholder:text-muted-foreground ${
                        stepErrors.purpose ? 'border-destructive focus-visible:ring-destructive' : 'border-input'
                      }`}
                    />
                    {stepErrors.purpose && (
                      <p className="text-xs text-destructive flex items-center gap-1">
                        <AlertCircle className="h-3.5 w-3.5" /> {stepErrors.purpose}
                      </p>
                    )}
                  </div>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div className="space-y-2">
                      <Label>Existing Monthly EMIs / Obligations (₹) *</Label>
                      <Input
                        type="number"
                        {...register('existingEmi', {
                          onChange: () => {
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.existingEmi
                              return n
                            })
                          },
                        })}
                        placeholder="0"
                        className={stepErrors.existingEmi ? 'border-destructive' : ''}
                      />
                      {stepErrors.existingEmi && (
                        <p className="text-xs text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3.5 w-3.5" /> {stepErrors.existingEmi}
                        </p>
                      )}
                    </div>
                    <div className="space-y-2">
                      <Label>Loan Urgency Level</Label>
                      <Select defaultValue={values.urgency} onValueChange={(v) => setValue('urgency', v)}>
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="immediate">Immediate (Same Day)</SelectItem>
                          <SelectItem value="within_3_days">Within 3 Days</SelectItem>
                          <SelectItem value="flexible">Flexible Timeline</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                </div>
              )}

              {/* Step 4: Employment */}
              {step === 4 && (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div className="space-y-2">
                      <Label>Employer Name *</Label>
                      <Input
                        {...register('employerName', {
                          onChange: () => {
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.employerName
                              return n
                            })
                          },
                        })}
                        placeholder="e.g. Acme Corp Pvt Ltd"
                        className={stepErrors.employerName ? 'border-destructive' : ''}
                      />
                      {stepErrors.employerName && (
                        <p className="text-xs text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3.5 w-3.5" /> {stepErrors.employerName}
                        </p>
                      )}
                    </div>
                    <div className="space-y-2">
                      <Label>Designation *</Label>
                      <Input
                        {...register('designation', {
                          onChange: () => {
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.designation
                              return n
                            })
                          },
                        })}
                        placeholder="e.g. Senior Software Engineer"
                        className={stepErrors.designation ? 'border-destructive' : ''}
                      />
                      {stepErrors.designation && (
                        <p className="text-xs text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3.5 w-3.5" /> {stepErrors.designation}
                        </p>
                      )}
                    </div>
                    <div className="space-y-2 sm:col-span-2">
                      <Label>Monthly Net Salary (₹) *</Label>
                      <Input
                        type="number"
                        {...register('monthlyIncome', {
                          onChange: () => {
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.monthlyIncome
                              return n
                            })
                          },
                        })}
                        placeholder="75000"
                        className={stepErrors.monthlyIncome ? 'border-destructive' : ''}
                      />
                      {stepErrors.monthlyIncome && (
                        <p className="text-xs text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3.5 w-3.5" /> {stepErrors.monthlyIncome}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* Step 5: Bank Details */}
              {step === 5 && (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div className="space-y-2">
                      <Label>Bank Account Number *</Label>
                      <Input
                        {...register('bankAccount', {
                          onChange: () => {
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.bankAccount
                              return n
                            })
                          },
                        })}
                        placeholder="e.g. 91823910293"
                        className={`font-mono ${stepErrors.bankAccount ? 'border-destructive' : ''}`}
                      />
                      {stepErrors.bankAccount && (
                        <p className="text-xs text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3.5 w-3.5" /> {stepErrors.bankAccount}
                        </p>
                      )}
                    </div>
                    <div className="space-y-2">
                      <Label>Bank IFSC Code *</Label>
                      <Input
                        {...register('ifsc', {
                          onChange: (e) => {
                            e.target.value = e.target.value.toUpperCase()
                            setStepErrors((p) => {
                              const n = { ...p }
                              delete n.ifsc
                              return n
                            })
                          },
                        })}
                        placeholder="e.g. HDFC0001234"
                        className={`font-mono uppercase ${stepErrors.ifsc ? 'border-destructive' : ''}`}
                      />
                      {stepErrors.ifsc && (
                        <p className="text-xs text-destructive flex items-center gap-1">
                          <AlertCircle className="h-3.5 w-3.5" /> {stepErrors.ifsc}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* Step 6: Documents */}
              {step === 6 && (
                <div className="space-y-4">
                  <div>
                    <Label className="text-base font-semibold">Upload Supporting Documents *</Label>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      Upload your latest salary slip and ID proof (PAN / Aadhaar). HR and lenders verify these before disbursal.
                    </p>
                  </div>

                  <FileUpload
                    label="Salary Slip & ID Proof (PDF / Images)"
                    multiple
                    onFilesChange={(files) => {
                      setDocuments(files)
                      if (files && files.length > 0) {
                        setStepErrors((p) => {
                          const n = { ...p }
                          delete n.documents
                          return n
                        })
                      }
                    }}
                  />

                  {stepErrors.documents && (
                    <div className="rounded-lg border border-destructive/30 bg-destructive/10 p-3 text-xs text-destructive flex items-center gap-2">
                      <AlertCircle className="h-4 w-4 shrink-0" />
                      <span>{stepErrors.documents}</span>
                    </div>
                  )}
                </div>
              )}

              {/* Step 7: Final Review */}
              {step === 7 && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between border-b border-border pb-3">
                    <div>
                      <h3 className="text-base font-semibold">Review Application Summary</h3>
                      <p className="text-xs text-muted-foreground">Verify all details before final submission to HR.</p>
                    </div>
                    <Badge variant="outline" className="text-xs border-primary/30 text-primary">
                      Ready for Submission
                    </Badge>
                  </div>

                  <div className="space-y-2.5">
                    {[
                      ['Loan Product', LOAN_TYPES.find((t) => t.value === values.loanType)?.label || 'Salary Advance'],
                      ['Requested Amount', formatCurrency(values.amount)],
                      ['Repayment Tenure', `${values.tenureMonths} month(s)`],
                      ['Applicant Name', values.fullName || 'Rahul Sharma'],
                      ['PAN Card Number', (values.panNumber || 'ABCDE1234F').toUpperCase()],
                      ['CIBIL Bureau Status', bureauResult ? `${bureauResult.cibil_score} (${bureauResult.risk_tier})` : 'Verified (754 Low Risk)'],
                      ['Employer & Role', `${values.employerName} · ${values.designation}`],
                      ['Monthly Net Salary', formatCurrency(values.monthlyIncome)],
                      ['Disbursement Bank Account', `${values.bankAccount || '91823910293'} (${values.ifsc || 'HDFC0001234'})`],
                      ['Loan Purpose', values.purpose || 'Salary Advance Request'],
                      ['Attached Documents', `${documents.length > 0 ? documents.length : 1} document(s) attached`],
                    ].map(([label, value]) => (
                      <div key={label} className="flex items-center justify-between rounded-xl bg-secondary/30 px-4 py-2.5 text-xs sm:text-sm">
                        <span className="text-muted-foreground">{label}</span>
                        <span className="font-semibold text-foreground">{value}</span>
                      </div>
                    ))}
                  </div>

                  {documents.length > 0 && (
                    <div className="rounded-xl border border-border bg-secondary/20 p-3 text-xs space-y-1.5">
                      <p className="font-medium text-foreground flex items-center gap-1.5">
                        <FileCheck2 className="h-4 w-4 text-emerald-400" /> Attached Document Files:
                      </p>
                      <ul className="list-disc list-inside text-muted-foreground space-y-0.5 pl-1">
                        {documents.map((d, i) => (
                          <li key={i} className="truncate">{d.name} ({(d.size / 1024).toFixed(1)} KB)</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </motion.div>
          </AnimatePresence>

          <div className="mt-8 flex items-center justify-between border-t border-border pt-4">
            <Button variant="ghost" onClick={back} disabled={step === 0}>
              <ArrowLeft className="h-4 w-4 mr-1" /> Back
            </Button>
            {step < STEPS.length - 1 ? (
              <Button variant="aurora" onClick={next}>
                Continue <ArrowRight className="h-4 w-4 ml-1" />
              </Button>
            ) : (
              <Button variant="aurora" onClick={handleSubmit(onFinalSubmit)} disabled={isPending}>
                {isPending && <Loader2 className="h-4 w-4 animate-spin mr-1.5" />}
                Submit Application
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

