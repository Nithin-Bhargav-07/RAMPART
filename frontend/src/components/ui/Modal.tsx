import React, { useEffect } from 'react';
import { X } from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  description?: string;
  children: React.ReactNode;
  maxWidth?: 'sm' | 'md' | 'lg' | 'xl';
}

export const Modal: React.FC<ModalProps> = ({
  isOpen,
  onClose,
  title,
  description,
  children,
  maxWidth = 'md',
}) => {
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    if (isOpen) {
      document.body.style.overflow = 'hidden';
      window.addEventListener('keydown', handleKeyDown);
    }
    return () => {
      document.body.style.overflow = 'unset';
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const maxWidthStyles = {
    sm: 'max-w-sm',
    md: 'max-w-md',
    lg: 'max-w-lg',
    xl: 'max-w-xl',
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6">
      {/* Frosted Backdrop */}
      <div
        className="fixed inset-0 bg-[#0D0F14]/75 backdrop-blur-xs transition-opacity animate-in fade-in"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Dialog Shell */}
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={title ? 'modal-title' : undefined}
        className={twMerge(
          clsx(
            'relative z-50 w-full rounded-xl bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4]',
            'border border-[#E5E5E5] dark:border-[#2B3241] shadow-xl',
            'flex max-h-[calc(100dvh-2rem)] flex-col overflow-hidden',
            'p-6 sm:p-6 transition-all duration-200 animate-in zoom-in-95',
            maxWidthStyles[maxWidth]
          )
        )}
      >
        <div className="flex shrink-0 items-start justify-between pb-3">
          <div>
            {title && (
              <h3 id="modal-title" className="text-lg font-semibold tracking-tight text-[#1F1F1F] dark:text-[#ECECF4]">
                {title}
              </h3>
            )}
            {description && (
              <p className="text-xs text-[#777777] dark:text-[#A1A5B5] mt-1">
                {description}
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1.5 text-[#999999] hover:text-[#1F1F1F] dark:hover:text-[#ECECF4] hover:bg-[#F4F4F4] dark:hover:bg-[#202635] transition-colors"
            aria-label="Close dialog"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-2 min-h-0 flex-1 overflow-y-auto overscroll-contain pr-1 -mr-1">
          {children}
        </div>
      </div>
    </div>
  );
};
