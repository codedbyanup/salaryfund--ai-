import PageHeader from '@/components/common/PageHeader'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import TrendAreaChart from '@/components/charts/TrendAreaChart'
import DistributionBarChart from '@/components/charts/DistributionBarChart'
import SplitPieChart from '@/components/charts/SplitPieChart'
import { useDepartmentAnalytics } from '@/hooks/useEmployerData'
import { useRiskDistribution } from '@/hooks/useLenderData'
import { useRevenueTrend } from '@/hooks/useAdminData'
import { formatCurrency } from '@/utils/format'

export default function Analytics() {
  const { data: deptData } = useDepartmentAnalytics()
  const { data: riskData } = useRiskDistribution()
  const { data: revenueData } = useRevenueTrend()

  return (
    <div>
      <PageHeader title="Analytics" description="Cross-cutting insight into loans, risk, and revenue." />

      <Tabs defaultValue="loans">
        <TabsList>
          <TabsTrigger value="loans">Loans</TabsTrigger>
          <TabsTrigger value="risk">Risk</TabsTrigger>
          <TabsTrigger value="revenue">Revenue</TabsTrigger>
        </TabsList>

        <TabsContent value="loans">
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            <div className="lg:col-span-2">
              <DistributionBarChart title="Loans by department" data={deptData || []} dataKey="activeLoans" xKey="department" />
            </div>
            <SplitPieChart title="Loan type mix" data={[]} />
          </div>
        </TabsContent>

        <TabsContent value="risk">
          <DistributionBarChart title="Risk distribution" description="Active loans by risk tier" data={riskData || []} dataKey="value" xKey="name" height={320} />
        </TabsContent>

        <TabsContent value="revenue">
          <TrendAreaChart title="Revenue trend" description="Last 6 months" data={revenueData || []} dataKey="revenue" valueFormatter={formatCurrency} height={320} />
        </TabsContent>
      </Tabs>
    </div>
  )
}

