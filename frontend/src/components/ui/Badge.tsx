import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'accent' | 'blue' | 'teal' | 'neutral' | 'outline';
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
    'bg-[#EAF1FA] text-[#477BC4] border-[#477BC4]/25 dark:bg-[#26364B] dark:text-[#83A9E8] dark:border-[#83A9E8]/35 font-medium';

  const variants = {
    accent: accentStyles,
    blue: accentStyles,
    teal: accentStyles, // alias to accent blue, eliminates teal
    neutral:
      'bg-[#F4F5F7] text-[#626C7A] border-[#E1E5EB] dark:bg-[#252D38] dark:text-[#A0A8B5] dark:border-[#303946]',
    outline:
      'border border-[#E1E5EB] dark:border-[#303946] text-[#626C7A] dark:text-[#A0A8B5] bg-transparent',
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
