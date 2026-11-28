import React from 'react';
import { clsx } from 'clsx';

export interface RampartMarkProps extends React.SVGProps<SVGSVGElement> {
  className?: string;
  size?: number | string;
}

/**
 * Geometric RAMPART fortress mark.
 *
 * Distinctive geometric construction inspired by fortress ramparts and protective
 * architecture. Features a tripartite crenellated battlement and an integrated
 * upward progressive rollout gateway.
 */
export const RampartMark: React.FC<RampartMarkProps> = ({
  className,
  size = 20,
  ...props
}) => {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="currentColor"
      xmlns="http://www.w3.org/2000/svg"
      className={clsx('shrink-0', className)}
      aria-hidden="true"
      {...props}
    >
      <path
        fillRule="evenodd"
        clipRule="evenodd"
        d="M2 6.5C2 5.12 3.12 4 4.5 4H7V7H9.5V3C9.5 2.45 9.95 2 10.5 2H13.5C14.05 2 14.5 2.45 14.5 3V7H17V4H19.5C20.88 4 22 5.12 22 6.5V13.8C22 18.2 17.5 21.5 12 22C6.5 21.5 2 18.2 2 13.8V6.5ZM12 8.5L6.5 14H9.5V18.5H14.5V14H17.5L12 8.5Z"
      />
    </svg>
  );
};

export interface RampartLogoProps {
  className?: string;
  iconSize?: 'sm' | 'md' | 'lg';
  showWordmark?: boolean;
}

/**
 * Full RAMPART Brand Identity Lockup.
 *
 * Combines the geometric fortress emblem in minimal monochrome charcoal/white
 * with the confident monospaced wordmark.
 */
export const RampartLogo: React.FC<RampartLogoProps> = ({
  className,
  iconSize = 'md',
  showWordmark = true,
}) => {
  const sizeClasses = {
    sm: {
      box: 'h-7 w-7 rounded-lg',
      icon: 'h-4 w-4',
      text: 'text-base',
    },
    md: {
      box: 'h-9 w-9 rounded-xl',
      icon: 'h-5 w-5',
      text: 'text-lg',
    },
    lg: {
      box: 'h-11 w-11 rounded-xl',
      icon: 'h-6 w-6',
      text: 'text-xl',
    },
  }[iconSize];

  return (
    <div className={clsx('inline-flex items-center gap-2.5 group', className)}>
      <div
        className={clsx(
          sizeClasses.box,
          'bg-[#1F1F1F] dark:bg-white flex items-center justify-center text-white dark:text-[#1F1F1F] shadow-2xs group-hover:bg-[#333333] dark:group-hover:bg-[#E5E5E5] transition-all'
        )}
      >
        <RampartMark className={sizeClasses.icon} />
      </div>
      {showWordmark && (
        <span
          className={clsx(
            sizeClasses.text,
            'font-mono font-bold tracking-[0.18em] text-[#1F1F1F] dark:text-[#ECECF4] select-none transition-colors'
          )}
        >
          RAMPART
        </span>
      )}
    </div>
  );
};
