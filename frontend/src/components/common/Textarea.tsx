/**
 * Textarea Component
 * Based on the CareerTwin AI design system
 */

import { forwardRef, type TextareaHTMLAttributes, type ReactNode } from 'react';
import { clsx } from 'clsx';

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
  helperText?: string;
  fullWidth?: boolean;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  (
    {
      label,
      error,
      helperText,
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

    return (
      <div className={clsx(fullWidth ? 'w-full' : '', className)}>
        {label && (
          <label htmlFor={inputId} className="block text-label-md text-light-on-surface mb-gutter-xs">
            {label}
          </label>
        )}
        <textarea
          ref={ref}
          id={inputId}
          className={clsx(baseStyles, errorStyles, 'px-gutter-md py-gutter-sm')}
          aria-invalid={error ? 'true' : 'false'}
          aria-describedby={error ? `${inputId}-error` : helperText ? `${inputId}-helper` : undefined}
          {...props}
        />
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

Textarea.displayName = 'Textarea';