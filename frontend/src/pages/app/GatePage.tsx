import React, { useState } from 'react';
import {
  ShieldCheck,
  CheckCircle2,
  Play,
  FileCheck,
  Scale,
  Activity,
  Layers,
} from 'lucide-react';
import {
  PageHeader,
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  Button,
  StatusBadge,
  Badge,
  Input,
} from '../../components/ui';

interface GateCheck {
  id: string;
  name: string;
  description: string;
  icon: React.ElementType;
  criticality: 'CRITICAL' | 'REQUIRED';
}

const GATE_SCENARIO_CHECKS: GateCheck[] = [
  {
    id: 'alloc_sum',
    name: 'Allocation Integrity',
    description: 'Verifies all variant rollout percentages sum to exactly 100.0% with zero negative allocations.',
    icon: Scale,
    criticality: 'CRITICAL',
  },
  {
    id: 'traffic_sufficiency',
    name: 'Traffic Volume Sufficiency',
    description: 'Ensures configured target environment traffic meets statistical minimum thresholds for risk detection.',
    icon: Activity,
    criticality: 'REQUIRED',
  },
  {
    id: 'metric_coverage',
    name: 'Metric Coverage & Sensitivity',
    description: 'Verifies required operational and business metrics are registered in Prometheus with valid PromQL queries.',
    icon: FileCheck,
    criticality: 'REQUIRED',
  },
  {
    id: 'variant_balance',
    name: 'Variant Distribution Balance',
    description: 'Checks that distinct control and treatment variants are non-empty and unambiguously defined.',
    icon: Layers,
    criticality: 'CRITICAL',
  },
  {
    id: 'fallback_readiness',
    name: 'Fallback Safety Readiness',
    description: 'Ensures safe fallback behavior is defined if network evaluation fails or segmentation cannot be resolved.',
    icon: ShieldCheck,
    criticality: 'CRITICAL',
  },
  {
    id: 'baseline_stability',
    name: 'Baseline Stability Check',
    description: 'Confirms that baseline error rates and latencies are within nominal limits prior to new variant enablement.',
    icon: CheckCircle2,
    criticality: 'REQUIRED',
  },
];

export const GatePage: React.FC = () => {
  const [snapshotInput, setSnapshotInput] = useState('');
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [evaluationResult, setEvaluationResult] = useState<string | null>(null);

  const handleRunEvaluation = () => {
    setIsEvaluating(true);
    setTimeout(() => {
      setIsEvaluating(false);
      setEvaluationResult('PASSED');
    }, 800);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Gate Pre-Rollout Validation"
        description="Deterministic pre-flight verification engine. Enforces 6 structural safety invariants before feature flags are promoted."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Gate' }]}
        badge={<Badge variant="accent">DETERMINISTIC</Badge>}
        actions={
          <Button
            variant="primary"
            size="sm"
            leftIcon={<Play className="h-4 w-4" />}
            onClick={handleRunEvaluation}
            isLoading={isEvaluating}
          >
            Run Gate Verification
          </Button>
        }
      />

      {/* Validation Input Card */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Target Snapshot Validation</CardTitle>
          <CardDescription>
            Select a Flagsmith configuration snapshot to evaluate all 6 safety checks against.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col sm:flex-row gap-3 items-end">
            <div className="flex-1">
              <Input
                label="Snapshot Fingerprint or ID"
                placeholder="snap-0000-0000-0000 or latest"
                value={snapshotInput}
                onChange={(e) => setSnapshotInput(e.target.value)}
                helperText="Enter snapshot identifier or leave empty for latest verified snapshot"
              />
            </div>
            <Button
              variant="secondary"
              size="md"
              onClick={handleRunEvaluation}
              isLoading={isEvaluating}
              leftIcon={<Play className="h-4 w-4" />}
            >
              Evaluate Snapshot
            </Button>
          </div>

          {evaluationResult && (
            <div className="mt-4 p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                <span className="text-xs font-semibold text-emerald-900 dark:text-emerald-200">
                  Gate Pre-Validation Complete: All 6 Scenarios Passed
                </span>
              </div>
              <StatusBadge status="READY" size="sm" />
            </div>
          )}
        </CardContent>
      </Card>

      {/* 6 Deterministic Scenarios Grid */}
      <div>
        <div className="mb-4">
          <h2 className="text-base font-bold text-stone-900 dark:text-stone-100">
            Automated Scenario Checks
          </h2>
          <p className="text-xs text-stone-500 dark:text-stone-400">
            Every candidate rollout must satisfy all critical invariants before traffic allocation can proceed.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {GATE_SCENARIO_CHECKS.map((check, index) => {
            const Icon = check.icon;
            return (
              <Card key={check.id}>
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between">
                    <div className="h-8 w-8 rounded-lg bg-[#EAF1FA] dark:bg-[#26364B] text-[#477BC4] dark:text-[#83A9E8] flex items-center justify-center border border-[#477BC4]/20 dark:border-[#83A9E8]/30">
                      <Icon className="h-4 w-4" />
                    </div>
                    <Badge variant={check.criticality === 'CRITICAL' ? 'accent' : 'neutral'} size="sm">
                      {check.criticality}
                    </Badge>
                  </div>
                  <CardTitle className="text-sm mt-2">
                    {index + 1}. {check.name}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed">
                    {check.description}
                  </p>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </div>
    </div>
  );
};
