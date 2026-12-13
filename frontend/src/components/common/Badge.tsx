/**
 * Badge Component
 * Based on the CareerTwin AI design system
 */

import { type ReactNode, forwardRef, type HTMLAttributes } from 'react';
import { clsx } from 'clsx';

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: 'default' | 'primary' | 'secondary' | 'success' | 'warning' | 'error' | 'neutral' | 'dot' | 'numeric';
  size?: 'sm' | 'md' | 'lg';
  dotColor?: 'primary' | 'secondary' | 'success' | 'warning' | 'error';
}

export const Badge = forwardRef<HTMLSpanElement, BadgeProps>(
  (
    {
      children,
      variant = 'default',
      size = 'md',
      dotColor = 'primary',
      className,
      ...props
    },
    ref
  ) => {
    const baseStyles = 'inline-flex items-center gap-gutter-xs font-label whitespace-nowrap shrink-0';

    const variantStyles = {
      default: 'bg-light-surface-container-low text-light-on-surface border border-light-outline-variant',
      primary: 'bg-light-primary-container text-light-on-primary-container',
      secondary: 'bg-light-secondary-container text-light-on-secondary-container',
      success: 'bg-light-success-container text-light-on-success-container',
      warning: 'bg-light-warning-container text-light-on-warning-container',
      error: 'bg-light-error-container text-light-on-error-container',
      neutral: 'bg-light-primary-container text-light-on-primary-container',
      dot: '',
      numeric: 'bg-light-primary-container text-light-on-primary-container font-mono',
    };

    const sizeStyles = {
      sm: 'px-gutter-xs py-gutter-xs text-label-sm rounded-xs',
      md: 'px-gutter-sm py-gutter-xs text-label-md rounded-sm',
      lg: 'px-gutter-md py-gutter-xs text-label-lg rounded',
    };

    const dotStyles = {
      primary: 'bg-light-primary',
      secondary: 'bg-light-secondary',
      success: 'bg-light-success',
      warning: 'bg-light-warning',
      error: 'bg-light-error',
    };

    if (variant === 'dot') {
      return (
        <span
          ref={ref}
          className={clsx(baseStyles, sizeStyles[size], className)}
          {...props}
        >
          <span
            className={clsx('w-1.5 h-1.5 rounded-full', dotStyles[dotColor])}
            aria-hidden="true"
          />
          {children}
        </span>
      );
    }

    if (variant === 'numeric') {
      return (
        <span
          ref={ref}
          className={clsx(baseStyles, sizeStyles[size], variantStyles[variant], 'tabular-nums', className)}
          {...props}
        >
          {children}
        </span>
      );
    }

    return (
      <span
        ref={ref}
        className={clsx(baseStyles, sizeStyles[size], variantStyles[variant], className)}
        {...props}
      >
        {children}
      </span>
    );
  }
);

Badge.displayName = 'Badge';

// ============================================
// Status Badge - for AI-generated content labels
// ============================================

export interface StatusBadgeProps {
  label: string;
  variant?: 'ai-generated' | 'verified' | 'pending' | 'warning';
  size?: 'sm' | 'md' | 'lg';
}

export function StatusBadge({ label, variant = 'ai-generated', size = 'sm' }: StatusBadgeProps) {
  const variantMap = {
    'ai-generated': { variant: 'primary' as const, icon: 'psychology' },
    verified: { variant: 'success' as const, icon: 'verified' },
    pending: { variant: 'warning' as const, icon: 'schedule' },
    warning: { variant: 'error' as const, icon: 'warning' },
  };

  const { variant: badgeVariant, icon } = variantMap[variant];

  return (
    <Badge variant={badgeVariant} size={size}>
      <span className="material-symbols-outlined text-[12px]">{icon}</span>
      {label}
    </Badge>
  );
}