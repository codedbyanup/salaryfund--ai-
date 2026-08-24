import { useMemo, useState } from 'react'
import PageHeader from '@/components/common/PageHeader'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import SplitPieChart from '@/components/charts/SplitPieChart'
import { formatCurrency, formatPercent } from '@/utils/format'

function calculateEmi(principal, annualRate, months) {
  const monthlyRate = annualRate / 12 / 100
  if (monthlyRate === 0) return principal / months
  const emi = (principal * monthlyRate * Math.pow(1 + monthlyRate, months)) / (Math.pow(1 + monthlyRate, months) - 1)
  return emi
}

export default function EmiCalculator() {
  const [principal, setPrincipal] = useState(50000)
  const [rate, setRate] = useState(13.5)
  const [months, setMonths] = useState(12)

  const { emi, totalInterest, totalPayment } = useMemo(() => {
    const emiVal = calculateEmi(principal, rate, months)
    const total = emiVal * months
    return { emi: emiVal, totalInterest: total - principal, totalPayment: total }
  }, [principal, rate, months])

  const pieData = [
    { name: 'Principal', value: Math.round(principal) },
    { name: 'Interest', value: Math.round(totalInterest) },
  ]

  return (
    <div>
      <PageHeader title="EMI Calculator" description="Estimate your monthly payment before you apply." />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Loan parameters</CardTitle>
            <CardDescription>Adjust the sliders to see your EMI update instantly</CardDescription>
          </CardHeader>
          <CardContent className="space-y-8">
            {/* Loan Amount */}
            <div className="space-y-2">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <Label htmlFor="emiAmount">Desired Loan Amount (₹)</Label>
                <div className="flex items-center gap-2">
                  <div className="relative">
                    <span className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-2.5 text-xs font-bold text-primary">₹</span>
                    <Input
                      id="emiAmount"
                      type="number"
                      min={1000}
                      max={1000000}
                      step={1000}
                      value={principal === 0 ? '' : principal}
                      onChange={(e) => setPrincipal(e.target.value === '' ? 0 : Number(e.target.value))}
                      className="h-8 w-36 pl-6 font-mono text-sm font-semibold text-right"
                    />
                  </div>
                </div>
              </div>
              <input
                type="range"
                min={5000}
                max={500000}
                step={1000}
                value={Math.min(500000, Math.max(5000, principal || 5000))}
                onChange={(e) => setPrincipal(Number(e.target.value))}
                className="w-full accent-[hsl(258,90%,66%)]"
              />
              <div className="flex flex-wrap gap-1.5 pt-1">
                {[25000, 50000, 100000, 200000, 500000].map((amt) => (
                  <Button
                    key={amt}
                    type="button"
                    variant={principal === amt ? 'aurora' : 'outline'}
                    size="sm"
                    className="h-6 text-[11px] px-2"
                    onClick={() => setPrincipal(amt)}
                  >
                    {formatCurrency(amt)}
                  </Button>
                ))}
              </div>
            </div>

            {/* Interest Rate */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="emiRate">Interest rate (p.a. %)</Label>
                <div className="flex items-center gap-1">
                  <Input
                    id="emiRate"
                    type="number"
                    min={1}
                    max={36}
                    step={0.1}
                    value={rate === 0 ? '' : rate}
                    onChange={(e) => setRate(e.target.value === '' ? 0 : Number(e.target.value))}
                    className="h-8 w-24 font-mono text-sm font-semibold text-right"
                  />
                  <span className="text-xs text-muted-foreground font-semibold">%</span>
                </div>
              </div>
              <input
                type="range"
                min={6}
                max={24}
                step={0.1}
                value={Math.min(24, Math.max(6, rate || 6))}
                onChange={(e) => setRate(Number(e.target.value))}
                className="w-full accent-[hsl(199,89%,58%)]"
              />
            </div>

            {/* Tenure */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="emiMonths">Tenure (months)</Label>
                <div className="flex items-center gap-1">
                  <Input
                    id="emiMonths"
                    type="number"
                    min={1}
                    max={60}
                    step={1}
                    value={months === 0 ? '' : months}
                    onChange={(e) => setMonths(e.target.value === '' ? 0 : Number(e.target.value))}
                    className="h-8 w-24 font-mono text-sm font-semibold text-right"
                  />
                  <span className="text-xs text-muted-foreground">mos</span>
                </div>
              </div>
              <input
                type="range"
                min={3}
                max={36}
                step={1}
                value={Math.min(36, Math.max(3, months || 3))}
                onChange={(e) => setMonths(Number(e.target.value))}
                className="w-full accent-[hsl(283,70%,62%)]"
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div className="rounded-xl bg-secondary/40 p-4">
                <p className="text-xs text-muted-foreground">Monthly EMI</p>
                <p className="mt-1 font-display text-xl font-semibold text-primary">{formatCurrency(emi)}</p>
              </div>
              <div className="rounded-xl bg-secondary/40 p-4">
                <p className="text-xs text-muted-foreground">Total interest</p>
                <p className="mt-1 font-display text-xl font-semibold">{formatCurrency(totalInterest)}</p>
              </div>
              <div className="rounded-xl bg-secondary/40 p-4">
                <p className="text-xs text-muted-foreground">Total payment</p>
                <p className="mt-1 font-display text-xl font-semibold">{formatCurrency(totalPayment)}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <SplitPieChart title="Payment breakdown" description="Principal vs interest" data={pieData} />
      </div>
    </div>
  )
}
