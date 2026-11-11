import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  Sliders,
  ChevronDown,
  ChevronUp,
  Circle,
  HelpCircle,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, Button } from '../ui';
import type { CommandCenterSummaryResponse } from '../../types/domain';

interface OnboardingBannerProps {
  summary: CommandCenterSummaryResponse | null;
  rolloutsCount: number;
}

type StepStatus = 'COMPLETE' | 'NEEDS_ATTENTION' | 'NOT_CONFIGURED';

interface SetupStep {
  id: string;
  title: string;
  description: string;
  whyNeeded: string;
  status: StepStatus;
  statusLabel: string;
  actionLabel: string;
  actionUrl: string;
}

export const OnboardingBanner: React.FC<OnboardingBannerProps> = ({
  summary,
  rolloutsCount,
}) => {
  const navigate = useNavigate();
  const [isCollapsed, setIsCollapsed] = useState(false);

  const fsHealth = summary?.flagsmith_health;
  const promHealth = summary?.prometheus_health;

  // 1. Flagsmith integration step
  const fsConfigured = Boolean(fsHealth?.is_configured && fsHealth?.is_connected);
  const step1Status: StepStatus = fsConfigured ? 'COMPLETE' : 'NOT_CONFIGURED';

  // 2. Project and environment selection
  let step2Status: StepStatus = 'NOT_CONFIGURED';
  if (fsConfigured && fsHealth?.target_info) {
    step2Status = 'COMPLETE';
  } else if (fsConfigured && !fsHealth?.target_info) {
    step2Status = 'NEEDS_ATTENTION';
  }

  // 3. Prometheus integration
  const promConfigured = Boolean(promHealth?.is_configured && promHealth?.is_connected);
  const step3Status: StepStatus = promConfigured ? 'COMPLETE' : 'NOT_CONFIGURED';

  // 4. Metric mapping and telemetry verification
  let step4Status: StepStatus = 'NOT_CONFIGURED';
  if (promConfigured && promHealth?.has_trusted_evidence) {
    step4Status = 'COMPLETE';
  } else if (promConfigured && !promHealth?.has_trusted_evidence) {
    step4Status = 'NEEDS_ATTENTION';
  }

  // 5. First rollout and Gate assessment
  const hasRolloutOrGate =
    rolloutsCount > 0 ||
    Boolean(summary && summary.gate_assessments_24h_count > 0) ||
    Boolean(summary && summary.active_rollouts_count > 0);
  const step5Status: StepStatus = hasRolloutOrGate ? 'COMPLETE' : 'NOT_CONFIGURED';

  const steps: SetupStep[] = [
    {
      id: 'step-flagsmith',
      title: 'Flagsmith Integration',
      description: 'Connect Flagsmith API to discover flags and multivariate allocations.',
      whyNeeded: 'Provides feature configuration snapshots and allocation telemetry.',
      status: step1Status,
      statusLabel: step1Status === 'COMPLETE' ? 'Connected' : 'Not configured',
      actionLabel: step1Status === 'COMPLETE' ? 'View' : 'Configure',
      actionUrl: '/app/settings',
    },
    {
      id: 'step-env',
      title: 'Target Project & Environment',
      description: 'Select which project and environment RAMPART monitors.',
      whyNeeded: 'Scopes rollout discovery and canary evaluations to the right environment.',
      status: step2Status,
      statusLabel:
        step2Status === 'COMPLETE'
          ? 'Selected'
          : step2Status === 'NEEDS_ATTENTION'
          ? 'Selection required'
          : 'Pending Flagsmith',
      actionLabel: step2Status === 'COMPLETE' ? 'Edit' : 'Select',
      actionUrl: '/app/settings',
    },
    {
      id: 'step-prometheus',
      title: 'Prometheus Observability',
      description: 'Connect Prometheus metrics server for telemetry ingestion.',
      whyNeeded: 'Enables continuous sliding-window statistical analysis of error rates and latency.',
      status: step3Status,
      statusLabel: step3Status === 'COMPLETE' ? 'Connected' : 'Not configured',
      actionLabel: step3Status === 'COMPLETE' ? 'View' : 'Configure',
      actionUrl: '/app/settings',
    },
    {
      id: 'step-metrics',
      title: 'Metric Mapping & Telemetry Verification',
      description: 'Map error rate and latency queries to monitor canary health.',
      whyNeeded: 'Verifies PromQL queries return valid observations before activating rollouts.',
      status: step4Status,
      statusLabel:
        step4Status === 'COMPLETE'
          ? 'Verified'
          : step4Status === 'NEEDS_ATTENTION'
          ? 'Mapping needed'
          : 'Pending Prometheus',
      actionLabel: step4Status === 'COMPLETE' ? 'View' : 'Map Metrics',
      actionUrl: '/app/settings',
    },
    {
      id: 'step-rollout',
      title: 'First Rollout & Gate Assessment',
      description: 'Run pre-flight Gate validation and initiate canary traffic progression.',
      whyNeeded: 'Protects production against breaking changes and configuration anomalies.',
      status: step5Status,
      statusLabel: step5Status === 'COMPLETE' ? 'Active' : 'Not initiated',
      actionLabel: step5Status === 'COMPLETE' ? 'Manage' : 'Run Gate Check',
      actionUrl: hasRolloutOrGate ? '/app/rollouts' : '/app/gate',
    },
  ];

  const completedCount = steps.filter((s) => s.status === 'COMPLETE').length;
  const isFullyConfigured = completedCount === steps.length;

  // If fully configured, users can dismiss or it remains collapsed
  if (isFullyConfigured && isCollapsed) {
    return null;
  }

  const getStatusBadge = (status: StepStatus, label: string) => {
    switch (status) {
      case 'COMPLETE':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-2xs font-mono font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800">
            <CheckCircle2 className="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
            {label}
          </span>
        );
      case 'NEEDS_ATTENTION':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-2xs font-mono font-semibold bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800">
            <AlertTriangle className="h-3 w-3 text-amber-600 dark:text-amber-400" />
            {label}
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-2xs font-mono font-semibold bg-stone-100 text-stone-600 border border-stone-200 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700">
            <Circle className="h-2.5 w-2.5 text-stone-400 dark:text-slate-500" />
            {label}
          </span>
        );
    }
  };

  return (
    <Card className="border-stone-200/90 dark:border-brand-slate-border bg-stone-50/40 dark:bg-brand-slate-shell/50 transition-colors">
      <CardHeader className="p-4 sm:p-5 border-b border-stone-200/70 dark:border-brand-slate-border/70">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <div className="h-6 w-6 rounded-md bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 flex items-center justify-center border border-stone-200 dark:border-slate-700">
                <Sliders className="h-3.5 w-3.5 text-brand-teal" />
              </div>
              <CardTitle className="text-base font-semibold text-stone-900 dark:text-stone-100">
                Let&apos;s get RAMPART connected
              </CardTitle>
              <span className="text-xs font-mono font-semibold text-stone-500 dark:text-stone-400 px-2 py-0.5 rounded-full bg-stone-200/60 dark:bg-slate-800">
                {completedCount} of {steps.length} Complete
              </span>
            </div>
            <CardDescription className="text-xs text-stone-600 dark:text-stone-400">
              Connect upstream feature flags and metrics servers to enable autonomous rollout protection and Gate assessments.
            </CardDescription>
          </div>

          <div className="flex items-center gap-2 self-start sm:self-center">
            <button
              type="button"
              onClick={() => setIsCollapsed(!isCollapsed)}
              className="text-xs font-mono text-stone-500 dark:text-stone-400 hover:text-stone-800 dark:hover:text-stone-200 inline-flex items-center gap-1 px-2.5 py-1 rounded border border-stone-200 dark:border-slate-700 hover:bg-stone-100 dark:hover:bg-slate-800 transition-colors"
            >
              {isCollapsed ? (
                <>
                  Show Checklist <ChevronDown className="h-3.5 w-3.5" />
                </>
              ) : (
                <>
                  Hide Checklist <ChevronUp className="h-3.5 w-3.5" />
                </>
              )}
            </button>
          </div>
        </div>
      </CardHeader>

      {!isCollapsed && (
        <CardContent className="p-0">
          <div className="divide-y divide-stone-200/70 dark:divide-brand-slate-border/70">
            {steps.map((step, idx) => (
              <div
                key={step.id}
                className="p-3.5 sm:p-4 hover:bg-stone-100/50 dark:hover:bg-brand-slate-card/40 transition-colors flex flex-col md:flex-row md:items-center justify-between gap-3"
              >
                <div className="flex items-start gap-3">
                  <div className="h-6 w-6 rounded-full bg-stone-100 dark:bg-slate-800 text-stone-600 dark:text-stone-300 flex items-center justify-center font-mono text-xs font-semibold shrink-0 border border-stone-200 dark:border-slate-700 mt-0.5">
                    {idx + 1}
                  </div>

                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-xs font-semibold text-stone-900 dark:text-stone-100">
                        {step.title}
                      </span>
                      {getStatusBadge(step.status, step.statusLabel)}
                    </div>
                    <p className="text-xs text-stone-600 dark:text-stone-400">
                      {step.description}
                    </p>
                    <div className="flex items-center gap-1.5 text-2xs text-stone-500 dark:text-stone-400 font-mono">
                      <HelpCircle className="h-3 w-3 text-stone-400 dark:text-slate-500 shrink-0" />
                      <span>{step.whyNeeded}</span>
                    </div>
                  </div>
                </div>

                <div className="shrink-0 self-end md:self-center">
                  <Button
                    variant={step.status === 'COMPLETE' ? 'ghost' : 'outline'}
                    size="sm"
                    onClick={() => navigate(step.actionUrl)}
                    rightIcon={<ArrowRight className="h-3 w-3" />}
                    className="text-xs"
                  >
                    {step.actionLabel}
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      )}
    </Card>
  );
};
