import React from 'react';
import { Loader2, Shield } from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export interface LoadingStateProps {
  message?: string;
  fullScreen?: boolean;
  className?: string;
}

export const LoadingState: React.FC<LoadingStateProps> = ({
  message = 'Loading RAMPART...',
  fullScreen = false,
  className,
}) => {
  if (fullScreen) {
    return (
      <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-brand-ivory dark:bg-brand-slate-shell text-stone-900 dark:text-stone-100">
        <div className="flex items-center space-x-3 mb-6">
          <div className="h-10 w-10 rounded-lg bg-brand-teal flex items-center justify-center text-white shadow-md">
            <Shield className="h-6 w-6" />
          </div>
          <span className="text-xl font-bold tracking-wider font-mono text-stone-900 dark:text-stone-100">
            RAMPART
          </span>
        </div>
        <Loader2 className="h-7 w-7 animate-spin text-brand-teal mb-3" />
        <p className="text-xs uppercase tracking-widest font-mono text-stone-500 dark:text-stone-400">
          {message}
        </p>
      </div>
    );
  }

  return (
    <div
      className={twMerge(
        clsx(
          'flex flex-col items-center justify-center py-12 px-4 text-center text-stone-500 dark:text-stone-400',
          className
        )
      )}
    >
      <Loader2 className="h-6 w-6 animate-spin text-brand-teal mb-2.5" />
      <p className="text-xs font-mono uppercase tracking-wider">{message}</p>
    </div>
  );
};

export const Skeleton: React.FC<{ className?: string }> = ({ className }) => (
  <div
    className={twMerge(
      clsx('animate-pulse rounded bg-stone-200 dark:bg-slate-800/80', className)
    )}
  />
);
