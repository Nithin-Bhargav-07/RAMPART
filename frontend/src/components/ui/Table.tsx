import React from 'react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export const Table = React.forwardRef<HTMLTableElement, React.HTMLAttributes<HTMLTableElement>>(
  ({ className, ...props }, ref) => (
    <div className="w-full overflow-auto rounded-lg border border-stone-200 dark:border-brand-slate-border">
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
        'bg-stone-50/90 dark:bg-brand-slate-card text-stone-600 dark:text-stone-300 border-b border-stone-200 dark:border-brand-slate-border text-xs uppercase font-semibold tracking-wider',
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
      clsx('divide-y divide-stone-100 dark:divide-slate-800 bg-white dark:bg-brand-slate-card/50', className)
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
          'transition-colors hover:bg-stone-50/80 dark:hover:bg-slate-800/60',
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
    className={twMerge(clsx('h-10 px-4 py-2 font-medium text-xs text-stone-500 dark:text-stone-400', className))}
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
    className={twMerge(clsx('p-4 py-3 align-middle text-stone-800 dark:text-stone-200 text-sm font-sans', className))}
    {...props}
  />
));
TableCell.displayName = 'TableCell';
