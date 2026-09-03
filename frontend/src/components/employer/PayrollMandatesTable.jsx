import React, { useState, useEffect } from 'react'
import {
  FileCheck,
  Building2,
  CheckCircle2,
  XCircle,
  Clock,
  ShieldCheck,
  AlertCircle,
  FileSignature,
  ArrowUpRight,
  Search,
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from '@/components/ui/dialog'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { employerService } from '@/services/api/employerService'
import { toast } from '@/hooks/useToast'

export default function PayrollMandatesTable({ onMandateVerified }) {
  const [mandates, setMandates] = useState([])
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')

  // Verification Modal State
  const [selectedMandate, setSelectedMandate] = useState(null)
  const [verifyModalOpen, setVerifyModalOpen] = useState(false)
  const [payrollSystem, setPayrollSystem] = useState('Keka')
  const [deductionCode, setDeductionCode] = useState('DED-SALADV-2026')
  const [startMonth, setStartMonth] = useState('Oct 2026')
  const [verificationNotes, setVerificationNotes] = useState('')
  const [submitting, setSubmitting] = useState(false)

  // Rejection Modal State
  const [rejectModalOpen, setRejectModalOpen] = useState(false)
  const [rejectionReason, setRejectionReason] = useState('')

  useEffect(() => {
    loadPendingMandates()
  }, [])

  async function loadPendingMandates() {
    try {
      setLoading(true)
      const data = await employerService.getPendingMandates()
      setMandates(data || [])
    } catch (err) {
      console.warn('Failed to load pending employer mandates:', err)
      setMandates([])
    } finally {
      setLoading(false)
    }
  }

  function openVerifyModal(mandate) {
    setSelectedMandate(mandate)
    setDeductionCode(`DED-SF-${mandate.employee_code || mandate.mandate_reference_id.slice(-6)}`)
    setVerifyModalOpen(true)
  }

  function openRejectModal(mandate) {
    setSelectedMandate(mandate)
    setRejectionReason('')
    setRejectModalOpen(true)
  }

  async function handleVerifySubmit() {
    if (!selectedMandate) return
    if (!deductionCode.trim()) {
      toast({
        title: 'Deduction Code Required',
        description: 'Please input your payroll system deduction item / ledger code.',
        variant: 'destructive',
      })
      return
    }

    try {
      setSubmitting(true)
      await employerService.verifyMandate(selectedMandate.id, {
        payroll_system_name: payrollSystem,
        payroll_deduction_code: deductionCode.trim(),
        deduction_start_month: startMonth.trim(),
        verification_notes: verificationNotes.trim() || undefined,
      })

      toast({
        title: 'Payroll Mandate Verified & Activated',
        description: `Auto-deduction registered for ${selectedMandate.employee_name}. Loan is now unlocked for instant disbursement.`,
        variant: 'success',
      })

      setVerifyModalOpen(false)
      loadPendingMandates()
      if (onMandateVerified) {
        onMandateVerified(selectedMandate)
      }
    } catch (err) {
      toast({
        title: 'Verification Failed',
        description: err.response?.data?.detail || 'Could not verify mandate in payroll.',
        variant: 'destructive',
      })
    } finally {
      setSubmitting(false)
    }
  }

  async function handleRejectSubmit() {
    if (!selectedMandate) return
    if (!rejectionReason.trim()) {
      toast({
        title: 'Reason Required',
        description: 'Please enter a reason for rejecting this mandate.',
        variant: 'destructive',
      })
      return
    }

    try {
      setSubmitting(true)
      await employerService.rejectMandate(selectedMandate.id, {
        rejection_reason: rejectionReason.trim(),
      })

      toast({
        title: 'Mandate Rejected',
        description: `Payroll deduction mandate for ${selectedMandate.employee_name} was rejected.`,
        variant: 'warning',
      })

      setRejectModalOpen(false)
      loadPendingMandates()
    } catch (err) {
      toast({
        title: 'Rejection Failed',
        description: err.response?.data?.detail || 'Could not reject mandate.',
        variant: 'destructive',
      })
    } finally {
      setSubmitting(false)
    }
  }

  const filteredMandates = mandates.filter((m) => {
    if (!searchQuery) return true
    const q = searchQuery.toLowerCase()
    return (
      m.employee_name?.toLowerCase().includes(q) ||
      m.employee_code?.toLowerCase().includes(q) ||
      m.mandate_reference_id?.toLowerCase().includes(q)
    )
  })

  return (
    <Card className="border-indigo-100 dark:border-indigo-900/60 shadow-md">
      <CardHeader className="bg-gradient-to-r from-indigo-50/50 via-slate-50/30 to-transparent dark:from-indigo-950/30 dark:via-slate-900 dark:to-transparent border-b border-indigo-100 dark:border-indigo-900/40">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-emerald-600 text-white rounded-xl shadow-sm">
              <FileCheck className="w-5 h-5" />
            </div>
            <div>
              <CardTitle className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                Mandate Verification Queue
                {mandates.length > 0 && (
                  <Badge className="bg-amber-500 hover:bg-amber-600 text-white text-xs">
                    {mandates.length} Pending
                  </Badge>
                )}
              </CardTitle>
              <CardDescription className="text-xs">
                Mandate-First Protocol: Verify signed employee salary deduction mandates to authorize disbursement
              </CardDescription>
            </div>
          </div>

          <div className="relative w-full sm:w-64">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
            <Input
              placeholder="Search employee or ref..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-9 h-9 text-xs"
            />
          </div>
        </div>
      </CardHeader>

      <CardContent className="p-0">
        {loading ? (
          <div className="p-8 text-center text-sm text-muted-foreground flex items-center justify-center gap-2">
            <Clock className="w-4 h-4 animate-spin" /> Loading pending mandates...
          </div>
        ) : filteredMandates.length === 0 ? (
          <div className="p-10 text-center space-y-2">
            <div className="w-10 h-10 bg-emerald-50 dark:bg-emerald-950/50 text-emerald-600 rounded-full flex items-center justify-center mx-auto">
              <CheckCircle2 className="w-5 h-5" />
            </div>
            <p className="text-sm font-semibold text-slate-800 dark:text-slate-200">No Pending Payroll Mandates</p>
            <p className="text-xs text-muted-foreground max-w-sm mx-auto">
              All employee deduction mandates have been processed. New signed mandates will appear here automatically.
            </p>
          </div>
        ) : (
          <div className="divide-y border-t dark:border-slate-800">
            {filteredMandates.map((m) => (
              <div
                key={m.id}
                className="p-4 sm:px-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:bg-slate-50/70 dark:hover:bg-slate-900/50 transition-colors"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-sm text-slate-900 dark:text-white">
                      {m.employee_name}
                    </span>
                    <Badge variant="outline" className="text-xs font-mono">
                      {m.employee_code || 'EMP'}
                    </Badge>
                    <Badge className="bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300 border-indigo-200 text-[10px]">
                      Digitally Signed
                    </Badge>
                  </div>
                  <div className="flex items-center gap-3 text-xs text-muted-foreground flex-wrap">
                    <span>
                      Monthly EMI: <b className="text-slate-900 dark:text-white font-mono">₹{Number(m.monthly_emi_amount).toLocaleString('en-IN')}/mo</b>
                    </span>
                    <span>•</span>
                    <span>Tenure: <b>{m.tenure_months}M</b></span>
                    <span>•</span>
                    <span>Total: <b>₹{Number(m.total_deduction_amount).toLocaleString('en-IN')}</b></span>
                    <span>•</span>
                    <span className="font-mono text-[11px]">Ref: {m.mandate_reference_id}</span>
                  </div>
                  {m.employee_signature_name && (
                    <div className="text-[11px] text-slate-500 dark:text-slate-400 flex items-center gap-1.5 pt-0.5">
                      <FileSignature className="w-3.5 h-3.5 text-indigo-500" /> Signed by: <i>"{m.employee_signature_name}"</i> on {m.employee_signed_at ? new Date(m.employee_signed_at).toLocaleDateString() : 'N/A'}
                    </div>
                  )}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => openRejectModal(m)}
                    className="text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 border-rose-200 text-xs h-8"
                  >
                    Reject
                  </Button>
                  <Button
                    size="sm"
                    onClick={() => openVerifyModal(m)}
                    className="bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-xs h-8 shadow-sm flex items-center gap-1.5"
                  >
                    <ShieldCheck className="w-3.5 h-3.5" /> Verify in Payroll
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Verification Modal */}
        <Dialog open={verifyModalOpen} onOpenChange={setVerifyModalOpen}>
          <DialogContent className="sm:max-w-md">
            <DialogHeader>
              <DialogTitle className="text-base font-bold flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-emerald-600" />
                Verify Mandate in Payroll System
              </DialogTitle>
              <DialogDescription className="text-xs">
                Confirm that <b>{selectedMandate?.employee_name}</b>'s monthly salary deduction of{' '}
                <b className="text-emerald-700 dark:text-emerald-300">₹{selectedMandate?.monthly_emi_amount?.toLocaleString('en-IN')}/mo</b> is registered in your payroll engine.
              </DialogDescription>
            </DialogHeader>

            <div className="space-y-3.5 py-2">
              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
                  Company Payroll Engine / Software
                </label>
                <Select value={payrollSystem} onValueChange={setPayrollSystem}>
                  <SelectTrigger className="text-xs h-9">
                    <SelectValue placeholder="Select Payroll System" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="Keka">Keka HR & Payroll</SelectItem>
                    <SelectItem value="ADP">ADP GlobalView / Workforce Now</SelectItem>
                    <SelectItem value="Zoho Payroll">Zoho Payroll</SelectItem>
                    <SelectItem value="Darwinbox">Darwinbox Payroll</SelectItem>
                    <SelectItem value="Workday">Workday HCM / Payroll</SelectItem>
                    <SelectItem value="Greytip">greytHR Payroll</SelectItem>
                    <SelectItem value="Internal ERP">Internal ERP / SAP / Excel</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
                  Payroll Deduction Ledger Code / Reference ID
                </label>
                <Input
                  value={deductionCode}
                  onChange={(e) => setDeductionCode(e.target.value)}
                  placeholder="e.g. DED-SALADV-2026"
                  className="font-mono text-xs h-9"
                  required
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
                  First Salary Deduction Cycle
                </label>
                <Input
                  value={startMonth}
                  onChange={(e) => setStartMonth(e.target.value)}
                  placeholder="e.g. Oct 2026 or 2026-10"
                  className="text-xs h-9"
                  required
                />
              </div>

              <div>
                <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
                  Internal Verification Notes (Optional)
                </label>
                <Input
                  value={verificationNotes}
                  onChange={(e) => setVerificationNotes(e.target.value)}
                  placeholder="e.g. Added to October salary deduction ledger"
                  className="text-xs h-9"
                />
              </div>

              <div className="p-3 bg-emerald-50 dark:bg-emerald-950/40 rounded-lg border border-emerald-200/60 dark:border-emerald-800/40 text-xs text-emerald-900 dark:text-emerald-200 flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 mt-0.5 shrink-0 text-emerald-600" />
                <span>
                  Confirming this mandate authorizes the lending partner to disburse funds to the employee instantly.
                </span>
              </div>
            </div>

            <DialogFooter className="gap-2 sm:gap-0">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setVerifyModalOpen(false)}
                className="text-xs"
              >
                Cancel
              </Button>
              <Button
                size="sm"
                onClick={handleVerifySubmit}
                disabled={submitting || !deductionCode.trim()}
                className="bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium"
              >
                {submitting ? 'Activating...' : 'Confirm & Unlock Disbursement'}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Rejection Modal */}
        <Dialog open={rejectModalOpen} onOpenChange={setRejectModalOpen}>
          <DialogContent className="sm:max-w-md">
            <DialogHeader>
              <DialogTitle className="text-base font-bold text-rose-600 flex items-center gap-2">
                <XCircle className="w-5 h-5" /> Reject Payroll Mandate
              </DialogTitle>
              <DialogDescription className="text-xs">
                Rejecting this mandate will cancel the loan application for <b>{selectedMandate?.employee_name}</b>.
              </DialogDescription>
            </DialogHeader>
            <div className="py-2 space-y-2">
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block">
                Reason for Rejection
              </label>
              <Input
                placeholder="e.g. Employee resignation notice served, ineligible for salary deduction"
                value={rejectionReason}
                onChange={(e) => setRejectionReason(e.target.value)}
                className="text-xs"
                required
              />
            </div>
            <DialogFooter className="gap-2 sm:gap-0">
              <Button variant="outline" size="sm" onClick={() => setRejectModalOpen(false)} className="text-xs">
                Cancel
              </Button>
              <Button
                size="sm"
                variant="destructive"
                onClick={handleRejectSubmit}
                disabled={submitting || !rejectionReason.trim()}
                className="text-xs"
              >
                {submitting ? 'Rejecting...' : 'Confirm Rejection'}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </CardContent>
    </Card>
  )
}
