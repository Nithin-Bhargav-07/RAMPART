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
            className="block text-xs font-semibold text-[#777777] dark:text-[#A1A5B5] uppercase tracking-wider"
          >
            {label}
          </label>
        )}
        <div className="relative rounded-md shadow-2xs">
          {leftIcon && (
            <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-[#999999] dark:text-[#777F90]">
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
                'bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] placeholder:text-[#999999] dark:placeholder:text-[#777F90]',
                'focus:outline-none focus:ring-2 focus:ring-[#1F1F1F] focus:border-[#1F1F1F] dark:focus:ring-white dark:focus:border-white',
                'disabled:cursor-not-allowed disabled:bg-[#F4F4F4] dark:disabled:bg-[#12151D] disabled:text-[#999999] dark:disabled:text-[#777F90]',
                error
                  ? 'border-[#EF727C] focus:ring-[#EF727C] focus:border-[#EF727C]'
                  : 'border-[#E5E5E5] dark:border-[#2B3241]',
                leftIcon ? 'pl-9' : 'pl-3',
                rightAction ? 'pr-10' : rightIcon ? 'pr-9' : error ? 'pr-10' : 'pr-3',
                'py-2',
                className
              )
            )}
            {...props}
          />
          {rightIcon && !rightAction && (
            <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-3 text-[#999999] dark:text-[#777F90]">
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
          <p className="text-xs text-[#EF727C] font-medium">{error}</p>
        )}
        {helperText && !error && (
          <p className="text-xs text-[#777777] dark:text-[#A1A5B5]">{helperText}</p>
        )}
      </div>
    );
  }
);

Input.displayName = 'Input';
