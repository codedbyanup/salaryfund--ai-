import { Menu, Search } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import Breadcrumb from './Breadcrumb'
import NotificationPanel from '@/components/common/NotificationPanel'
import ProfileMenu from '@/components/common/ProfileMenu'
import ThemeToggle from '@/components/common/ThemeToggle'
import { useUIStore } from '@/store/useUIStore'

export default function Topbar() {
  const setMobileSidebarOpen = useUIStore((s) => s.setMobileSidebarOpen)

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-border bg-background/70 px-4 backdrop-blur-xl sm:px-6">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" className="group relative lg:hidden" onClick={() => setMobileSidebarOpen(true)}>
          <Menu className="h-5 w-5" />
          <div className="pointer-events-none absolute top-full left-1/2 -translate-x-1/2 mt-2 z-[100] scale-95 opacity-0 transition-all duration-150 group-hover:scale-100 group-hover:opacity-100 w-max max-w-[200px] rounded-lg bg-surface-raised border border-border px-2.5 py-1.5 text-xs text-foreground font-normal normal-case shadow-lg backdrop-blur-md whitespace-normal break-words text-center">
            Open mobile navigation menu
          </div>
        </Button>
        <div className="hidden md:block">
          <Breadcrumb />
        </div>
      </div>

      <div className="group relative hidden max-w-sm flex-1 items-center gap-2 md:flex">
        <div className="relative w-full">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input placeholder="Search loans, employees, reports…" className="pl-9" />
        </div>
        <div className="pointer-events-none absolute top-full left-1/2 -translate-x-1/2 mt-2 z-[100] scale-95 opacity-0 transition-all duration-150 group-hover:scale-100 group-hover:opacity-100 w-max max-w-[280px] rounded-lg bg-surface-raised border border-border px-2.5 py-1.5 text-xs text-foreground font-normal normal-case shadow-lg backdrop-blur-md whitespace-normal break-words text-center">
          Search available information across loans, employees, and reports
        </div>
      </div>

      <div className="flex items-center gap-2 sm:gap-3">
        <ThemeToggle className="hidden sm:flex" />
        <NotificationPanel />
        <ProfileMenu />
      </div>
    </header>
  )
}
