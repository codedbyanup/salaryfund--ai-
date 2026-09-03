import React, { useState, useEffect } from 'react'
import {
  FileSignature,
  ShieldCheck,
  CheckCircle2,
  Clock,
  Building2,
  AlertTriangle,
  FileCheck,
  Lock,
  ArrowRight,
  Info,
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import { toast } from '@/hooks/useToast'
import { loanService } from '@/services/api/loanService'

export default function MandateSigningCard({ applicationId, offer, onMandateStatusChange }) {
  const [mandate, setMandate] = useState(null)
  const [loading, setLoading] = useState(true)
  const [signatureName, setSignatureName] = useState('')
  const [consentAcknowledged, setConsentAcknowledged] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (applicationId) {
      loadMandate()
    }
  }, [applicationId])

  async function loadMandate() {
    try {
      setLoading(true)
      const data = await loanService.getMandate(applicationId)
      setMandate(data)
      if (data?.employee_signature_name) {
        setSignatureName(data.employee_signature_name)
      }
      if (onMandateStatusChange) {
        onMandateStatusChange(data)
      }
    } catch (err) {
      console.warn('Mandate not yet loaded or initialized:', err)
    } finally {
      setLoading(false)
    }
  }

  async function handleSignMandate(e) {
    e.preventDefault()
    if (!signatureName.trim()) {
      toast({
        title: 'Signature Required',
        description: 'Please type your full legal name to digitally sign the mandate.',
        variant: 'destructive',
      })
      return
    }

    if (!consentAcknowledged) {
      toast({
        title: 'Consent Required',
        description: 'You must acknowledge and accept salary deductions to sign.',
        variant: 'destructive',
      })
      return
    }

    try {
      setSubmitting(true)
      const res = await loanService.signMandate(applicationId, {
        signature_name: signatureName.trim(),
        consent_acknowledged: true,
      })
      setMandate(res)
      toast({
        title: 'Mandate Signed Successfully',
        description: 'Your payroll deduction mandate has been submitted to your employer HR for verification.',
        variant: 'success',
      })
      if (onMandateStatusChange) {
        onMandateStatusChange(res)
      }
    } catch (err) {
      toast({
        title: 'Signature Failed',
        description: err.response?.data?.detail || 'Could not sign mandate.',
        variant: 'destructive',
      })
    } finally {
      setSubmitting(false)
    }
  }

  const emiAmount = Number(offer?.monthly_emi || mandate?.monthly_emi_amount || 0)
  const tenure = offer?.tenure_months || mandate?.tenure_months || 12
  const totalRepayment = Number(offer?.total_repayment_amount || mandate?.total_deduction_amount || (emiAmount * tenure))

  if (loading && !mandate) {
    return (
      <Card className="animate-pulse border-indigo-200 dark:border-indigo-900">
        <CardContent className="p-6">
          <div className="h-6 bg-slate-200 dark:bg-slate-800 rounded w-1/3 mb-4"></div>
          <div className="h-20 bg-slate-100 dark:bg-slate-900 rounded mb-4"></div>
          <div className="h-10 bg-slate-200 dark:bg-slate-800 rounded w-full"></div>
        </CardContent>
      </Card>
    )
  }

  // State 1: Mandate Verified by Employer -> Ready for Instant Disbursement!
  if (mandate?.is_verified_by_employer) {
    return (
      <Card className="border-emerald-200 dark:border-emerald-800 bg-gradient-to-br from-emerald-50/60 to-white dark:from-emerald-950/20 dark:to-slate-900 shadow-md">
        <CardHeader className="pb-3 border-b border-emerald-100 dark:border-emerald-900/50">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2.5 bg-emerald-600 text-white rounded-xl shadow-sm">
                <CheckCircle2 className="w-5 h-5" />
              </div>
              <div>
                <CardTitle className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  Payroll Mandate Verified & Active
                  <Badge className="bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300 hover:bg-emerald-100">
                    Ready to Disburse
                  </Badge>
                </CardTitle>
                <CardDescription className="text-xs">
                  Mandate Ref: <span className="font-mono font-medium">{mandate.mandate_reference_id}</span>
                </CardDescription>
              </div>
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-4 space-y-3">
          <div className="p-3.5 bg-emerald-50/80 dark:bg-emerald-950/40 rounded-lg text-xs border border-emerald-200/60 dark:border-emerald-800/40 space-y-1.5">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Verified By Employer:</span>
              <span className="font-semibold text-emerald-900 dark:text-emerald-200">Active in {mandate.payroll_system_name || 'Company Payroll'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Payroll Deduction Code:</span>
              <span className="font-mono font-medium text-emerald-900 dark:text-emerald-200">{mandate.payroll_deduction_code || 'AUTODED-SF'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">First Deduction Cycle:</span>
              <span className="font-semibold text-emerald-900 dark:text-emerald-200">{mandate.deduction_start_month || 'Next Salary Cycle'}</span>
            </div>
          </div>
          <p className="text-xs text-muted-foreground text-center">
            Your lender has been authorized to disburse the funds directly to your verified bank account.
          </p>
        </CardContent>
      </Card>
    )
  }

  // State 2: Employee Signed, Waiting for Employer HR Verification
  if (mandate?.is_signed_by_employee) {
    return (
      <Card className="border-amber-200 dark:border-amber-800 bg-gradient-to-br from-amber-50/50 to-white dark:from-amber-950/20 dark:to-slate-900 shadow-md">
        <CardHeader className="pb-3 border-b border-amber-100 dark:border-amber-900/40">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2.5 bg-amber-500 text-white rounded-xl shadow-sm animate-pulse">
                <Clock className="w-5 h-5" />
              </div>
              <div>
                <CardTitle className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  Awaiting Employer Payroll Verification
                  <Badge variant="outline" className="border-amber-400 text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/50">
                    Step 2 of 2
                  </Badge>
                </CardTitle>
                <CardDescription className="text-xs">
                  Mandate Ref: <span className="font-mono font-medium">{mandate.mandate_reference_id}</span>
                </CardDescription>
              </div>
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-4 space-y-3">
          <div className="p-3.5 bg-slate-50 dark:bg-slate-900 rounded-lg text-xs space-y-2 border">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Digital Signature:</span>
              <span className="font-bold text-slate-900 dark:text-white font-mono">{mandate.employee_signature_name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Signed On:</span>
              <span className="font-medium text-slate-700 dark:text-slate-300">
                {mandate.employee_signed_at ? new Date(mandate.employee_signed_at).toLocaleString() : 'Just now'}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Monthly Salary Deduction:</span>
              <span className="font-bold text-indigo-600 dark:text-indigo-400">₹{emiAmount.toLocaleString('en-IN')}/mo</span>
            </div>
          </div>

          <div className="p-3 bg-amber-50/80 dark:bg-amber-950/40 rounded-lg border border-amber-200/80 dark:border-amber-800/40 flex items-start gap-2.5 text-xs text-amber-900 dark:text-amber-200">
            <Info className="w-4 h-4 mt-0.5 shrink-0 text-amber-600" />
            <div>
              <p className="font-semibold">Mandate-First Disbursement Protocol Active:</p>
              <p className="mt-0.5 text-amber-800 dark:text-amber-300">
                Your employer HR has been notified to verify this deduction in your company's payroll system (Keka / ADP / Zoho). As soon as HR clicks verify, your loan will be automatically disbursed.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    )
  }

  // State 3: Employee Needs to Sign Mandate
  return (
    <Card className="border-indigo-200 dark:border-indigo-800 shadow-lg">
      <CardHeader className="bg-gradient-to-r from-indigo-50/80 via-indigo-50/40 to-transparent dark:from-indigo-950/40 dark:via-indigo-950/20 dark:to-transparent border-b border-indigo-100 dark:border-indigo-900/50 pb-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-indigo-600 text-white rounded-xl shadow-md">
            <FileSignature className="w-5 h-5" />
          </div>
          <div>
            <CardTitle className="text-base font-bold text-slate-900 dark:text-white">
              Sign Payroll Deduction Mandate
            </CardTitle>
            <CardDescription className="text-xs">
              Required by Mandate-First Disbursement protocol before funds can be released
            </CardDescription>
          </div>
        </div>
      </CardHeader>

      <CardContent className="pt-5 space-y-4">
        {/* Mandate Summary */}
        <div className="p-4 bg-slate-50 dark:bg-slate-900 rounded-xl border border-slate-200/80 dark:border-slate-800 space-y-2 text-sm">
          <div className="flex justify-between items-center pb-2 border-b border-slate-200 dark:border-slate-800">
            <span className="text-xs text-muted-foreground font-medium">Monthly Deduction (EMI)</span>
            <span className="text-base font-bold text-indigo-600 dark:text-indigo-400">
              ₹{emiAmount.toLocaleString('en-IN')}<span className="text-xs font-normal text-muted-foreground">/month</span>
            </span>
          </div>
          <div className="flex justify-between items-center text-xs">
            <span className="text-muted-foreground">Tenure / Duration</span>
            <span className="font-semibold">{tenure} Months</span>
          </div>
          <div className="flex justify-between items-center text-xs">
            <span className="text-muted-foreground">Total Deduction Amount</span>
            <span className="font-semibold">₹{totalRepayment.toLocaleString('en-IN')}</span>
          </div>
          <div className="flex justify-between items-center text-xs">
            <span className="text-muted-foreground">Repayment Mode</span>
            <span className="font-semibold text-emerald-600 dark:text-emerald-400 flex items-center gap-1">
              <Building2 className="w-3.5 h-3.5" /> Automated Payroll Salary Deduction
            </span>
          </div>
        </div>

        {/* Security Rule Explanation */}
        <div className="p-3 bg-indigo-50/60 dark:bg-indigo-950/30 rounded-lg border border-indigo-200/60 dark:border-indigo-800/40 flex items-start gap-2.5 text-xs text-indigo-900 dark:text-indigo-200">
          <ShieldCheck className="w-4 h-4 mt-0.5 shrink-0 text-indigo-600" />
          <span>
            <b>Mandate Protection Rule:</b> Once you sign, your employer HR confirms the deduction schedule in their payroll system, unlocking instant fund transfer to your bank account.
          </span>
        </div>

        {/* Signature Form */}
        <form onSubmit={handleSignMandate} className="space-y-3.5 pt-1">
          <div>
            <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
              Full Legal Name (Digital Signature)
            </label>
            <Input
              type="text"
              placeholder="e.g. Rahul Sharma"
              value={signatureName}
              onChange={(e) => setSignatureName(e.target.value)}
              className="font-medium"
              required
            />
          </div>

          <div className="flex items-start gap-2.5 pt-1">
            <Checkbox
              id="consent-check"
              checked={consentAcknowledged}
              onCheckedChange={setConsentAcknowledged}
              className="mt-0.5"
            />
            <label
              htmlFor="consent-check"
              className="text-xs text-muted-foreground leading-relaxed cursor-pointer select-none"
            >
              I irrevocably authorize my employer to deduct <b>₹{emiAmount.toLocaleString('en-IN')}</b> each month from my salary and remit it to the lending partner until all {tenure} installments are settled.
            </label>
          </div>

          <Button
            type="submit"
            disabled={submitting || !signatureName.trim() || !consentAcknowledged}
            className="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-2.5 shadow-md shadow-indigo-200 dark:shadow-none"
          >
            {submitting ? (
              <span className="flex items-center gap-2">
                <Clock className="w-4 h-4 animate-spin" /> Digitally Signing Mandate...
              </span>
            ) : (
              <span className="flex items-center gap-2">
                <FileSignature className="w-4 h-4" /> Sign & Submit Mandate to Employer
              </span>
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}
