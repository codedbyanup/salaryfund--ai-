import { NavLink } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ChevronsLeft, Sparkles } from 'lucide-react'
import { cn } from '@/utils/cn'
import { useUIStore } from '@/store/useUIStore'
import { NAV_CONFIG } from '@/constants/navigation'
import { useAuthStore } from '@/store/useAuthStore'
import { ROLES } from '@/constants'

const NAV_TOOLTIPS = {
  '/dashboard/employee': 'View your employee dashboard overview containing salary trends, career credit score, and current loans.',
  '/dashboard/employer': 'View employer overview containing company metrics, payroll health, and loan activity.',
  '/dashboard/hr': 'View HR overview dashboard containing employee statuses and pending requests.',
  '/dashboard/finance': 'View financial dashboard overview containing loan distributions and company payroll logs.',
  '/dashboard/lender': 'View lender portfolio dashboard overview containing risk statistics and active credits.',
  '/dashboard/admin': 'View system administrator control panel and platform health overview.',
  '/loans/tracking': 'Track and manage loan requests, applications, and repayment progress.',
  '/loans/apply': 'Apply for a new loan or advance against your earned salary.',
  '/loans/emi-calculator': 'Calculate estimated monthly payments and amortization details for potential loans.',
  '/career-score': 'View your Career Credit Score based on employment stability and financial behavior.',
  '/financial-wellness': 'Examine your financial health scores, tips, and personal budget recommendations.',
  '/notifications': 'Check your received alerts, system updates, and notification settings.',
  '/settings': 'Adjust your account details, interface preferences, and system options.',
  '/employees': 'Manage the directory profiles, active status, and information of company employees.',
  '/payroll': 'Manage company salaries, monthly pay cycles, and direct deposits.',
  '/analytics': 'View platform performance charts and historical data logs.',
  '/reports': 'Generate, view, and export detailed business reports.',
  '/admin/companies': 'Register and manage company workspaces, contracts, and parameters.',
  '/admin/users': 'Create, edit, and audit system users and assigned user roles.',
  '/admin/audit-logs': 'Inspect database queries, actions, and security audit histories.',
  '/lender/portfolio': 'Track lender funding history and total active investment returns.',
  '/lender/interest-rates': 'Configure lender interest rates and margins based on risk grades.',
}

export default function Sidebar() {
  const { sidebarCollapsed, toggleSidebar, mobileSidebarOpen, setMobileSidebarOpen } = useUIStore()
  const role = useAuthStore((s) => s.user?.role) || ROLES.EMPLOYEE
  const navItems = NAV_CONFIG[role] || NAV_CONFIG[ROLES.EMPLOYEE]

  return (
    <>
      {mobileSidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setMobileSidebarOpen(false)}
        />
      )}
      <motion.aside
        animate={{ width: sidebarCollapsed ? 80 : 264 }}
        transition={{ type: 'spring', stiffness: 260, damping: 28 }}
        className={cn(
          'fixed lg:sticky top-0 z-50 flex h-screen shrink-0 flex-col border-r border-border bg-surface/80 backdrop-blur-xl',
          'transition-transform lg:translate-x-0',
          mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex h-16 items-center gap-2 px-5">
          <div className="group relative flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-aurora">
            <Sparkles className="h-4 w-4 text-white" />
            <div className="pointer-events-none absolute left-full top-1/2 -translate-y-1/2 ml-3 z-[100] scale-95 opacity-0 transition-all duration-150 group-hover:scale-100 group-hover:opacity-100 w-max max-w-[200px] rounded-lg bg-surface-raised border border-border px-2.5 py-1.5 text-xs text-foreground font-normal normal-case shadow-lg backdrop-blur-md whitespace-normal break-words text-left">
              SalaryFund AI Logo. Represents our AI-driven salary advance platform.
            </div>
          </div>
          {!sidebarCollapsed && (
            <span className="font-display text-sm font-semibold tracking-tight">SalaryFund AI</span>
          )}
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={() => setMobileSidebarOpen(false)}
              className={({ isActive }) =>
                cn(
                  'group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors focus-ring',
                  isActive
                    ? 'bg-primary/15 text-primary'
                    : 'text-muted-foreground hover:bg-secondary/60 hover:text-foreground'
                )
              }
            >
              <item.icon className="h-4.5 w-4.5 h-5 w-5 shrink-0" />
              {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
              <div className="pointer-events-none absolute left-full top-1/2 -translate-y-1/2 ml-3 z-[100] scale-95 opacity-0 transition-all duration-150 group-hover:scale-100 group-hover:opacity-100 w-max max-w-[200px] rounded-lg bg-surface-raised border border-border px-2.5 py-1.5 text-xs text-foreground font-normal normal-case shadow-lg backdrop-blur-md whitespace-normal break-words text-left">
                {NAV_TOOLTIPS[item.path] || `Navigate to ${item.label}`}
              </div>
            </NavLink>
          ))}
        </nav>

        <button
          onClick={toggleSidebar}
          className="group relative hidden lg:flex items-center gap-2 border-t border-border px-5 py-4 text-xs text-muted-foreground hover:text-foreground focus-ring w-full text-left"
        >
          <ChevronsLeft className={cn('h-4 w-4 transition-transform', sidebarCollapsed && 'rotate-180')} />
          {!sidebarCollapsed && 'Collapse'}
          <div className="pointer-events-none absolute left-full top-1/2 -translate-y-1/2 ml-3 z-[100] scale-95 opacity-0 transition-all duration-150 group-hover:scale-100 group-hover:opacity-100 w-max max-w-[200px] rounded-lg bg-surface-raised border border-border px-2.5 py-1.5 text-xs text-foreground font-normal normal-case shadow-lg backdrop-blur-md whitespace-normal break-words text-left">
            {sidebarCollapsed ? 'Expand sidebar navigation panel' : 'Collapse sidebar navigation panel'}
          </div>
        </button>
      </motion.aside>
    </>
  )
}
