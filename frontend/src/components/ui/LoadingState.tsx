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
      <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-[#F4F5F7] dark:bg-[#111318] text-[#202630] dark:text-[#F1F3F6]">
        <div className="flex items-center space-x-3 mb-6">
          <div className="h-10 w-10 rounded-lg bg-[#477BC4] dark:bg-[#83A9E8] flex items-center justify-center text-white dark:text-[#111318] shadow-sm">
            <Shield className="h-6 w-6" />
          </div>
          <span className="text-xl font-bold tracking-wider font-mono text-[#202630] dark:text-[#F1F3F6]">
            RAMPART
          </span>
        </div>
        <Loader2 className="h-7 w-7 animate-spin text-[#477BC4] dark:text-[#83A9E8] mb-3" />
        <p className="text-xs uppercase tracking-widest font-mono text-[#626C7A] dark:text-[#A0A8B5]">
          {message}
        </p>
      </div>
    );
  }

  return (
    <div
      className={twMerge(
        clsx(
          'flex flex-col items-center justify-center py-12 px-4 text-center text-[#626C7A] dark:text-[#A0A8B5]',
          className
        )
      )}
    >
      <Loader2 className="h-6 w-6 animate-spin text-[#477BC4] dark:text-[#83A9E8] mb-2.5" />
      <p className="text-xs font-mono uppercase tracking-wider">{message}</p>
    </div>
  );
};

export const Skeleton: React.FC<{ className?: string }> = ({ className }) => (
  <div
    className={twMerge(
      clsx('animate-pulse rounded bg-[#E1E5EB] dark:bg-[#252D38]', className)
    )}
  />
);
