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

  let variantStyles =
    'bg-[#F4F5F7] text-[#626C7A] border-[#E1E5EB] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]';
  let dotStyles = 'bg-[#9299A8]';
  let IconComponent = HelpCircle;

  if (
    [
      'HEALTHY',
      'READY',
      'CONNECTED',
      'STABLE',
      'PROCEED',
      'CONTINUE',
      'PASSED',
      'AVAILABLE',
      'SUFFICIENT',
      'VALID',
      'VERIFIED',
      'RUNNING',
      'SUCCESSFULLY_COMPLETED',
    ].includes(normStatus)
  ) {
    variantStyles =
      'bg-[#EBF6F1] text-[#245942] border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437]';
    dotStyles = 'bg-[#59B99A]';
    IconComponent = CheckCircle2;
  } else if (
    [
      'WARNING',
      'AT_RISK',
      'HOLD',
      'INVESTIGATE',
      'PENDING',
      'CANARY',
      'STALE',
      'PAUSE_ROLLOUT',
      'INSUFFICIENT',
    ].includes(normStatus)
  ) {
    variantStyles =
      'bg-[#FCF7ED] text-[#7D5715] border-[#F2D79E] dark:bg-[#282216] dark:text-[#E6B45C] dark:border-[#463923]';
    dotStyles = 'bg-[#E6B45C]';
    IconComponent = AlertTriangle;
  } else if (
    [
      'CRITICAL',
      'BLOCKED',
      'FAILED',
      'ROLLBACK',
      'ROLLBACK_RECOMMENDED',
      'INVALID',
      'TAMPERED',
      'AUTH_FAILED',
      'CONNECTION_FAILED',
      'AUTHENTICATION_FAILED',
    ].includes(normStatus)
  ) {
    variantStyles =
      'bg-[#FDF1F2] text-[#8B2127] border-[#F4B6BA] dark:bg-[#2B171A] dark:text-[#EF727C] dark:border-[#4E2228]';
    dotStyles = 'bg-[#EF727C]';
    IconComponent = AlertOctagon;
  } else if (
    ['IN_PROGRESS', 'EVALUATING', 'TESTING', 'OPERATOR_RECORDED'].includes(normStatus)
  ) {
    variantStyles =
      'bg-[#E6F8FA] text-[#0E7490] border-[#55C6D8]/30 dark:bg-[#132832] dark:text-[#55C6D8] dark:border-[#1F3F4D]';
    dotStyles = 'bg-[#55C6D8]';
    IconComponent = RefreshCw;
  } else if (
    [
      'INSUFFICIENT_EVIDENCE',
      'UNVERIFIED',
      'MISSING',
      'UNAVAILABLE',
      'DISABLED',
      'NOT_EVALUATED',
      'UNKNOWN',
      'STOPPED',
      'NONE',
      'SIMULATED',
      'SYSTEM_GENERATED',
    ].includes(normStatus)
  ) {
    variantStyles =
      'bg-[#F4F5F7] text-[#626C7A] border-[#E1E5EB] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]';
    dotStyles = 'bg-[#9299A8]';
    IconComponent = HelpCircle;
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
