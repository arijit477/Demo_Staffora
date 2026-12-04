import type { ButtonHTMLAttributes } from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/utils/cn';

const styles = cva(
  'inline-flex min-h-10 items-center justify-center gap-2 rounded-md px-3 text-sm font-medium disabled:opacity-50 motion-safe:transition-colors',
  {
    variants: {
      variant: {
        primary: 'bg-primary-600 text-white hover:bg-primary-700',
        secondary: 'bg-primary-50 text-primary-700 hover:bg-primary-100',
        outline: 'border border-slate-300 bg-white hover:bg-slate-50',
        ghost: 'text-slate-600 hover:bg-slate-100',
        destructive: 'bg-status-critical text-white',
        link: 'text-primary-700 underline-offset-4 hover:underline',
      },
    },
    defaultVariants: { variant: 'primary' },
  }
);

interface ButtonProps
  extends ButtonHTMLAttributes<HTMLButtonElement>, VariantProps<typeof styles> {
  pending?: boolean;
}

export function Button({
  variant,
  pending,
  disabled,
  className,
  children,
  type = 'button',
  ...props
}: ButtonProps) {
  return (
    <button
      {...props}
      type={type}
      aria-busy={pending}
      disabled={disabled || pending}
      className={cn(styles({ variant }), className)}
    >
      {children}
    </button>
  );
}
