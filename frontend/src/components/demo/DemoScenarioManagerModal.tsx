import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  CheckCircle2,
  Compass,
  Layers,
  LogOut,
  Play,
  RotateCcw,
  ShieldAlert,
  X,
} from 'lucide-react';
import { useDemo } from '../../context/DemoContext';
import { Badge, Button } from '../ui';

const CATEGORY_BADGE: Record<string, string> = {
  'Normal Operations': 'bg-[#EBF6F1] text-[#245942] border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437]',
  'Incident Response': 'bg-[#FDF1F2] text-[#8B2127] border-[#F4B6BA] dark:bg-[#2B171A] dark:text-[#EF727C] dark:border-[#4E2228]',
  'Pre-Deployment Safety': 'bg-[#FCF7ED] text-[#7D5715] border-[#F2D79E] dark:bg-[#2C2417] dark:text-[#E6C078] dark:border-[#4D3E25]',
  'Evidence Integrity': 'bg-[#EEF2F6] text-[#2C4A6F] border-[#C3D2E5] dark:bg-[#1A2533] dark:text-[#88A9CE] dark:border-[#2C3E55]',
  'Audit & Compliance': 'bg-[#F3EFFA] text-[#553C7B] border-[#D6C7EE] dark:bg-[#231D30] dark:text-[#B9A4E3] dark:border-[#3A2F52]',
  'Lifecycle Completion': 'bg-[#EBF6F1] text-[#245942] border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437]',
  'Fleet Operations': 'bg-[#EBF5FA] text-[#175B73] border-[#B4DCEB] dark:bg-[#162933] dark:text-[#66C2DF] dark:border-[#244657]',
};

