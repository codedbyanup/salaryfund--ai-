import { useNavigate } from 'react-router-dom'
import { LogOut, Settings, User } from 'lucide-react'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useAuthStore } from '@/store/useAuthStore'
import { initials } from '@/utils/format'
import { ROUTES } from '@/constants'

export default function ProfileMenu() {
  const navigate = useNavigate()
  const { user, logout } = useAuthStore()
  const name = user?.name || 'Ananya Rao'

  return (
    <DropdownMenu>
      <DropdownMenuTrigger className="group relative focus-ring rounded-full">
        <Avatar>
          <AvatarFallback>{initials(name)}</AvatarFallback>
        </Avatar>
        <div className="pointer-events-none absolute top-full left-1/2 -translate-x-1/2 mt-2 z-[100] scale-95 opacity-0 transition-all duration-150 group-hover:scale-100 group-hover:opacity-100 w-max max-w-[200px] rounded-lg bg-surface-raised border border-border px-2.5 py-1.5 text-xs text-foreground font-normal normal-case shadow-lg backdrop-blur-md whitespace-normal break-words text-center">
          Open user profile and settings menu
        </div>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel>
          <div className="flex flex-col">
            <span className="font-medium text-foreground">{name}</span>
            <span className="text-xs text-muted-foreground">{user?.email || 'ananya@nimbus.io'}</span>
          </div>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem onClick={() => navigate(ROUTES.PROFILE)} className="group relative flex items-center justify-between cursor-pointer">
          <div className="flex items-center gap-2">
            <User className="h-4 w-4" /> Profile
          </div>
          <div className="pointer-events-none absolute right-full top-1/2 -translate-y-1/2 mr-3 z-[100] scale-95 opacity-0 transition-all duration-150 group-hover:scale-100 group-hover:opacity-100 w-max max-w-[200px] rounded-lg bg-surface-raised border border-border px-2.5 py-1.5 text-xs text-foreground font-normal normal-case shadow-lg backdrop-blur-md whitespace-normal break-words text-left">
            View and update your personal profile
          </div>
        </DropdownMenuItem>
        <DropdownMenuItem onClick={() => navigate(ROUTES.SETTINGS)} className="group relative flex items-center justify-between cursor-pointer">
          <div className="flex items-center gap-2">
            <Settings className="h-4 w-4" /> Settings
          </div>
          <div className="pointer-events-none absolute right-full top-1/2 -translate-y-1/2 mr-3 z-[100] scale-95 opacity-0 transition-all duration-150 group-hover:scale-100 group-hover:opacity-100 w-max max-w-[200px] rounded-lg bg-surface-raised border border-border px-2.5 py-1.5 text-xs text-foreground font-normal normal-case shadow-lg backdrop-blur-md whitespace-normal break-words text-left">
            Manage your account and preferences
          </div>
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem
          onClick={() => {
            logout()
            navigate(ROUTES.LOGIN)
          }}
          className="group relative flex items-center justify-between text-danger focus:text-danger cursor-pointer"
        >
          <div className="flex items-center gap-2">
            <LogOut className="h-4 w-4" /> Log out
          </div>
          <div className="pointer-events-none absolute right-full top-1/2 -translate-y-1/2 mr-3 z-[100] scale-95 opacity-0 transition-all duration-150 group-hover:scale-100 group-hover:opacity-100 w-max max-w-[200px] rounded-lg bg-surface-raised border border-border px-2.5 py-1.5 text-xs text-foreground font-normal normal-case shadow-lg backdrop-blur-md whitespace-normal break-words text-left">
            Sign out of your account
          </div>
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
