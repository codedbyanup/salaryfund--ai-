import * as React from 'react'
import { cn } from '@/utils/cn'

const Textarea = React.forwardRef(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      'flex min-h-[80px] w-full rounded-xl border border-input bg-surface/60 px-4 py-2 text-sm transition-colors',
      'placeholder:text-muted-foreground focus-ring',
      'disabled:cursor-not-allowed disabled:opacity-50',
      className
    )}
    {...props}
  />
))
Textarea.displayName = 'Textarea'

export { Textarea }