export const DemoScenarioManagerModal: React.FC = () => {
  const navigate = useNavigate();
  const {
    demoStatus,
    scenarios,
    isSwitching,
    error,
    isManagerOpen,
    closeManager,
    loadScenario,
    resetScenario,
    exitDemo,
  } = useDemo();

  if (!isManagerOpen) {
    return null;
  }

  const activeId = demoStatus?.active ? demoStatus.scenario_id : null;

  const handleLoad = async (scenarioId: string, startWalkthrough = false) => {
    const res = await loadScenario(scenarioId, startWalkthrough);
    if (res) {
      if (startWalkthrough && res.active_scenario?.walkthrough_steps?.[0]?.route) {
        navigate(res.active_scenario.walkthrough_steps[0].route);
      } else {
        navigate('/app');
      }
    }
  };

  const handleReset = async () => {
    await resetScenario();
    closeManager();
    navigate('/app');
  };

  const handleExit = async () => {
    await exitDemo();
    navigate('/app');
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4"
      role="dialog"
      aria-modal="true"
      aria-label="Demo Scenario Manager"
    >
      <div className="w-full max-w-4xl max-h-[88vh] flex flex-col rounded-xl border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#151923] shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#E5E5E5] dark:border-[#2B3241] bg-[#FAFAFA] dark:bg-[#12151D]">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-lg bg-[#FDF9ED] dark:bg-[#282216] border border-[#E8DAB2] dark:border-[#463923] flex items-center justify-center text-[#7B5B28] dark:text-[#E6B45C]">
              <Layers className="h-4.5 w-4.5" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
                Demo Scenario Manager
              </h2>
              <p className="text-xs text-[#777777] dark:text-[#A1A5B5]">
                Isolated deterministic scenarios for product demonstrations. Operational database and live integrations remain untouched.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={closeManager}
            className="rounded-lg p-1.5 text-[#777777] hover:text-[#1F1F1F] dark:text-[#A1A5B5] dark:hover:text-[#ECECF4] hover:bg-[#F0F0F0] dark:hover:bg-[#202635] transition-colors"
            aria-label="Close Demo Scenario Manager"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Safety Notice */}
        <div className="px-6 py-2.5 bg-[#FDF9ED] dark:bg-[#241E14] border-b border-[#E8DAB2] dark:border-[#463923] flex flex-wrap items-center justify-between gap-2 text-2xs text-[#5C431C] dark:text-[#F0CF8E]">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-3.5 w-3.5 shrink-0" />
            <span>
              All demo data is stored in an isolated demo database (<code className="font-mono">rampart_demo.db</code>) with synthetic provenance.
            </span>
          </div>
          {demoStatus?.active && (
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                variant="outline"
                onClick={handleReset}
                disabled={isSwitching}
                className="h-7 px-2.5 text-2xs"
              >
                <RotateCcw className="h-3 w-3 mr-1" />
                Reset Active
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={handleExit}
                disabled={isSwitching}
                className="h-7 px-2.5 text-2xs border-[#E36B72]/50 text-[#8B2127] dark:text-[#EF727C]"
              >
                <LogOut className="h-3 w-3 mr-1" />
                Exit Demo Mode
              </Button>
            </div>
          )}
        </div>

        {error && (
          <div className="mx-6 mt-4 rounded-lg border border-[#F4B6BA] bg-[#FDF1F2] dark:bg-[#2B171A] dark:border-[#4E2228] px-4 py-2.5 text-xs text-[#8B2127] dark:text-[#EF727C]">
            {error}
          </div>
        )}

        {/* Scenarios Grid */}
        <div className="flex-1 overflow-y-auto p-6 space-y-3">
          {scenarios.map((scenario) => {
            const isActive = activeId === scenario.scenario_id;
            const catClass =
              CATEGORY_BADGE[scenario.category] ||
              'bg-[#F4F4F4] text-[#555555] border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]';

            return (
              <div
                key={scenario.scenario_id}
                data-testid={`demo-scenario-card-${scenario.scenario_id}`}
                className={`rounded-xl border p-4 transition-all ${
                  isActive
                    ? 'border-[#0D5C63] dark:border-[#148A96] bg-[#0D5C63]/[0.03] dark:bg-[#148A96]/[0.06] ring-1 ring-[#0D5C63]/30'
                    : 'border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#1A1F2B] hover:border-[#CCCCCC] dark:hover:border-[#3A4356]'
                }`}
              >
                <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
                  <div className="space-y-2 flex-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-sm font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
                        {scenario.title}
                      </h3>
                      <span
                        className={`inline-flex items-center rounded-full border px-2 py-0.5 text-3xs font-mono font-semibold uppercase tracking-wider ${catClass}`}
                      >
                        {scenario.category}
                      </span>
                      {isActive && (
                        <Badge className="bg-[#0D5C63] text-white text-3xs font-mono">
                          <CheckCircle2 className="h-3 w-3 mr-1" />
                          ACTIVE
                        </Badge>
                      )}
                    </div>

                    <p className="text-xs text-[#555555] dark:text-[#B5BAC9] leading-relaxed">
                      {scenario.description}
                    </p>

                    <div className="text-2xs text-[#666666] dark:text-[#969CAD]">
                      <span className="font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
                        Expected outcome:
                      </span>{' '}
                      {scenario.expected_outcome}
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5 pt-1">
                      {scenario.application_areas.map((area) => (
                        <span
                          key={area}
                          className="inline-flex items-center rounded px-1.5 py-0.5 text-3xs font-mono bg-[#F4F4F4] dark:bg-[#202635] text-[#555555] dark:text-[#A1A5B5] border border-[#E5E5E5] dark:border-[#2B3241]"
                        >
                          {area}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="flex flex-row md:flex-col items-center md:items-end gap-2 shrink-0">
                    <Button
                      size="sm"
                      variant={isActive ? 'outline' : 'primary'}
                      onClick={() => handleLoad(scenario.scenario_id, false)}
                      disabled={isSwitching}
                      className="w-full md:w-auto"
                    >
                      <Play className="h-3.5 w-3.5 mr-1.5" />
                      {isActive ? 'Reload Scenario' : demoStatus?.active ? 'Switch Scenario' : 'Load Scenario'}
                    </Button>

                    {scenario.walkthrough_steps.length > 0 && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleLoad(scenario.scenario_id, true)}
                        disabled={isSwitching}
                        className="w-full md:w-auto text-2xs"
                      >
                        <Compass className="h-3.5 w-3.5 mr-1.5" />
                        Guided Walkthrough ({scenario.walkthrough_steps.length})
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
