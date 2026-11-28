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
      <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-[#F4F4F4] dark:bg-[#0D0F14] text-[#1F1F1F] dark:text-[#ECECF4]">
        <div className="flex items-center space-x-3 mb-6">
          <div className="h-10 w-10 rounded-lg bg-[#1F1F1F] dark:bg-white flex items-center justify-center text-white dark:text-[#1F1F1F] shadow-sm">
            <Shield className="h-6 w-6" />
          </div>
          <span className="text-xl font-bold tracking-wider font-mono text-[#1F1F1F] dark:text-[#ECECF4]">
            RAMPART
          </span>
        </div>
        <Loader2 className="h-7 w-7 animate-spin text-[#1F1F1F] dark:text-white mb-3" />
        <p className="text-xs uppercase tracking-widest font-mono text-[#777777] dark:text-[#A1A5B5]">
          {message}
        </p>
      </div>
    );
  }

  return (
    <div
      className={twMerge(
        clsx(
          'flex flex-col items-center justify-center py-12 px-4 text-center text-[#777777] dark:text-[#A1A5B5]',
          className
        )
      )}
    >
      <Loader2 className="h-6 w-6 animate-spin text-[#1F1F1F] dark:text-white mb-2.5" />
      <p className="text-xs font-mono uppercase tracking-wider">{message}</p>
    </div>
  );
};

export const Skeleton: React.FC<{ className?: string }> = ({ className }) => (
  <div
    className={twMerge(
      clsx('animate-pulse rounded bg-[#E5E5E5] dark:bg-[#202635]', className)
    )}
  />
);
