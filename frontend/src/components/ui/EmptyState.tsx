import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { HelpCircle } from 'lucide-react';

export interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
  className?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon,
  title,
  description,
  action,
  className,
}) => {
  return (
    <div
      className={twMerge(
        clsx(
          'flex flex-col items-center justify-center p-8 sm:p-12 text-center rounded-xl border border-dashed',
          'border-stone-200 dark:border-brand-slate-border bg-stone-50/50 dark:bg-brand-slate-card/30',
          className
        )
      )}
    >
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-stone-100 dark:bg-slate-800 text-stone-500 dark:text-stone-400 mb-4">
        {icon || <HelpCircle className="h-6 w-6" />}
      </div>
      <h3 className="text-base font-semibold text-stone-900 dark:text-stone-100 mb-1">
        {title}
      </h3>
      <p className="text-xs text-stone-500 dark:text-stone-400 max-w-sm mb-5 leading-relaxed">
        {description}
      </p>
      {action && <div>{action}</div>}
    </div>
  );
};
