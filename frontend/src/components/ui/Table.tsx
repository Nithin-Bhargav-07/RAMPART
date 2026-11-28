import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export const Table = React.forwardRef<HTMLTableElement, React.HTMLAttributes<HTMLTableElement>>(
  ({ className, ...props }, ref) => (
    <div className="w-full overflow-auto rounded-lg border border-[#E5E5E5] dark:border-[#2B3241]">
      <table
        ref={ref}
        className={twMerge(clsx('w-full caption-bottom text-sm text-left border-collapse', className))}
        {...props}
      />
    </div>
  )
);
Table.displayName = 'Table';

export const TableHeader = React.forwardRef<
  HTMLTableSectionElement,
  React.HTMLAttributes<HTMLTableSectionElement>
>(({ className, ...props }, ref) => (
  <thead
    ref={ref}
    className={twMerge(
      clsx(
        'bg-[#F4F4F4] dark:bg-[#202635] text-[#777777] dark:text-[#A1A5B5] border-b border-[#E5E5E5] dark:border-[#2B3241] text-xs uppercase font-semibold tracking-wider font-mono',
        className
      )
    )}
    {...props}
  />
));
TableHeader.displayName = 'TableHeader';

export const TableBody = React.forwardRef<
  HTMLTableSectionElement,
  React.HTMLAttributes<HTMLTableSectionElement>
>(({ className, ...props }, ref) => (
  <tbody
    ref={ref}
    className={twMerge(
      clsx('divide-y divide-[#E5E5E5] dark:divide-[#2B3241] bg-white dark:bg-[#191E29]', className)
    )}
    {...props}
  />
));
TableBody.displayName = 'TableBody';

export const TableRow = React.forwardRef<HTMLTableRowElement, React.HTMLAttributes<HTMLTableRowElement>>(
  ({ className, ...props }, ref) => (
    <tr
      ref={ref}
      className={twMerge(
        clsx(
          'transition-colors hover:bg-[#F4F4F4] dark:hover:bg-[#202635]',
          className
        )
      )}
      {...props}
    />
  )
);
TableRow.displayName = 'TableRow';

export const TableHead = React.forwardRef<
  HTMLTableCellElement,
  React.ThHTMLAttributes<HTMLTableCellElement>
>(({ className, ...props }, ref) => (
  <th
    ref={ref}
    className={twMerge(clsx('h-10 px-4 py-2 font-medium text-xs text-[#777777] dark:text-[#A1A5B5]', className))}
    {...props}
  />
));
TableHead.displayName = 'TableHead';

export const TableCell = React.forwardRef<
  HTMLTableCellElement,
  React.TdHTMLAttributes<HTMLTableCellElement>
>(({ className, ...props }, ref) => (
  <td
    ref={ref}
    className={twMerge(clsx('p-4 py-3 align-middle text-[#1F1F1F] dark:text-[#ECECF4] text-sm font-sans', className))}
    {...props}
  />
));
TableCell.displayName = 'TableCell';
