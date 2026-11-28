import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  error?: string;
  helperText?: string;
}

export const Select = React.forwardRef<HTMLSelectElement, SelectProps>(
  ({ className, label, error, helperText, id, children, ...props }, ref) => {
    const selectId = id || (label ? label.toLowerCase().replace(/\s+/g, '-') : undefined);

    return (
      <div className="w-full space-y-1.5">
        {label && (
          <label
            htmlFor={selectId}
            className="block text-xs font-semibold text-[#777777] dark:text-[#A1A5B5] uppercase tracking-wider"
          >
            {label}
          </label>
        )}
        <select
          ref={ref}
          id={selectId}
          className={twMerge(
            clsx(
              'block w-full rounded-md border text-sm transition-colors',
              'bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4]',
              'focus:outline-none focus:ring-2 focus:ring-[#1F1F1F] focus:border-[#1F1F1F] dark:focus:ring-white dark:focus:border-white',
              'disabled:cursor-not-allowed disabled:bg-[#F4F4F4] dark:disabled:bg-[#12151D] disabled:text-[#999999] dark:disabled:text-[#777F90]',
              error
                ? 'border-[#EF727C] focus:ring-[#EF727C] focus:border-[#EF727C]'
                : 'border-[#E5E5E5] dark:border-[#2B3241]',
              'px-3 py-2',
              className
            )
          )}
          {...props}
        >
          {children}
        </select>
        {error && <p className="text-xs text-[#EF727C] font-medium">{error}</p>}
        {helperText && !error && (
          <p className="text-xs text-[#777777] dark:text-[#A1A5B5]">{helperText}</p>
        )}
      </div>
    );
  }
);

Select.displayName = 'Select';
