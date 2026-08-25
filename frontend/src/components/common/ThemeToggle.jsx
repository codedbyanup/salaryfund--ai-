import { Monitor, Moon, Sun } from 'lucide-react'
import { useThemeStore } from '@/store/useThemeStore'
import { cn } from '@/utils/cn'

const OPTIONS = [
  { value: 'light', icon: Sun },
  { value: 'dark', icon: Moon },
  { value: 'system', icon: Monitor },
]

export default function ThemeToggle({ className }) {
  const { theme, setTheme } = useThemeStore()

  return (
    <div className={cn('flex items-center gap-0.5 rounded-full border border-border bg-secondary/40 p-1', className)}>
      {OPTIONS.map(({ value, icon: Icon }) => (
        <button
          key={value}
          onClick={() => setTheme(value)}
          className={cn(
            'group relative flex h-7 w-7 items-center justify-center rounded-full transition-colors focus-ring',
            theme === value ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground'
          )}
          aria-label={`${value} theme`}
        >
          <Icon className="h-3.5 w-3.5" />
          <div className="pointer-events-none absolute top-full left-1/2 -translate-x-1/2 mt-2 z-[100] scale-95 opacity-0 transition-all duration-150 group-hover:scale-100 group-hover:opacity-100 w-max max-w-[200px] rounded-lg bg-surface-raised border border-border px-2.5 py-1.5 text-xs text-foreground font-normal normal-case shadow-lg backdrop-blur-md whitespace-normal break-words text-center">
            {value === 'light'
              ? 'Switch to light display theme'
              : value === 'dark'
              ? 'Switch to dark display theme'
              : 'Switch to theme matching system preferences'}
          </div>
        </button>
      ))}
    </div>
  )
}
