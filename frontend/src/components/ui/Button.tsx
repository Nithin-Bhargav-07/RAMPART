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
      'inline-flex items-center justify-center font-medium rounded-md transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] focus-visible:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none select-none';

    const variants = {
      primary:
        'bg-[#477BC4] hover:bg-[#356BAF] text-white dark:bg-[#83A9E8] dark:hover:bg-[#9AB9ED] dark:text-[#111318] font-semibold shadow-xs',
      secondary:
        'bg-[#EAF1FA] text-[#477BC4] hover:bg-[#dbe7f7] border border-[#477BC4]/25 dark:bg-[#26364B] dark:text-[#83A9E8] dark:hover:bg-[#2f425b] dark:border-[#83A9E8]/35 font-medium shadow-2xs',
      outline:
        'border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] hover:bg-[#F9FAFB] dark:hover:bg-[#252D38] shadow-2xs',
      ghost:
        'text-[#626C7A] dark:text-[#A0A8B5] hover:text-[#202630] dark:hover:text-[#F1F3F6] hover:bg-[#EAF1FA]/60 dark:hover:bg-[#252D38]',
      destructive:
        'bg-[#E36B72] text-white hover:bg-[#d65961] active:bg-[#c44951] shadow-xs',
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
