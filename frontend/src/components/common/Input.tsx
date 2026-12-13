/**
 * Input Component
 * Based on the CareerTwin AI design system
 */

import { forwardRef, type InputHTMLAttributes, type ReactNode } from 'react';
import { clsx } from 'clsx';

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
  icon?: ReactNode;
  iconPosition?: 'left' | 'right';
  fullWidth?: boolean;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  (
    {
      label,
      error,
      helperText,
      icon,
      iconPosition = 'left',
      fullWidth = true,
      className,
      id,
      ...props
    },
    ref
  ) => {
    const inputId = id || label?.toLowerCase().replace(/\s+/g, '-');

    const baseStyles = `
      w-full rounded border bg-light-surface text-light-on-surface placeholder:text-light-outline
      transition-state
      focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary
      disabled:bg-light-surface-container-low disabled:cursor-not-allowed
    `;

    const errorStyles = error
      ? 'border-light-error focus:ring-light-error focus:border-light-error'
      : 'border-light-outline-variant';

    const iconStyles = iconPosition === 'left' ? 'pl-10' : 'pr-10';

    return (
      <div className={clsx(fullWidth ? 'w-full' : '', className)}>
        {label && (
          <label htmlFor={inputId} className="block text-label-md text-light-on-surface mb-gutter-xs">
            {label}
          </label>
        )}
        <div className="relative">
          {icon && iconPosition === 'left' && (
            <div className="absolute left-gutter-md top-1/2 -translate-y-1/2 text-light-outline pointer-events-none">
              {icon}
            </div>
          )}
          <input
            ref={ref}
            id={inputId}
            className={clsx(baseStyles, errorStyles, iconStyles, 'px-gutter-md py-gutter-sm')}
            aria-invalid={error ? 'true' : 'false'}
            aria-describedby={error ? `${inputId}-error` : helperText ? `${inputId}-helper` : undefined}
            {...props}
          />
          {icon && iconPosition === 'right' && (
            <div className="absolute right-gutter-md top-1/2 -translate-y-1/2 text-light-outline pointer-events-none">
              {icon}
            </div>
          )}
        </div>
        {error && (
          <p id={`${inputId}-error`} className="mt-gutter-xs text-label-sm text-light-error" role="alert">
            {error}
          </p>
        )}
        {helperText && !error && (
          <p id={`${inputId}-helper`} className="mt-gutter-xs text-label-sm text-light-outline">
            {helperText}
          </p>
        )}
      </div>
    );
  }
);

Input.displayName = 'Input';