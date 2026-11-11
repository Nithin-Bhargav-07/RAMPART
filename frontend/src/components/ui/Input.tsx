import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
  rightAction?: React.ReactNode;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  (
    {
      className,
      label,
      error,
      helperText,
      leftIcon,
      rightIcon,
      rightAction,
      id,
      disabled,
      ...props
    },
    ref
  ) => {
    const inputId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined);

    return (
      <div className="w-full space-y-1.5">
        {label && (
          <label
            htmlFor={inputId}
            className="block text-xs font-semibold text-stone-700 dark:text-stone-300 uppercase tracking-wider"
          >
            {label}
          </label>
        )}
        <div className="relative rounded-md shadow-xs">
          {leftIcon && (
            <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-stone-400 dark:text-stone-500">
              {leftIcon}
            </div>
          )}
          <input
            ref={ref}
            id={inputId}
            disabled={disabled}
            className={twMerge(
              clsx(
                'block w-full rounded-md border text-sm transition-colors',
                'bg-white dark:bg-brand-slate text-stone-900 dark:text-stone-100 placeholder:text-stone-400 dark:placeholder:text-stone-500',
                'focus:outline-none focus:ring-2 focus:ring-brand-teal focus:border-brand-teal',
                'disabled:cursor-not-allowed disabled:bg-stone-50 dark:disabled:bg-slate-900/50 disabled:text-stone-500',
                error
                  ? 'border-status-critical focus:ring-status-critical focus:border-status-critical'
                  : 'border-stone-300 dark:border-brand-slate-border',
                leftIcon ? 'pl-9' : 'pl-3',
                rightAction ? 'pr-10' : rightIcon ? 'pr-9' : error ? 'pr-10' : 'pr-3',
                'py-2',
                className
              )
            )}
            {...props}
          />
          {rightIcon && !rightAction && (
            <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-3 text-stone-400 dark:text-stone-500">
              {rightIcon}
            </div>
          )}
          {rightAction && (
            <div className="absolute inset-y-0 right-0 flex items-center pr-2.5">
              {rightAction}
            </div>
          )}
        </div>
        {error && (
          <p className="text-xs text-status-critical font-medium">{error}</p>
        )}
        {helperText && !error && (
          <p className="text-xs text-stone-500 dark:text-stone-400">{helperText}</p>
        )}
      </div>
    );
  }
);

Input.displayName = 'Input';
