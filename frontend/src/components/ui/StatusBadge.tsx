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
    'bg-[#F4F5F7] text-[#626C7A] border-[#E1E5EB] dark:bg-[#252D38] dark:text-[#A0A8B5] dark:border-[#303946]';
  let dotStyles = 'bg-[#8992A0] dark:bg-[#737E8D]';
  let IconComponent = HelpCircle;

  if (['HEALTHY', 'READY', 'CONNECTED', 'STABLE', 'PROCEED', 'PASSED'].includes(normStatus)) {
    variantStyles =
      'bg-[#EBF6F1] text-[#245942] border-[#B6DEC9] dark:bg-[#1B2B23] dark:text-[#7BCBB0] dark:border-[#2D4A3B]';
    dotStyles = 'bg-[#55A985]';
    IconComponent = CheckCircle2;
  } else if (['WARNING', 'AT_RISK', 'HOLD', 'PENDING', 'CANARY', 'STALE'].includes(normStatus)) {
    variantStyles =
      'bg-[#FCF7ED] text-[#7D5715] border-[#F2D79E] dark:bg-[#2C2417] dark:text-[#E6C078] dark:border-[#4D3E25]';
    dotStyles = 'bg-[#D6A34D]';
    IconComponent = AlertTriangle;
  } else if (['CRITICAL', 'BLOCKED', 'FAILED', 'ROLLBACK', 'AUTH_FAILED', 'CONNECTION_FAILED', 'AUTHENTICATION_FAILED'].includes(normStatus)) {
    variantStyles =
      'bg-[#FDF1F2] text-[#8B2127] border-[#F4B6BA] dark:bg-[#2D1B1E] dark:text-[#F09B9F] dark:border-[#4F2B30]';
    dotStyles = 'bg-[#E36B72]';
    IconComponent = AlertOctagon;
  } else if (['IN_PROGRESS', 'EVALUATING', 'TESTING'].includes(normStatus)) {
    variantStyles =
      'bg-[#EAF1FA] text-[#477BC4] border-[#477BC4]/30 dark:bg-[#26364B] dark:text-[#83A9E8] dark:border-[#83A9E8]/40';
    dotStyles = 'bg-[#477BC4] dark:bg-[#83A9E8]';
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
