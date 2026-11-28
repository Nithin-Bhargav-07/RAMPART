import React from 'react';
import { Loader2 } from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'ghost' | 'destructive';
  size?: 'sm' | 'md' | 'lg';
  isLoading?: boolean;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      className,
      variant = 'primary',
      size = 'md',
      isLoading = false,
      leftIcon,
      rightIcon,
      disabled,
      children,
      ...props
    },
    ref
  ) => {
    const baseStyles =
      'inline-flex items-center justify-center font-medium rounded-md transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1F1F1F] dark:focus-visible:ring-white focus-visible:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none select-none';

    const variants = {
      primary:
        'bg-[#1F1F1F] hover:bg-[#333333] text-white dark:bg-white dark:hover:bg-[#E5E5E5] dark:text-[#1F1F1F] font-semibold shadow-xs',
      secondary:
        'bg-[#F6F7ED] text-[#1F1F1F] hover:bg-[#EAECE0] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#ECECF4] dark:hover:bg-[#282F40] dark:border-[#2B3241] font-medium shadow-2xs',
      outline:
        'border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] hover:bg-[#F4F4F4] dark:hover:bg-[#202635] shadow-2xs',
      ghost:
        'text-[#777777] dark:text-[#A1A5B5] hover:text-[#1F1F1F] dark:hover:text-[#ECECF4] hover:bg-[#F4F4F4] dark:hover:bg-[#202635]',
      destructive:
        'bg-[#EF727C] text-white hover:bg-[#e85f6a] active:bg-[#db4d58] shadow-xs',
    };

    const sizes = {
      sm: 'h-8 px-3 text-xs gap-1.5',
      md: 'h-9 px-4 text-sm gap-2',
      lg: 'h-11 px-6 text-base gap-2.5',
    };

    return (
      <button
        ref={ref}
        disabled={disabled || isLoading}
        className={twMerge(clsx(baseStyles, variants[variant], sizes[size], className))}
        {...props}
      >
        {isLoading ? (
          <Loader2 className="h-4 w-4 animate-spin text-current" />
        ) : (
          leftIcon
        )}
        {children}
        {!isLoading && rightIcon}
      </button>
    );
  }
);

Button.displayName = 'Button';
