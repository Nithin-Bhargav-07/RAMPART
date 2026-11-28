import React from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  FileCheck,
  FlaskConical,
  ShieldCheck,
  XCircle,
} from 'lucide-react';
import {
  Badge,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  StatusBadge,
} from '../ui';
import { EvidenceKindBadge } from './EvidenceBadge';
import { formatTimestamp, summarizeGateScenarios } from '../../utils/safetyUtils';
import type { GateAssessment } from '../../types/safety';

export interface GateAssessmentCardProps {
  assessment: GateAssessment | null;
  title?: string;
  description?: string;
  /** Compact mode is used inside Rollout Detail and omits detailed tables. */
  compact?: boolean;
  actions?: React.ReactNode;
  emptyDescription?: string;
  className?: string;
}

const ListBlock: React.FC<{
  items: string[];
  tone: 'critical' | 'warning' | 'neutral';
  emptyText?: string;
}> = ({ items, tone, emptyText }) => {
  if (items.length === 0) {
    return emptyText ? (
      <p className="text-2xs text-[#999999] dark:text-[#777F90] italic">{emptyText}</p>
    ) : null;
  }

  const toneClass =
    tone === 'critical'
      ? 'text-[#8B2127] dark:text-[#EF727C]'
      : tone === 'warning'
      ? 'text-[#7D5715] dark:text-[#E6B45C]'
      : 'text-[#777777] dark:text-[#A1A5B5]';

  return (
    <ul className={`space-y-1 text-2xs ${toneClass}`}>
      {items.map((item, index) => (
        <li key={`${item}-${index}`} className="flex items-start gap-1.5">
          <span className="mt-1 h-1 w-1 rounded-full bg-current shrink-0" />
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
};

export const GateAssessmentCard: React.FC<GateAssessmentCardProps> = ({
  assessment,
  title = 'Gate pre-rollout validation',
  description = 'Deterministic configuration validation and readiness checks recorded by Gate.',
  compact = false,
  actions,
  emptyDescription = 'No Gate assessment has been recorded for this rollout yet.',
  className,
}) => {
  if (!assessment) {
    return (
      <Card className={className}>
        <CardHeader>
          <div className="flex items-start justify-between gap-3">
            <div>
              <CardTitle className="text-sm flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4]" />
                {title}
              </CardTitle>
              <CardDescription>{description}</CardDescription>
            </div>
            <StatusBadge status="NOT_EVALUATED" size="sm" />
          </div>
        </CardHeader>
        <CardContent>
          <div className="rounded-lg border border-dashed border-[#E5E5E5] dark:border-[#2B3241] bg-[#F4F4F4] dark:bg-[#12151D]/50 p-4">
            <p className="text-xs text-[#777777] dark:text-[#A1A5B5]">{emptyDescription}</p>
            {actions && <div className="mt-3 flex flex-wrap gap-2">{actions}</div>}
          </div>
        </CardContent>
      </Card>
    );
  }

  const scenarioSummary = summarizeGateScenarios(assessment);
  const validation = assessment.config_validation || {
    is_valid: false,
    errors: [],
    warnings: [],
  };
  const readiness = assessment.monitoring_readiness || {
    overall_status: 'UNKNOWN',
    missing_metrics: [],
    metrics: [],
    warnings: [],
  };
  const scenarioResults = assessment.scenario_results || [];

  return (
    <Card className={className}>
      <CardHeader>
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
          <div className="space-y-1">
            <CardTitle className="text-sm flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4]" />
              {title}
            </CardTitle>
            <CardDescription>{description}</CardDescription>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge status={assessment.status} size="sm" />
            <Badge variant="outline" size="sm" className="font-mono text-3xs uppercase">
              {assessment.can_proceed ? 'Can proceed' : 'Cannot proceed'}
            </Badge>
            {actions}
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        <div className="rounded-lg bg-[#F4F4F4] dark:bg-[#12151D]/50 border border-[#E5E5E5] dark:border-[#2B3241] p-3 space-y-2">
          <p className="text-xs text-[#1F1F1F] dark:text-[#ECECF4]">
            {assessment.explanation || 'No Gate explanation was recorded.'}
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-1 text-2xs font-mono text-[#777777] dark:text-[#A1A5B5]">
            <span>Evaluated: {formatTimestamp(assessment.evaluated_at)}</span>
            <span>Environment: {assessment.environment}</span>
            <span className="truncate" title={assessment.config_fingerprint}>
              Fingerprint: {assessment.config_fingerprint || '—'}
            </span>
            <span>Policy: {assessment.guard_policy_version || '—'}</span>
          </div>
        </div>

        {!compact && (
          <>
            <div className="rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] p-3 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4] flex items-center gap-1.5">
                  <FileCheck className="h-3.5 w-3.5 text-[#1F1F1F] dark:text-[#ECECF4]" />
                  Configuration validation
                </span>
                <StatusBadge
                  status={validation.is_valid ? 'VALID' : 'INVALID'}
                  size="sm"
                />
              </div>
              <ListBlock
                items={(validation.errors || []).map((issue) => `${issue.field}: ${issue.message}`)}
                tone="critical"
                emptyText="No configuration errors reported."
              />
              {(validation.warnings || []).length > 0 && (
                <ListBlock
                  items={(validation.warnings || []).map(
                    (issue) => `${issue.field}: ${issue.message}`
                  )}
                  tone="warning"
                />
              )}
            </div>

            <div className="rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] p-3 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
                  Monitoring readiness
                </span>
                <StatusBadge status={readiness.overall_status} size="sm" />
              </div>

              {(readiness.missing_metrics || []).length > 0 && (
                <p className="text-2xs text-[#7D5715] dark:text-[#E6B45C]">
                  Missing metrics: {(readiness.missing_metrics || []).join(', ')}
                </p>
              )}

              {(readiness.metrics || []).length === 0 ? (
                <p className="text-2xs text-[#999999] dark:text-[#777F90] italic">
                  No per-metric readiness results were recorded.
                </p>
              ) : (
                <div className="space-y-1.5">
                  {(readiness.metrics || []).map((metric) => (
                    <div
                      key={metric.metric_name}
                      className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1.5 p-2 rounded bg-white dark:bg-[#191E29] border border-[#E5E5E5] dark:border-[#2B3241]"
                    >
                      <div className="min-w-0">
                        <span className="text-2xs font-mono text-[#1F1F1F] dark:text-[#ECECF4] block truncate">
                          {metric.metric_name}
                        </span>
                        <span className="text-3xs text-[#777777] dark:text-[#A1A5B5]">
                          {metric.details || 'No readiness detail recorded.'}
                        </span>
                      </div>
                      <div className="flex items-center gap-1.5 shrink-0">
                        <StatusBadge status={metric.status} size="sm" />
                        <Badge variant="outline" size="sm" className="text-3xs font-mono">
                          {metric.distinguishes_variants
                            ? 'variants distinguished'
                            : 'variants not distinguished'}
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {(readiness.warnings || []).length > 0 && (
                <ListBlock items={readiness.warnings || []} tone="warning" />
              )}
            </div>
          </>
        )}

        <div className="rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] p-3 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4] flex items-center gap-1.5">
              <FlaskConical className="h-3.5 w-3.5 text-[#E6B45C]" />
              Simulated failure scenarios
            </span>
            <div className="flex items-center gap-1.5">
              <EvidenceKindBadge kind="SIMULATED" />
              <Badge variant="outline" size="sm" className="font-mono text-3xs">
                {scenarioSummary.passed}/{scenarioSummary.total} passed
              </Badge>
            </div>
          </div>
          <p className="text-2xs text-[#777777] dark:text-[#A1A5B5]">
            These checks simulate telemetry conditions deterministically against the Guard
            policy. They are not production traffic evidence.
          </p>

          {!compact &&
            (scenarioResults.length === 0 ? (
              <p className="text-2xs text-[#999999] dark:text-[#777F90] italic">
                No scenario results were recorded.
              </p>
            ) : (
              <div className="space-y-1.5">
                {scenarioResults.map((scenario) => (
                  <div
                    key={scenario.scenario_id}
                    className="p-2 rounded bg-white dark:bg-[#191E29] border border-[#E5E5E5] dark:border-[#2B3241]"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-2xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
                        {scenario.scenario_id}
                      </span>
                      {scenario.passed ? (
                        <span className="inline-flex items-center gap-1 text-3xs font-mono text-[#245942] dark:text-[#59B99A]">
                          <CheckCircle2 className="h-3 w-3" /> PASSED
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-3xs font-mono text-[#8B2127] dark:text-[#EF727C]">
                          <XCircle className="h-3 w-3" /> FAILED
                        </span>
                      )}
                    </div>
                    <p className="text-3xs text-[#777777] dark:text-[#A1A5B5] mt-1">
                      {scenario.description}
                    </p>
                    <p className="text-3xs font-mono text-[#999999] dark:text-[#777F90] mt-1">
                      Expected: {scenario.expected_guard_status} · Actual:{' '}
                      {scenario.actual_guard_status}
                    </p>
                    <p className="text-3xs text-[#777777] dark:text-[#A1A5B5] mt-1">
                      {scenario.explanation}
                    </p>
                  </div>
                ))}
              </div>
            ))}
        </div>

        {assessment.blocking_reasons.length > 0 && (
          <div className="rounded-lg border border-[#F4B6BA] dark:border-[#4E2228] bg-[#FDF1F2] dark:bg-[#2B171A] p-3 space-y-1">
            <span className="text-2xs font-semibold text-[#8B2127] dark:text-[#EF727C] flex items-center gap-1.5">
              <AlertTriangle className="h-3.5 w-3.5" /> Blocking reasons
            </span>
            <ListBlock items={assessment.blocking_reasons} tone="critical" />
          </div>
        )}

        {assessment.warnings.length > 0 && (
          <div className="rounded-lg border border-[#F2D79E] dark:border-[#463923] bg-[#FCF7ED] dark:bg-[#282216] p-3 space-y-1">
            <span className="text-2xs font-semibold text-[#7D5715] dark:text-[#E6B45C] flex items-center gap-1.5">
              <AlertTriangle className="h-3.5 w-3.5" /> Warnings
            </span>
            <ListBlock items={assessment.warnings} tone="warning" />
          </div>
        )}
      </CardContent>
    </Card>
  );
};
