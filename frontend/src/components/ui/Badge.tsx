import { cva, type VariantProps } from 'class-variance-authority';
import type { HTMLAttributes } from 'react';
import { cn } from '@/utils/cn';

const badgeVariants = cva(
  'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium',
  {
    variants: {
      variant: {
        compliant: 'border-status-success-border bg-status-success-surface text-status-success',
        warning: 'border-status-warning-border bg-status-warning-surface text-status-warning',
        critical: 'border-status-critical-border bg-status-critical-surface text-status-critical',
        neutral: 'border-surface-border bg-status-neutral-surface text-status-neutral',
      },
    },
    defaultVariants: {
      variant: 'neutral',
    },
  }
);

export interface BadgeProps
  extends HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
