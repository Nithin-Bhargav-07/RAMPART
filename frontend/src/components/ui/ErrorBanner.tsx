import React, { useState } from 'react';
import { AlertCircle, X, ChevronDown, ChevronUp } from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export interface ErrorBannerProps {
  title?: string;
  message: string;
  details?: unknown;
  onDismiss?: () => void;
  className?: string;
}

export const ErrorBanner: React.FC<ErrorBannerProps> = ({
  title = 'An error occurred',
  message,
  details,
  onDismiss,
  className,
}) => {
  const [showDetails, setShowDetails] = useState(false);

  return (
    <div
      role="alert"
      className={twMerge(
        clsx(
          'rounded-lg border p-4 transition-all',
          'bg-rose-50 border-rose-200 text-rose-900',
          'dark:bg-rose-950/40 dark:border-rose-800/80 dark:text-rose-200',
          className
        )
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <AlertCircle className="h-5 w-5 text-status-critical mt-0.5 shrink-0" />
          <div className="space-y-1">
            <h4 className="text-sm font-semibold leading-tight">{title}</h4>
            <p className="text-xs text-rose-800 dark:text-rose-300 leading-relaxed font-sans">
              {message}
            </p>

            {details ? (
              <div className="pt-2">
                <button
                  type="button"
                  onClick={() => setShowDetails((prev) => !prev)}
                  className="inline-flex items-center gap-1 text-2xs font-mono font-medium underline text-rose-700 dark:text-rose-300 hover:text-rose-900 dark:hover:text-rose-100"
                >
                  {showDetails ? (
                    <>
                      <ChevronUp className="h-3 w-3" /> Hide technical details
                    </>
                  ) : (
                    <>
                      <ChevronDown className="h-3 w-3" /> View technical details
                    </>
                  )}
                </button>
                {showDetails && (
                  <pre className="mt-2 p-2 rounded bg-rose-100/60 dark:bg-rose-900/40 text-2xs font-mono overflow-auto max-h-40 border border-rose-200 dark:border-rose-800 text-rose-900 dark:text-rose-100">
                    {typeof details === 'string' ? details : JSON.stringify(details, null, 2)}
                  </pre>
                )}
              </div>
            ) : null}
          </div>
        </div>

        {onDismiss && (
          <button
            type="button"
            onClick={onDismiss}
            className="rounded p-1 text-rose-500 hover:text-rose-800 hover:bg-rose-100 dark:hover:bg-rose-900/50 transition-colors shrink-0"
            aria-label="Dismiss alert"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  );
};
