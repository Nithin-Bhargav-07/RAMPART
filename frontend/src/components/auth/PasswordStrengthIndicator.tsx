import React from 'react';
import { clsx } from 'clsx';
import { PasswordStrengthResult } from '../../utils/passwordStrength';

interface PasswordStrengthIndicatorProps {
  strength: PasswordStrengthResult;
  showWhenEmpty?: boolean;
}

export const PasswordStrengthIndicator: React.FC<PasswordStrengthIndicatorProps> = ({
  strength,
  showWhenEmpty = true,
}) => {
  if (!showWhenEmpty && strength.score === 0) {
    return null;
  }

  return (
    <div className="space-y-1.5 pt-1" aria-live="polite">
      {/* Header: Label & Level */}
      <div className="flex items-center justify-between text-2xs font-mono">
        <span className="text-stone-500 dark:text-stone-400 uppercase tracking-wider font-semibold">
          Password Strength
        </span>
        <span
          className={clsx(
            'font-semibold uppercase tracking-wider transition-colors',
            strength.textColorClass
          )}
        >
          {strength.label}
        </span>
      </div>

      {/* 4-bar segment progress meter */}
      <div
        className="grid grid-cols-4 gap-1.5 h-1.5 w-full"
        role="progressbar"
        aria-valuenow={strength.score}
        aria-valuemin={0}
        aria-valuemax={4}
        aria-valuetext={strength.score === 0 ? 'No password entered' : strength.label}
      >
        {[1, 2, 3, 4].map((step) => {
          const isFilled = strength.score > 0 && step <= strength.score;
          return (
            <div
              key={step}
              className={clsx(
                'h-full rounded-full transition-all duration-300',
                isFilled ? strength.barColorClass : 'bg-stone-200 dark:bg-stone-700/60'
              )}
            />
          );
        })}
      </div>

      {/* Advisory feedback message */}
      <p className="text-2xs text-stone-500 dark:text-stone-400 leading-relaxed font-sans">
        {strength.feedback}
      </p>
    </div>
  );
};
