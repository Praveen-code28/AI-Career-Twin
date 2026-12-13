/**
 * Button Component
 * Based on the CareerTwin AI design system
 */

import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { clsx } from 'clsx';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'ghost' | 'icon' | 'with-icon';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
  icon?: ReactNode;
  iconPosition?: 'left' | 'right';
  fullWidth?: boolean;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      children,
      variant = 'primary',
      size = 'md',
      loading = false,
      icon,
      iconPosition = 'left',
      fullWidth = false,
      disabled,
      className,
      ...props
    },
    ref
  ) => {
    const baseStyles = `
      inline-flex items-center justify-center font-label transition-state
      focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary focus-visible:ring-offset-2
      disabled:opacity-50 disabled:cursor-not-allowed
    `;

    const variantStyles = {
      primary: 'bg-light-primary text-light-on-primary hover:opacity-95',
      secondary: 'bg-light-surface text-light-on-surface border border-light-outline-variant hover:bg-light-surface-container-low',
      outline: 'bg-transparent text-light-on-surface border border-light-outline-variant hover:bg-light-surface-container-low',
      ghost: 'bg-transparent text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface',
      icon: 'p-gutter-sm bg-light-surface text-light-on-surface-variant border border-light-outline-variant rounded hover:bg-light-surface-container-low hover:text-light-on-surface',
      'with-icon': 'bg-light-primary text-light-on-primary hover:opacity-95 gap-gutter-sm',
    };

    const sizeStyles = {
      sm: 'px-gutter-sm py-gutter-xs text-label-sm rounded-sm',
      md: 'px-gutter-base py-gutter-sm text-label-lg rounded',
      lg: 'px-gutter-lg py-gutter-md text-label-lg rounded-lg',
    };

    const widthStyles = fullWidth ? 'w-full' : '';

    return (
      <button
        ref={ref}
        className={clsx(baseStyles, variantStyles[variant], sizeStyles[size], widthStyles, className)}
        disabled={disabled || loading}
        {...props}
      >
        {loading ? (
          <>
            <svg className="animate-spin -ml-1 mr-2 h-4 w-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
            <span>Loading...</span>
          </>
        ) : (
          <>
            {icon && iconPosition === 'left' && <span className="flex-shrink-0">{icon}</span>}
            <span>{children}</span>
            {icon && iconPosition === 'right' && <span className="flex-shrink-0">{icon}</span>}
          </>
        )}
      </button>
    );
  }
);

Button.displayName = 'Button';