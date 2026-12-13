/**
 * Card Components
 * Based on the CareerTwin AI design system
 */

import { type ReactNode, forwardRef, type HTMLAttributes } from 'react';
import { clsx } from 'clsx';

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  variant?: 'elevated' | 'interactive' | 'interactive-2' | 'action';
  padding?: 'none' | 'sm' | 'md' | 'lg';
  hoverable?: boolean;
}

export const Card = forwardRef<HTMLDivElement, CardProps>(
  ({ children, variant = 'elevated', padding = 'md', hoverable = false, className, ...props }, ref) => {
    const baseStyles = 'bg-light-surface border border-light-outline-variant rounded-lg';

    const variantStyles = {
      elevated: 'shadow-sm',
      interactive: 'transition-state hover:border-light-primary hover:shadow-md cursor-pointer',
      'interactive-2': 'transition-state hover:border-light-primary hover:bg-light-surface-container-low cursor-pointer',
      action: 'p-gutter-base transition-state hover:border-light-primary hover:bg-light-surface-container-low cursor-pointer',
    };

    const paddingStyles = {
      none: '',
      sm: 'p-gutter-sm',
      md: 'p-gutter-base',
      lg: 'p-gutter-lg',
    };

    const hoverStyles = hoverable ? 'hover:border-light-primary hover:shadow-md transition-state cursor-pointer' : '';

    return (
      <div
        ref={ref}
        className={clsx(baseStyles, variantStyles[variant], paddingStyles[padding], hoverStyles, className)}
        {...props}
      >
        {children}
      </div>
    );
  }
);

Card.displayName = 'Card';

// ============================================
// Card Sub-components
// ============================================

export interface CardHeaderProps extends HTMLAttributes<HTMLDivElement> {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  badge?: ReactNode;
}

export const CardHeader = forwardRef<HTMLDivElement, CardHeaderProps>(
  ({ title, subtitle, action, badge, className, children, ...props }, ref) => {
    return (
      <div
        ref={ref}
        className={clsx('flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm pb-gutter-base border-b border-light-outline-variant', className)}
        {...props}
      >
        <div className="flex flex-col gap-gutter-xs">
          <div className="flex items-center gap-gutter-sm">
            <h2 className="font-title text-title-lg text-light-on-surface">{title}</h2>
            {badge && <span>{badge}</span>}
          </div>
          {subtitle && <p className="font-body text-body-sm text-light-on-surface-variant">{subtitle}</p>}
        </div>
        {action && <div className="shrink-0">{action}</div>}
        {children}
      </div>
    );
  }
);

CardHeader.displayName = 'CardHeader';

export interface CardContentProps extends HTMLAttributes<HTMLDivElement> {}

export const CardContent = forwardRef<HTMLDivElement, CardContentProps>(
  ({ className, children, ...props }, ref) => {
    return (
      <div ref={ref} className={clsx('pt-gutter-base', className)} {...props}>
        {children}
      </div>
    );
  }
);

CardContent.displayName = 'CardContent';

export interface CardFooterProps extends HTMLAttributes<HTMLDivElement> {}

export const CardFooter = forwardRef<HTMLDivElement, CardFooterProps>(
  ({ className, children, ...props }, ref) => {
    return (
      <div
        ref={ref}
        className={clsx('flex flex-wrap items-center justify-end gap-gutter-sm pt-gutter-base border-t border-light-outline-variant', className)}
        {...props}
      >
        {children}
      </div>
    );
  }
);

CardFooter.displayName = 'CardFooter';