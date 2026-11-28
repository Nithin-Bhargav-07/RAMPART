import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronLeft, ChevronRight, Compass, X, Eye } from 'lucide-react';
import { useDemo } from '../../context/DemoContext';
import { Button } from '../ui';

export const GuidedWalkthroughBar: React.FC = () => {
  const navigate = useNavigate();
  const {
    demoStatus,
    walkthroughOpen,
    walkthroughStepIndex,
    setWalkthroughOpen,
    setWalkthroughStepIndex,
  } = useDemo();

  if (!demoStatus?.active || !walkthroughOpen || !demoStatus.active_scenario) {
    return null;
  }

  const steps = demoStatus.active_scenario.walkthrough_steps;
  if (!steps || steps.length === 0) {
    return null;
  }

  const safeIndex = Math.min(Math.max(walkthroughStepIndex, 0), steps.length - 1);
  const step = steps[safeIndex];

  const goToStep = (idx: number) => {
    const target = steps[idx];
    if (!target) return;
    setWalkthroughStepIndex(idx);
    navigate(target.route);
  };

  return (
    <div
      data-testid="guided-walkthrough-bar"
      className="border-t border-[#E5E5E5] dark:border-[#2B3241] bg-white/95 dark:bg-[#12151D]/95 backdrop-blur-md px-6 py-3 shadow-lg z-20"
    >
      <div className="max-w-7xl mx-auto flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex items-start gap-3 min-w-0">
          <div className="h-8 w-8 rounded-lg bg-[#0D5C63]/10 dark:bg-[#148A96]/20 text-[#0D5C63] dark:text-[#38B6FF] flex items-center justify-center shrink-0 mt-0.5">
            <Compass className="h-4 w-4" />
          </div>
          <div className="space-y-0.5 min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-2xs font-mono font-bold uppercase tracking-wider text-[#0D5C63] dark:text-[#38B6FF]">
                Step {safeIndex + 1} of {steps.length} · {step.page_label}
              </span>
              <span className="text-xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
                {step.title}
              </span>
            </div>
            <p className="text-xs text-[#555555] dark:text-[#B5BAC9]">
              {step.talking_point}
            </p>
            <p className="text-2xs text-[#777777] dark:text-[#8E96A8] flex items-center gap-1">
              <Eye className="h-3 w-3 shrink-0" />
              <span>
                <strong>Highlight:</strong> {step.what_to_highlight}
              </span>
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <Button
            size="sm"
            variant="outline"
            onClick={() => goToStep(safeIndex - 1)}
            disabled={safeIndex === 0}
          >
            <ChevronLeft className="h-3.5 w-3.5 mr-1" />
            Previous
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={() => goToStep(safeIndex)}
          >
            Open Page
          </Button>
          <Button
            size="sm"
            variant="primary"
            onClick={() => goToStep(safeIndex + 1)}
            disabled={safeIndex >= steps.length - 1}
          >
            Next
            <ChevronRight className="h-3.5 w-3.5 ml-1" />
          </Button>
          <button
            type="button"
            onClick={() => setWalkthroughOpen(false)}
            className="ml-1 rounded p-1.5 text-[#777777] hover:text-[#1F1F1F] dark:text-[#A1A5B5] dark:hover:text-[#ECECF4]"
            aria-label="Close guided walkthrough"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
