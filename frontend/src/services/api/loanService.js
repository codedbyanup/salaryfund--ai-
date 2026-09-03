import axiosClient from './axiosClient'

export const loanService = {
  getLoanTypes: () => axiosClient.get('/loans/types').then((r) => r.data),
  getLoans: (params) => axiosClient.get('/loans/applications/me', { params }).then((r) => r.data),
  getLoanById: (id) => axiosClient.get(`/loans/${id}`).then((r) => r.data),
  checkEligibility: (payload) => axiosClient.post('/loans/eligibility', payload).then((r) => r.data),
  applyLoan: async (payload) => {
    let loanTypeId = payload.loan_type_id
    if (!loanTypeId) {
      const types = await axiosClient.get('/loans/types').then((r) => r.data)
      if (types && types.length > 0) {
        loanTypeId = types[0].id
      }
    }
    const amount = Number(payload.amount || payload.requested_amount || 30000)
    const tenureMonths = Number(payload.tenureMonths || payload.requested_tenure_months || 12)
    const purpose = payload.purpose || 'Salary Advance Request'

    const body = {
      loan_type_id: loanTypeId,
      requested_amount: amount,
      requested_tenure_months: tenureMonths,
      purpose: purpose,
    }

    const response = await axiosClient.post('/loans/applications', body).then((r) => r.data)
    return response
  },

  getEmployerPendingLoans: async () => {
    return await axiosClient.get('/loans/applications/employer-pending').then((r) => r.data)
  },
  forwardToLender: async (applicationId, lenderId = null) => {
    return await axiosClient.post(`/loans/applications/${applicationId}/forward`, { lender_id: lenderId }).then((r) => r.data)
  },
  hrApprove: async (applicationId) => {
    return await axiosClient.post(`/loans/applications/${applicationId}/hr-approve`).then((r) => r.data)
  },
  hrReject: async (applicationId, reason = null) => {
    return await axiosClient.post(`/loans/applications/${applicationId}/hr-reject`, { reason }).then((r) => r.data)
  },
  hrDecision: async (applicationId, approve, rejection_reason = null) => {
    return await axiosClient.post(`/loans/applications/${applicationId}/hr-decision`, { approve, rejection_reason }).then((r) => r.data)
  },
  getLenderPendingLoans: () => axiosClient.get('/loans/applications/lender-pending').then((r) => r.data),
  getNbfcPendingLoans: () => axiosClient.get('/loans/applications/lender-pending').then((r) => r.data),
  createInterestOffer: (applicationId, offerPayload) =>
    axiosClient.post(`/loans/applications/${applicationId}/offers`, offerPayload).then((r) => r.data),
  getApplicationOffers: (applicationId) =>
    axiosClient.get(`/loans/applications/${applicationId}/offers`).then((r) => r.data),
  getMyOffers: () => axiosClient.get('/loans/offers/me').then((r) => r.data),
  acceptOffer: (offerId) => axiosClient.post(`/loans/offers/${offerId}/accept`).then((r) => r.data),
  rejectOffer: (offerId, reason = null) =>
    axiosClient.post(`/loans/offers/${offerId}/reject`, { reason }).then((r) => r.data),
  disburseLoan: (applicationId, approvedAmount = null) =>
    axiosClient.post(`/loans/applications/${applicationId}/disburse`, { approved_amount: approvedAmount }).then((r) => r.data),
  getTimeline: (applicationId) =>
    axiosClient.get(`/loans/applications/${applicationId}/timeline`).then((r) => r.data),
  uploadLoanDocuments: (loanId, formData) =>
    axiosClient.post(`/loans/${loanId}/documents`, formData, { headers: { 'Content-Type': 'multipart/form-data' } }).then((r) => r.data),
  getRepaymentSchedule: (loanId) => axiosClient.get(`/loans/${loanId}/repayment-schedule`).then((r) => r.data),
  cancelLoan: (loanId) => axiosClient.post(`/loans/${loanId}/cancel`).then((r) => r.data),
  fetchBureauHistory: (payload) => axiosClient.post('/loans/bureau-fetch', payload).then((r) => r.data),
  requestCibilOtp: (payload) => axiosClient.post('/loans/cibil/request-otp', payload).then((r) => r.data),
  verifyCibilOtp: (payload) => axiosClient.post('/loans/cibil/verify-otp', payload).then((r) => r.data),
  signMandate: (applicationId, payload) =>
    axiosClient.post(`/loans/applications/${applicationId}/mandate/sign`, payload).then((r) => r.data),
  getMandate: (applicationId) =>
    axiosClient.get(`/loans/applications/${applicationId}/mandate`).then((r) => r.data),
}


