/**
 * Progress Components
 * Based on the CareerTwin AI design system
 */

import { type ReactNode, forwardRef, type HTMLAttributes } from 'react';
import { clsx } from 'clsx';

export interface ProgressBarProps extends HTMLAttributes<HTMLDivElement> {
  value: number;
  max?: number;
  label?: string;
  showValue?: boolean;
  variant?: 'default' | 'primary' | 'secondary' | 'warning' | 'success';
  size?: 'sm' | 'md' | 'lg';
  animated?: boolean;
}

export const ProgressBar = forwardRef<HTMLDivElement, ProgressBarProps>(
  (
    {
      value,
      max = 100,
      label,
      showValue = true,
      variant = 'default',
      size = 'md',
      animated = false,
      className,
      ...props
    },
    ref
  ) => {
    const percentage = Math.min(Math.max((value / max) * 100, 0), 100);

    const baseStyles = 'w-full rounded-full overflow-hidden bg-light-surface-container';

    const sizeStyles = {
      sm: 'h-1',
      md: 'h-2',
      lg: 'h-3',
    };

    const variantStyles = {
      default: 'bg-light-primary',
      primary: 'bg-light-primary',
      secondary: 'bg-light-secondary',
      warning: 'bg-light-warning',
      success: 'bg-light-success',
    };

    const animatedStyles = animated ? 'animate-pulse' : '';

    return (
      <div ref={ref} className={clsx(className)} {...props}>
        {label && (
          <div className="flex items-center justify-between mb-gutter-xs">
            <span className="font-body text-body-sm text-light-on-surface">{label}</span>
            {showValue && (
              <span className="font-mono text-mono-sm text-light-on-surface-variant tabular-nums">
                {Math.round(percentage)}%
              </span>
            )}
          </div>
        )}
        <div className={clsx(baseStyles, sizeStyles[size])} role="progressbar" aria-valuenow={percentage} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
          <div
            className={clsx('h-full rounded-full transition-all duration-500 ease-out', variantStyles[variant], animatedStyles)}
            style={{ width: `${percentage}%` }}
          />
        </div>
      </div>
    );
  }
);

ProgressBar.displayName = 'ProgressBar';

// ============================================
// Skill Progress Bar - horizontal competency bar
// ============================================

export interface SkillProgressProps {
  skill: string;
  current: number;
  target: number;
  max?: number;
  label?: string;
  showValues?: boolean;
}

export function SkillProgress({ skill, current, target, max = 100, label, showValues = true }: SkillProgressProps) {
  const currentPercent = Math.min(Math.max((current / max) * 100, 0), 100);
  const targetPercent = Math.min(Math.max((target / max) * 100, 0), 100);

  return (
    <div className="grid grid-cols-12 items-center gap-gutter-sm">
      <span className="col-span-4 sm:col-span-3 font-body text-body-sm text-light-on-surface">{skill}</span>
      <div className="col-span-6 sm:col-span-7 h-3 rounded-sm bg-light-surface-container relative overflow-hidden">
        {/* Target background */}
        <div className="h-full bg-light-surface-container-highest rounded-sm" style={{ width: `${targetPercent}%` }} />
        {/* Current progress */}
        <div className="h-full bg-light-primary rounded-sm absolute top-0 left-0" style={{ width: `${currentPercent}%` }} />
      </div>
      {showValues && (
        <span className="col-span-2 text-right font-mono text-mono-sm text-light-on-surface-variant tabular-nums">
          {current} / {target}
        </span>
      )}
    </div>
  );
}

// ============================================
// Circular Progress
// ============================================

export interface CircularProgressProps {
  value: number;
  max?: number;
  size?: number;
  strokeWidth?: number;
  variant?: 'default' | 'primary' | 'secondary' | 'warning' | 'success';
  label?: ReactNode;
  showValue?: boolean;
}

export function CircularProgress({
  value,
  max = 100,
  size = 64,
  strokeWidth = 6,
  variant = 'default',
  label,
  showValue = true,
}: CircularProgressProps) {
  const percentage = Math.min(Math.max((value / max) * 100, 0), 100);
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (percentage / 100) * circumference;

  const variantStyles = {
    default: 'text-light-primary',
    primary: 'text-light-primary',
    secondary: 'text-light-secondary',
    warning: 'text-light-warning',
    success: 'text-light-success',
  };

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg className="transform -rotate-90" width={size} height={size}>
        <circle
          className="text-light-surface-container"
          strokeWidth={strokeWidth}
          stroke="currentColor"
          fill="none"
          cx={size / 2}
          cy={size / 2}
          r={radius}
        />
        <circle
          className={clsx('transition-all duration-500 ease-out', variantStyles[variant])}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          stroke="currentColor"
          fill="none"
          cx={size / 2}
          cy={size / 2}
          r={radius}
          style={{ strokeDasharray: circumference, strokeDashoffset: offset }}
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">
        {label || (showValue && (
          <span className="font-mono text-mono-md tabular-nums" style={{ fontSize: size * 0.2 }}>
            {Math.round(percentage)}%
          </span>
        ))}
      </div>
    </div>
  );
}