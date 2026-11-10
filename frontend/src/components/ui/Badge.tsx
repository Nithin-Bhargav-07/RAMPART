import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'teal' | 'blue' | 'neutral' | 'outline';
  size?: 'sm' | 'md';
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'neutral',
  size = 'md',
  className,
  ...props
}) => {
  const variants = {
    teal: 'bg-brand-teal-soft text-brand-teal-dark border-brand-teal/20 dark:bg-brand-teal/20 dark:text-teal-300 dark:border-brand-teal/40',
    blue: 'bg-brand-blue-soft text-brand-blue-dark border-brand-blue/20 dark:bg-brand-blue/20 dark:text-blue-300 dark:border-brand-blue/40',
    neutral: 'bg-stone-100 text-stone-700 border-stone-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
    outline: 'border border-stone-300 dark:border-brand-slate-border text-stone-600 dark:text-stone-300 bg-transparent',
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
