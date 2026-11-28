import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'accent' | 'blue' | 'teal' | 'cyan' | 'neutral' | 'outline';
  size?: 'sm' | 'md';
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'neutral',
  size = 'md',
  className,
  ...props
}) => {
  const accentStyles =
    'bg-[#F6F7ED] text-[#1F1F1F] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#ECECF4] dark:border-[#2B3241] font-medium';

  const cyanStyles =
    'bg-[#E6F8FA] text-[#0E7490] border-[#55C6D8]/30 dark:bg-[#132832] dark:text-[#55C6D8] dark:border-[#55C6D8]/35 font-medium';

  const variants = {
    accent: accentStyles,
    blue: accentStyles,
    teal: accentStyles,
    cyan: cyanStyles,
    neutral:
      'bg-[#F4F4F4] text-[#777777] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]',
    outline:
      'border border-[#E5E5E5] dark:border-[#2B3241] text-[#777777] dark:text-[#A1A5B5] bg-transparent',
  };

  const sizes = {
    sm: 'px-2 py-0.5 text-2xs',
    md: 'px-2.5 py-0.5 text-xs',
  };

  return (
    <span
      className={twMerge(
        clsx(
          'inline-flex items-center font-medium rounded border tracking-normal',
          variants[variant],
          sizes[size],
          className
        )
      )}
      {...props}
    >
      {children}
    </span>
  );
};
