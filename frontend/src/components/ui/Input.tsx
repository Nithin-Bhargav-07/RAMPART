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
            className="block text-xs font-semibold text-[#626C7A] dark:text-[#A0A8B5] uppercase tracking-wider"
          >
            {label}
          </label>
        )}
        <div className="relative rounded-md shadow-2xs">
          {leftIcon && (
            <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-[#8992A0] dark:text-[#737E8D]">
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
                'bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] placeholder:text-[#8992A0] dark:placeholder:text-[#737E8D]',
                'focus:outline-none focus:ring-2 focus:ring-[#477BC4] focus:border-[#477BC4] dark:focus:ring-[#83A9E8] dark:focus:border-[#83A9E8]',
                'disabled:cursor-not-allowed disabled:bg-[#F9FAFB] dark:disabled:bg-[#191D25] disabled:text-[#8992A0] dark:disabled:text-[#737E8D]',
                error
                  ? 'border-[#E36B72] focus:ring-[#E36B72] focus:border-[#E36B72]'
                  : 'border-[#E1E5EB] dark:border-[#303946]',
                leftIcon ? 'pl-9' : 'pl-3',
                rightAction ? 'pr-10' : rightIcon ? 'pr-9' : error ? 'pr-10' : 'pr-3',
                'py-2',
                className
              )
            )}
            {...props}
          />
          {rightIcon && !rightAction && (
            <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-3 text-[#8992A0] dark:text-[#737E8D]">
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
          <p className="text-xs text-[#E36B72] font-medium">{error}</p>
        )}
        {helperText && !error && (
          <p className="text-xs text-[#626C7A] dark:text-[#A0A8B5]">{helperText}</p>
        )}
      </div>
    );
  }
);

Input.displayName = 'Input';
