import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { CheckCircle2, AlertTriangle, AlertOctagon, HelpCircle, RefreshCw } from 'lucide-react';
import type { StatusLevel } from '../../types/domain';

export interface StatusBadgeProps {
  status: StatusLevel | string;
  label?: string;
  size?: 'sm' | 'md';
  showDot?: boolean;
  showIcon?: boolean;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  status,
  label,
  size = 'md',
  showDot = false,
  showIcon = true,
  className,
}) => {
  const normStatus = (status || '').toUpperCase();

  let variantStyles = 'bg-status-insufficient-soft text-status-insufficient-text border-status-insufficient-border dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700';
  let dotStyles = 'bg-status-insufficient';
  let IconComponent = HelpCircle;

  if (['HEALTHY', 'READY', 'CONNECTED', 'STABLE', 'PROCEED', 'PASSED'].includes(normStatus)) {
    variantStyles = 'bg-status-healthy-soft text-status-healthy-text border-status-healthy-border dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800';
    dotStyles = 'bg-status-healthy';
    IconComponent = CheckCircle2;
  } else if (['WARNING', 'AT_RISK', 'HOLD', 'PENDING', 'CANARY'].includes(normStatus)) {
    variantStyles = 'bg-status-warning-soft text-status-warning-text border-status-warning-border dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800';
    dotStyles = 'bg-status-warning';
    IconComponent = AlertTriangle;
  } else if (['CRITICAL', 'BLOCKED', 'FAILED', 'ROLLBACK'].includes(normStatus)) {
    variantStyles = 'bg-status-critical-soft text-status-critical-text border-status-critical-border dark:bg-rose-950/40 dark:text-rose-300 dark:border-rose-800';
    dotStyles = 'bg-status-critical';
    IconComponent = AlertOctagon;
  } else if (['IN_PROGRESS', 'EVALUATING'].includes(normStatus)) {
    variantStyles = 'bg-blue-50 text-brand-blue border-blue-200 dark:bg-blue-950/40 dark:text-blue-300 dark:border-blue-800';
    dotStyles = 'bg-brand-blue';
    IconComponent = RefreshCw;
  }

  const sizeStyles = {
    sm: 'px-2 py-0.5 text-xs font-medium gap-1',
    md: 'px-2.5 py-1 text-xs font-semibold gap-1.5',
  };

  const displayText = label || normStatus.replace(/_/g, ' ');

  return (
    <span
      className={twMerge(
        clsx(
          'inline-flex items-center rounded-full border tracking-wide uppercase font-mono shadow-2xs',
          variantStyles,
          sizeStyles[size],
          className
        )
      )}
    >
      {showDot && (
        <span className={clsx('h-1.5 w-1.5 rounded-full animate-pulse', dotStyles)} />
      )}
      {showIcon && !showDot && (
        <IconComponent className={clsx(size === 'sm' ? 'h-3 w-3' : 'h-3.5 w-3.5')} />
      )}
      <span>{displayText}</span>
    </span>
  );
};
