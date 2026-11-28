import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Presentation, RotateCcw, LogOut, Layers, Compass } from 'lucide-react';
import { useDemo } from '../../context/DemoContext';
import { Button } from '../ui';

export const DemoModeBanner: React.FC = () => {
  const navigate = useNavigate();
  const {
    demoStatus,
    isSwitching,
    openManager,
    resetScenario,
    exitDemo,
    walkthroughOpen,
    setWalkthroughOpen,
  } = useDemo();

  if (!demoStatus?.active) {
    return null;
  }

  const activeScenario = demoStatus.active_scenario;

  const handleReset = async () => {
    await resetScenario();
    navigate('/app');
  };

  const handleExit = async () => {
    await exitDemo();
    navigate('/app');
  };

  return (
    <div
      data-testid="demo-mode-banner"
      className="w-full border-b border-[#E8DAB2] dark:border-[#463923] bg-[#FDF9ED] dark:bg-[#241E14] px-4 sm:px-6 py-2.5 text-[#5C431C] dark:text-[#F0CF8E]"
    >
      <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-2xs font-mono font-bold uppercase tracking-wider bg-[#7B5B28] text-white dark:bg-[#E6B45C] dark:text-[#1A140B] shrink-0">
            <Presentation className="h-3 w-3" />
            DEMO MODE
          </span>

          <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs min-w-0">
            <span className="font-semibold text-[#3D2C10] dark:text-[#F8E2B0] truncate">
              {activeScenario ? activeScenario.title : 'Active Demo Session'}
            </span>
            <span className="hidden sm:inline text-[#8D6F3D] dark:text-[#C4A56D]">•</span>
            <span className="text-2xs font-mono text-[#7B5B28] dark:text-[#D9B675]">
              Simulated Evidence Only · Operational DB & Live Integrations Isolated
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {activeScenario && activeScenario.walkthrough_steps.length > 0 && (
            <Button
              size="sm"
              variant="outline"
              onClick={() => setWalkthroughOpen(!walkthroughOpen)}
              className="h-7 px-2.5 text-2xs border-[#D9C48E] dark:border-[#5C492B] bg-white/70 dark:bg-[#1B160E] text-[#5C431C] dark:text-[#F0CF8E] hover:bg-white dark:hover:bg-[#2E2619]"
            >
              <Compass className="h-3.5 w-3.5 mr-1" />
              {walkthroughOpen ? 'Hide Guide' : 'Guided Walkthrough'}
            </Button>
          )}

          <Button
            size="sm"
            variant="outline"
            onClick={openManager}
            disabled={isSwitching}
            className="h-7 px-2.5 text-2xs border-[#D9C48E] dark:border-[#5C492B] bg-white/70 dark:bg-[#1B160E] text-[#5C431C] dark:text-[#F0CF8E] hover:bg-white dark:hover:bg-[#2E2619]"
          >
            <Layers className="h-3.5 w-3.5 mr-1" />
            Switch Scenario
          </Button>

          <Button
            size="sm"
            variant="outline"
            onClick={handleReset}
            disabled={isSwitching}
            className="h-7 px-2.5 text-2xs border-[#D9C48E] dark:border-[#5C492B] bg-white/70 dark:bg-[#1B160E] text-[#5C431C] dark:text-[#F0CF8E] hover:bg-white dark:hover:bg-[#2E2619]"
          >
            <RotateCcw className="h-3.5 w-3.5 mr-1" />
            Reset
          </Button>

          <Button
            size="sm"
            variant="outline"
            onClick={handleExit}
            disabled={isSwitching}
            className="h-7 px-2.5 text-2xs border-[#E36B72]/50 bg-white/80 dark:bg-[#2B171A]/70 text-[#8B2127] dark:text-[#EF727C] hover:bg-[#FDF1F2] dark:hover:bg-[#3A1E22]"
          >
            <LogOut className="h-3.5 w-3.5 mr-1" />
            Exit Demo
          </Button>
        </div>
      </div>
    </div>
  );
};
