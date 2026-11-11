import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  RefreshCw,
  Activity,
  ScrollText,
  Cpu,
  Layers,
  CheckCircle2,
  AlertOctagon,
  Pause,
  Play,
  RotateCcw,
  Send,
  MessageSquare,
  ShieldAlert,
  UserCheck,
  ExternalLink,
  Info,
  Clock,
  Plus,
  Copy,
  Check,
} from 'lucide-react';
import {
  PageHeader,
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  StatusBadge,
  Badge,
  Button,
  EmptyState,
} from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import type {
  RolloutSummary,
  RolloutLifecycleTransition,
  RolloutLifecycleState,
  ChronicleTimelineEvent,
  Investigation,
  AssigneeUser,
  RolloutFlagsmithContext,
} from '../../types/domain';
import * as rolloutApi from '../../api/rollouts';
import * as invApi from '../../api/investigations';
import {
  ResolveModal,
  DismissModal,
  AssignModal,
  CreateInvestigationModal,
} from '../../components/command_center/InvestigationActionModals';
import { formatAllocation } from '../../utils/commandCenterUtils';

function formatMetricVal(name: string, val: number | null | undefined): string {
  if (val === null || val === undefined || isNaN(val)) return '—';
  const lower = name.toLowerCase();
  if (lower.includes('rate') || lower.includes('error') || lower.includes('percent')) {
    const pct = val <= 1.0 ? val * 100 : val;
    return `${pct.toFixed(2)}%`;
  }
  if (lower.includes('latency') || lower.includes('duration') || lower.includes('time')) {
    if (val < 1.0) {
      return `${Math.round(val * 1000)}ms`;
    }
    return `${val.toFixed(2)}s`;
  }
  return Number.isInteger(val) ? val.toString() : val.toFixed(3);
}

function getRelativeDiff(
  ctrl: number | null | undefined,
  trt: number | null | undefined
): { formatted: string; isRegression: boolean } {
  if (ctrl === null || ctrl === undefined || trt === null || trt === undefined) {
    return { formatted: '—', isRegression: false };
  }
  if (ctrl === 0) {
    return { formatted: 'N/A (base 0)', isRegression: trt > 0 };
  }
  const diffPct = ((trt - ctrl) / Math.abs(ctrl)) * 100;
  const sign = diffPct > 0 ? '+' : '';
  return {
    formatted: `${sign}${diffPct.toFixed(1)}%`,
    isRegression: diffPct > 0,
  };
}

export const RolloutDetailPage: React.FC = () => {
  const { rolloutId } = useParams<{ rolloutId: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const userRole = user?.role || 'DEVELOPER';
  const isOperatorOrAdmin = userRole === 'ADMIN' || userRole === 'OPERATOR';

  const [activeTab, setActiveTab] = useState<
    'overview' | 'metrics' | 'investigations' | 'chronicle' | 'flagsmith'
  >('overview');

  const [rollout, setRollout] = useState<RolloutSummary | null>(null);
  const [lifecycleHistory, setLifecycleHistory] = useState<RolloutLifecycleTransition[]>([]);
  const [chronicleEvents, setChronicleEvents] = useState<ChronicleTimelineEvent[]>([]);
  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [assignees, setAssignees] = useState<AssigneeUser[]>([]);
  const [flagsmithCtx, setFlagsmithCtx] = useState<RolloutFlagsmithContext | null>(null);
  const [gateAssessment, setGateAssessment] = useState<Record<string, unknown> | null>(null);
  const [guardAssessment, setGuardAssessment] = useState<Record<string, unknown> | null>(null);

  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [evaluatingGate, setEvaluatingGate] = useState(false);
  const [evaluatingGuard, setEvaluatingGuard] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedFingerprint, setCopiedFingerprint] = useState(false);

  // Investigation action modals state
  const [resolvingFinding, setResolvingFinding] = useState<{ id: string; title: string } | null>(null);
  const [dismissingFinding, setDismissingFinding] = useState<{ id: string; title: string } | null>(null);
  const [assigningFinding, setAssigningFinding] = useState<{ id: string; currentAssigneeId?: number | null } | null>(null);
  const [isCreatingFinding, setIsCreatingFinding] = useState(false);

  // Investigation filters
  const [invFilter, setInvFilter] = useState<'ALL' | 'UNRESOLVED' | 'RESOLVED'>('ALL');

  // Chronicle filter
  const [chronicleFilter, setChronicleFilter] = useState<
    'ALL' | 'GATE_GUARD' | 'LIFECYCLE' | 'INVESTIGATIONS' | 'FLAGSMITH'
  >('ALL');

  // Notes state
  const [noteDrafts, setNoteDrafts] = useState<Record<string, string>>({});
  const [submittingNote, setSubmittingNote] = useState<Record<string, boolean>>({});

  const fetchData = useCallback(async () => {
    if (!rolloutId) return;
    try {
      setError(null);
      const [rData, lData, cData, invData, fsData, gateData, guardData] = await Promise.all([
        rolloutApi.getRollout(rolloutId),
        rolloutApi.getRolloutLifecycle(rolloutId).catch(() => []),
        rolloutApi.getRolloutChronicle(rolloutId).catch(() => []),
        invApi.listRolloutInvestigations(rolloutId).catch(() => []),
        rolloutApi.getRolloutFlagsmithContext(rolloutId).catch(() => null),
        rolloutApi.getLatestGateAssessment(rolloutId).catch(() => null),
        rolloutApi.getLatestGuardAssessment(rolloutId).catch(() => null),
      ]);
      setRollout(rData);
      setLifecycleHistory(lData);
      setChronicleEvents(cData);
      setInvestigations(invData);
      setFlagsmithCtx(fsData);
      setGateAssessment(gateData);
      setGuardAssessment(guardData);

      if (isOperatorOrAdmin) {
        invApi.listEligibleAssignees().then(setAssignees).catch(() => {});
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load rollout details.');
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  }, [rolloutId, isOperatorOrAdmin]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleRefresh = () => {
    setIsRefreshing(true);
    fetchData();
  };

  const handleCopyFingerprint = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedFingerprint(true);
    setTimeout(() => setCopiedFingerprint(false), 2000);
  };

  const handleTransition = async (targetState: RolloutLifecycleState) => {
    if (!rolloutId) return;
    const reason = window.prompt(
      `Transition rollout to ${targetState}. Enter rationale for audit log:`,
      `Transitioned to ${targetState} by @${user?.username || 'operator'}`
    );
    if (reason === null) return;

    try {
      await rolloutApi.transitionRolloutLifecycle(rolloutId, {
        target_state: targetState,
        reason,
      });
      fetchData();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Lifecycle transition failed.');
    }
  };

  const handleRunGate = async () => {
    if (!rolloutId) return;
    setEvaluatingGate(true);
    try {
      await rolloutApi.evaluateGate(rolloutId);
      await fetchData();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Gate evaluation failed.');
    } finally {
      setEvaluatingGate(false);
    }
  };

  const handleRunGuard = async () => {
    if (!rolloutId) return;
    setEvaluatingGuard(true);
    try {
      await rolloutApi.evaluateGuard(rolloutId);
      await fetchData();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Guard evaluation failed.');
    } finally {
      setEvaluatingGuard(false);
    }
  };

  const handleAcknowledge = async (investigationId: string) => {
    try {
      await invApi.updateInvestigation(investigationId, { status: 'ACKNOWLEDGED' });
      fetchData();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to acknowledge.');
    }
  };

  const handleMarkInvestigating = async (investigationId: string) => {
    try {
      await invApi.updateInvestigation(investigationId, { status: 'INVESTIGATING' });
      fetchData();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to mark as investigating.');
    }
  };

  const handleConfirmResolve = async (reason: string) => {
    if (!resolvingFinding) return;
    await invApi.updateInvestigation(resolvingFinding.id, {
      status: 'RESOLVED',
      resolution_reason: reason,
    });
    setResolvingFinding(null);
    fetchData();
  };

  const handleConfirmDismiss = async (reason: string) => {
    if (!dismissingFinding) return;
    await invApi.updateInvestigation(dismissingFinding.id, {
      status: 'DISMISSED',
      resolution_reason: reason,
    });
    setDismissingFinding(null);
    fetchData();
  };

  const handleConfirmAssign = async (assigneeId: number | null) => {
    if (!assigningFinding) return;
    await invApi.updateInvestigation(assigningFinding.id, {
      assignee_id: assigneeId ?? -1,
    });
    setAssigningFinding(null);
    fetchData();
  };

  const handleConfirmCreateFinding = async (data: {
    finding_key: string;
    title: string;
    description: string;
    severity: 'CRITICAL' | 'WARNING' | 'INFORMATIONAL';
    assignee_id?: number | null;
  }) => {
    if (!rolloutId) return;
    await invApi.createInvestigation(rolloutId, data);
    setIsCreatingFinding(false);
    fetchData();
  };

  const handleAddNote = async (investigationId: string) => {
    const draft = noteDrafts[investigationId]?.trim();
    if (!draft) return;
    setSubmittingNote((prev) => ({ ...prev, [investigationId]: true }));
    try {
      await invApi.addInvestigationNote(investigationId, { content: draft });
      setNoteDrafts((prev) => ({ ...prev, [investigationId]: '' }));
      fetchData();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to add note.');
    } finally {
      setSubmittingNote((prev) => ({ ...prev, [investigationId]: false }));
    }
  };

  // Metric Comparison Data Preparation
  const metricItems = useMemo(() => {
    const src = (guardAssessment as Record<string, any>) || (rollout?.last_guard_assessment as Record<string, any>) || null;
    if (!src) return [];

    // Check if metric_evaluations exists
    if (Array.isArray(src.metric_evaluations) && src.metric_evaluations.length > 0) {
      return src.metric_evaluations.map((me: any) => {
        const ctrl = me.control_value ?? null;
        const trt = me.treatment_value ?? null;
        const absDiff = me.absolute_difference ?? (ctrl !== null && trt !== null ? trt - ctrl : null);
        const rel = getRelativeDiff(ctrl, trt);
        const sampleCounts = src.sample_counts || {};
        const rule = (me.triggered_rules && me.triggered_rules[0]) || null;
        return {
          metric_name: me.metric_name,
          severity: me.severity || 'NOMINAL',
          control_value: ctrl,
          treatment_value: trt,
          absolute_difference: absDiff,
          relative_difference_formatted: rel.formatted,
          is_regression: rel.isRegression,
          threshold: rule?.threshold ?? null,
          threshold_message: rule?.message ?? null,
          control_samples: sampleCounts[rollout?.control_variant || 'control'] ?? sampleCounts.control ?? src.sample_count_control ?? null,
          treatment_samples: sampleCounts[rollout?.treatment_variants?.[0] || 'treatment'] ?? sampleCounts.treatment ?? src.sample_count_treatment ?? null,
          window_start: src.window_start,
          window_end: src.window_end,
          evidence_quality: src.evidence_quality || rollout?.evidence_quality || 'UNKNOWN',
        };
      });
    }

    // Fallback: rule_results or flat comparison
    if (src.control_value !== undefined || src.treatment_value !== undefined || src.rule_results) {
      const rr = (src.rule_results && src.rule_results[0]) || {};
      const metricName = rr.metric_name || 'http_error_rate';
      const ctrl = src.control_value ?? null;
      const trt = src.treatment_value ?? rr.observed_value ?? null;
      const absDiff = src.absolute_difference ?? (ctrl !== null && trt !== null ? trt - ctrl : null);
      const rel = getRelativeDiff(ctrl, trt);
      return [
        {
          metric_name: metricName,
          severity: rr.breached ? rr.status || 'CRITICAL' : 'NOMINAL',
          control_value: ctrl,
          treatment_value: trt,
          absolute_difference: absDiff,
          relative_difference_formatted: rel.formatted,
          is_regression: rel.isRegression,
          threshold: rr.threshold ?? null,
          threshold_message: rr.breached ? `Threshold breached (max ${rr.threshold})` : null,
          control_samples: src.sample_count_control ?? null,
          treatment_samples: src.sample_count_treatment ?? null,
          window_start: src.window_start,
          window_end: src.window_end,
          evidence_quality: src.evidence_quality || rollout?.evidence_quality || 'UNKNOWN',
        },
      ];
    }

    return [];
  }, [guardAssessment, rollout]);

  // Historical Telemetry Points from Chronicle Events
  const timeSeriesPoints = useMemo(() => {
    const points: Array<{
      timestamp: string;
      control: number;
      treatment: number;
      timeLabel: string;
    }> = [];

    chronicleEvents.forEach((ev) => {
      if (
        ev.event_type === 'GUARD_ASSESSMENT_CREATED' ||
        ev.event_type === 'METRIC_OBSERVATION_RECORDED'
      ) {
        const p = (ev.payload || {}) as Record<string, any>;
        const ctrl = p.control_value ?? (Array.isArray(p.metric_evaluations) ? p.metric_evaluations[0]?.control_value : undefined);
        const trt = p.treatment_value ?? (Array.isArray(p.metric_evaluations) ? p.metric_evaluations[0]?.treatment_value : undefined);
        if (typeof ctrl === 'number' && typeof trt === 'number') {
          points.push({
            timestamp: ev.event_timestamp,
            control: ctrl,
            treatment: trt,
            timeLabel: new Date(ev.event_timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          });
        }
      }
    });

    return points;
  }, [chronicleEvents]);

  // Derived Investigation Status Summary
  const unresolvedInvs = useMemo(
    () => investigations.filter((i) => ['OPEN', 'ACKNOWLEDGED', 'INVESTIGATING'].includes(i.status)),
    [investigations]
  );
  const highestInvSeverity = useMemo(() => {
    if (unresolvedInvs.some((i) => i.severity === 'CRITICAL')) return 'CRITICAL';
    if (unresolvedInvs.some((i) => i.severity === 'WARNING')) return 'WARNING';
    if (unresolvedInvs.length > 0) return 'INFORMATIONAL';
    return null;
  }, [unresolvedInvs]);

  // Filtered Investigations
  const filteredInvestigations = useMemo(() => {
    if (invFilter === 'UNRESOLVED') {
      return investigations.filter((i) => ['OPEN', 'ACKNOWLEDGED', 'INVESTIGATING'].includes(i.status));
    }
    if (invFilter === 'RESOLVED') {
      return investigations.filter((i) => ['RESOLVED', 'DISMISSED'].includes(i.status));
    }
    return investigations;
  }, [investigations, invFilter]);

  // Filtered Chronicle Events
  const filteredChronicleEvents = useMemo(() => {
    if (chronicleFilter === 'GATE_GUARD') {
      return chronicleEvents.filter(
        (ev) =>
          ev.event_type.startsWith('GATE') ||
          ev.event_type.startsWith('GUARD') ||
          ev.event_type.startsWith('METRIC')
      );
    }
    if (chronicleFilter === 'LIFECYCLE') {
      return chronicleEvents.filter(
        (ev) =>
          ev.event_type.startsWith('LIFECYCLE') ||
          ev.event_type.startsWith('ROLLOUT')
      );
    }
    if (chronicleFilter === 'INVESTIGATIONS') {
      return chronicleEvents.filter((ev) => ev.event_type.startsWith('INVESTIGATION'));
    }
    if (chronicleFilter === 'FLAGSMITH') {
      return chronicleEvents.filter((ev) => ev.event_type.startsWith('FLAGSMITH'));
    }
    return chronicleEvents;
  }, [chronicleEvents, chronicleFilter]);

  if (isLoading) {
    return (
      <div className="p-16 text-center text-xs text-[#626C7A] dark:text-[#A0A8B5] animate-pulse font-mono">
        Loading rollout details, telemetry state, and Flagsmith snapshot context...
      </div>
    );
  }

  if (error || !rollout) {
    return (
      <div className="space-y-4">
        <Button
          variant="outline"
          size="sm"
          onClick={() => navigate('/app/rollouts')}
          leftIcon={<ArrowLeft className="h-4 w-4" />}
        >
          Back to Rollouts
        </Button>
        <EmptyState
          icon={<AlertOctagon className="h-8 w-8 text-[#E36B72]" />}
          title="Rollout Not Found"
          description={error || `Could not find rollout with ID: ${rolloutId}`}
        />
      </div>
    );
  }

  const normStatus = rollout.status.toUpperCase();
  const isTerminal = ['SUCCESSFULLY_COMPLETED', 'STOPPED', 'ROLLED_BACK', 'CANCELLED'].includes(
    normStatus
  );

  const alloc = formatAllocation(
    rollout.rollout_type,
    rollout.control_variant,
    rollout.treatment_variants
  );

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <PageHeader
        title={rollout.feature_name}
        description={`Rollout ID: ${rollout.rollout_id} · Environment: ${rollout.environment} · Project: ${rollout.project_name || 'Flagsmith Default'}`}
        breadcrumbs={[
          { label: 'Command Center', href: '/app' },
          { label: 'Rollouts', href: '/app/rollouts' },
          { label: rollout.feature_name },
        ]}
        badge={
          <div className="flex items-center gap-2">
            <StatusBadge status={rollout.status} size="sm" label={`LIFECYCLE: ${rollout.status}`} />
            <StatusBadge
              status={rollout.last_guard_status || 'NOT_EVALUATED'}
              size="sm"
              label={`GUARD: ${rollout.last_guard_status || 'NOT_EVALUATED'}`}
            />
          </div>
        }
        actions={
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={handleRefresh}
              isLoading={isRefreshing}
              leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
            >
              Refresh
            </Button>

            {/* Operator/Admin Lifecycle Transitions */}
            {isOperatorOrAdmin && !isTerminal && (
              <>
                {normStatus === 'DRAFT' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleTransition('GATE_EVALUATED')}
                  >
                    Mark Gate Evaluated
                  </Button>
                )}
                {normStatus === 'GATE_EVALUATED' && (
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => handleTransition('ACTIVE')}
                    leftIcon={<Play className="h-3.5 w-3.5" />}
                  >
                    Activate Rollout
                  </Button>
                )}
                {normStatus === 'ACTIVE' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleTransition('PAUSED')}
                    leftIcon={<Pause className="h-3.5 w-3.5 text-[#D6A34D]" />}
                  >
                    Pause Traffic
                  </Button>
                )}
                {normStatus === 'PAUSED' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleTransition('ACTIVE')}
                    leftIcon={<Play className="h-3.5 w-3.5 text-[#477BC4] dark:text-[#83A9E8]" />}
                  >
                    Resume Traffic
                  </Button>
                )}
                {['ACTIVE', 'PAUSED'].includes(normStatus) && (
                  <>
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => handleTransition('SUCCESSFULLY_COMPLETED')}
                      leftIcon={<CheckCircle2 className="h-3.5 w-3.5" />}
                    >
                      Complete 100%
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleTransition('ROLLED_BACK')}
                      className="text-[#E36B72] hover:border-[#E36B72]/40"
                      leftIcon={<RotateCcw className="h-3.5 w-3.5" />}
                    >
                      Roll Back
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleTransition('STOPPED')}
                      className="text-[#626C7A] dark:text-[#A0A8B5] hover:text-[#202630] dark:hover:text-[#F1F3F6]"
                    >
                      Stop
                    </Button>
                  </>
                )}
              </>
            )}
          </div>
        }
      />

      {/* Navigation Tabs */}
      <div className="flex items-center gap-1 border-b border-[#E1E5EB] dark:border-[#303946] pb-2 overflow-x-auto">
        {[
          { id: 'overview', label: '1. Overview', icon: Layers },
          { id: 'metrics', label: '2. Metric Comparison', icon: Activity },
          {
            id: 'investigations',
            label: `3. Investigations & Notes (${investigations.length})`,
            icon: ShieldAlert,
          },
          {
            id: 'chronicle',
            label: `4. Chronicle History (${chronicleEvents.length})`,
            icon: ScrollText,
          },
          { id: 'flagsmith', label: '5. Flagsmith Context', icon: Cpu },
        ].map((t) => {
          const Icon = t.icon;
          const isActive = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id as typeof activeTab)}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold flex items-center gap-1.5 transition-colors whitespace-nowrap ${
                isActive
                  ? 'bg-[#EAF1FA] text-[#477BC4] dark:bg-[#26364B] dark:text-[#83A9E8] shadow-2xs'
                  : 'text-[#626C7A] dark:text-[#A0A8B5] hover:text-[#202630] dark:hover:text-[#F1F3F6] hover:bg-[#F4F5F7] dark:hover:bg-[#252D38]'
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {t.label}
            </button>
          );
        })}
      </div>

      {/* ─────────────────────────────────────────────────────────────────── */}
      {/* TAB 1: OVERVIEW */}
      {/* ─────────────────────────────────────────────────────────────────── */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {/* High-level Status Overview Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {/* 1. Lifecycle Status */}
            <div className="p-4 rounded-xl border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630]">
              <span className="text-3xs uppercase tracking-wider font-mono text-[#626C7A] dark:text-[#A0A8B5] block mb-1.5">
                Rollout Lifecycle
              </span>
              <div className="flex items-center gap-2 mb-2">
                <StatusBadge status={rollout.status} size="sm" />
              </div>
              <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5] leading-relaxed">
                {normStatus === 'ACTIVE'
                  ? 'Active in production, serving partitioned live traffic.'
                  : normStatus === 'PAUSED'
                  ? 'Traffic paused; traffic held at previous stable baseline.'
                  : normStatus === 'SUCCESSFULLY_COMPLETED'
                  ? 'Promoted to 100% of production traffic.'
                  : normStatus === 'ROLLED_BACK'
                  ? 'Safely reverted to baseline control variant.'
                  : `Current lifecycle state is ${rollout.status}.`}
              </p>
            </div>

            {/* 2. Guard Operational Health */}
            <div className="p-4 rounded-xl border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630]">
              <span className="text-3xs uppercase tracking-wider font-mono text-[#626C7A] dark:text-[#A0A8B5] block mb-1.5">
                Guard Telemetry Health
              </span>
              <div className="flex items-center gap-2 mb-2">
                <StatusBadge status={rollout.last_guard_status || 'NOT_EVALUATED'} size="sm" />
                <Badge variant="outline" size="sm" className="font-mono text-3xs">
                  {rollout.evidence_quality || 'UNKNOWN'}
                </Badge>
              </div>
              <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5]">
                {rollout.consecutive_breaches && rollout.consecutive_breaches > 0
                  ? `${rollout.consecutive_breaches} consecutive sliding window breaches.`
                  : 'Zero consecutive telemetry breaches detected.'}
              </p>
            </div>

            {/* 3. Investigation Status */}
            <div className="p-4 rounded-xl border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630]">
              <span className="text-3xs uppercase tracking-wider font-mono text-[#626C7A] dark:text-[#A0A8B5] block mb-1.5">
                Investigation Status
              </span>
              <div className="flex items-center gap-2 mb-2">
                {highestInvSeverity ? (
                  <Badge
                    variant="neutral"
                    size="sm"
                    className={
                      highestInvSeverity === 'CRITICAL'
                        ? 'bg-[#FDF1F2] text-[#8B2127] dark:bg-[#2D1B1E] dark:text-[#F09B9F] border-[#F4B6BA] dark:border-[#4F2B30]'
                        : 'bg-[#FCF7ED] text-[#7D5715] dark:bg-[#2C2417] dark:text-[#E6C078] border-[#F2D79E] dark:border-[#4D3E25]'
                    }
                  >
                    {unresolvedInvs.length} UNRESOLVED ({highestInvSeverity})
                  </Badge>
                ) : investigations.length > 0 ? (
                  <Badge variant="neutral" size="sm" className="bg-[#EBF7F2] text-[#246347] dark:bg-[#182921] dark:text-[#86D1AB]">
                    ALL {investigations.length} RESOLVED
                  </Badge>
                ) : (
                  <Badge variant="neutral" size="sm" className="text-[#626C7A] dark:text-[#A0A8B5]">
                    NO FINDINGS
                  </Badge>
                )}
              </div>
              <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5]">
                {unresolvedInvs.length > 0
                  ? `${unresolvedInvs.length} findings require operator investigation.`
                  : 'No open findings or breaches currently pending.'}
              </p>
            </div>

            {/* 4. Latest Recommendation & Decision */}
            <div className="p-4 rounded-xl border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630]">
              <span className="text-3xs uppercase tracking-wider font-mono text-[#626C7A] dark:text-[#A0A8B5] block mb-1.5">
                Guard Recommendation
              </span>
              <div className="flex items-center gap-2 mb-2">
                <span className="text-sm font-bold text-[#477BC4] dark:text-[#83A9E8] font-mono">
                  {rollout.last_guard_recommendation || 'NONE'}
                </span>
                <Badge variant="neutral" size="sm" className="font-mono text-3xs">
                  GATE: {rollout.last_gate_status || 'N/A'}
                </Badge>
              </div>
              <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5] truncate">
                Last evaluated:{' '}
                {rollout.last_evaluated_at
                  ? new Date(rollout.last_evaluated_at).toLocaleTimeString()
                  : 'Never'}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Configuration & Allocation Card */}
            <Card className="lg:col-span-2 border-[#E1E5EB] dark:border-[#303946]">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="text-sm">Configuration & Allocation Specifications</CardTitle>
                    <CardDescription>
                      Variant distributions, deterministic parameters, and cryptographic fingerprints.
                    </CardDescription>
                  </div>
                  <Badge variant="outline" size="sm" className="font-mono text-3xs uppercase">
                    {rollout.rollout_type}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 font-mono text-xs">
                  <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946]">
                    <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                      Rollout Type & Mode
                    </span>
                    <span className="font-semibold text-[#202630] dark:text-[#F1F3F6] text-sm">
                      {alloc.label}
                    </span>
                    <span className="text-3xs text-[#626C7A] dark:text-[#A0A8B5] block mt-1">
                      {alloc.sub || (rollout.is_experiment ? 'Experiment active' : 'Safety rollout')}
                    </span>
                  </div>

                  <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946]">
                    <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                      Config Version & Hash
                    </span>
                    <span className="font-semibold text-[#202630] dark:text-[#F1F3F6] text-sm">
                      v{rollout.config_version}
                    </span>
                    <div className="flex items-center gap-1.5 mt-1">
                      <span className="text-3xs text-[#626C7A] dark:text-[#A0A8B5] truncate max-w-[180px]">
                        {rollout.config_fingerprint || '—'}
                      </span>
                      {rollout.config_fingerprint && (
                        <button
                          type="button"
                          onClick={() => handleCopyFingerprint(rollout.config_fingerprint)}
                          className="text-[#477BC4] dark:text-[#83A9E8] hover:opacity-80"
                          title="Copy full fingerprint"
                        >
                          {copiedFingerprint ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946]">
                    <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                      Control Variant
                    </span>
                    <span className="font-semibold text-[#202630] dark:text-[#F1F3F6]">
                      {rollout.control_variant || 'None'}
                    </span>
                  </div>

                  <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946]">
                    <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                      Treatment Variant(s)
                    </span>
                    <span className="font-semibold text-[#202630] dark:text-[#F1F3F6]">
                      {rollout.treatment_variants && rollout.treatment_variants.length > 0
                        ? rollout.treatment_variants.join(', ')
                        : 'None'}
                    </span>
                  </div>
                </div>

                {/* Explicit Configured Allocations Breakdown */}
                <div className="p-3.5 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946] space-y-2">
                  <span className="text-xs font-semibold text-[#202630] dark:text-[#F1F3F6] block">
                    Configured Traffic Allocations
                  </span>
                  {rollout.variant_allocations && rollout.variant_allocations.length > 0 ? (
                    <div className="space-y-1.5 font-mono text-2xs">
                      {rollout.variant_allocations.map((va, idx) => (
                        <div key={idx} className="flex items-center justify-between">
                          <span className="text-[#626C7A] dark:text-[#A0A8B5]">{va.variant}</span>
                          <span className="font-semibold text-[#202630] dark:text-[#F1F3F6]">
                            {va.percentage !== undefined ? `${va.percentage}%` : 'Unspecified'}
                          </span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5] italic">
                      {rollout.rollout_type === 'BOOLEAN_TOGGLE'
                        ? 'Boolean flag toggle; binary enabled/disabled allocation (100% active state when enabled).'
                        : 'No granular variant allocations specified in rollout definition.'}
                    </p>
                  )}
                </div>

                {/* Gate & Guard Orchestration Evaluation Details */}
                <div className="p-4 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946] space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-[#202630] dark:text-[#F1F3F6]">
                      Safety Engine Orchestration Status
                    </span>
                    <div className="flex items-center gap-2">
                      {isOperatorOrAdmin && (
                        <>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={handleRunGate}
                            isLoading={evaluatingGate}
                            className="text-2xs h-7"
                          >
                            Evaluate Gate
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={handleRunGuard}
                            isLoading={evaluatingGuard}
                            className="text-2xs h-7"
                          >
                            Evaluate Guard
                          </Button>
                        </>
                      )}
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                    <div className="p-2.5 rounded bg-white dark:bg-[#202630] border border-[#E1E5EB] dark:border-[#303946] space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="text-3xs uppercase font-mono text-[#8992A0] dark:text-[#737E8D]">
                          Gate Pre-Rollout Validation
                        </span>
                        <StatusBadge status={rollout.last_gate_status || 'NOT_EVALUATED'} size="sm" />
                      </div>
                      <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5] mt-1">
                        {gateAssessment
                          ? `${(gateAssessment as any).overall_status || 'EVALUATED'} - 6 deterministic failure scenarios validated.`
                          : 'No pre-rollout Gate simulation run yet.'}
                      </p>
                    </div>

                    <div className="p-2.5 rounded bg-white dark:bg-[#202630] border border-[#E1E5EB] dark:border-[#303946] space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="text-3xs uppercase font-mono text-[#8992A0] dark:text-[#737E8D]">
                          Guard Live Risk Policy
                        </span>
                        <StatusBadge status={rollout.last_guard_status || 'NOT_EVALUATED'} size="sm" />
                      </div>
                      <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5] mt-1">
                        Recommendation: <strong>{rollout.last_guard_recommendation || 'NONE'}</strong> · Policy window: 5 min
                      </p>
                    </div>
                  </div>
                </div>

                {/* Architectural Boundary Notice */}
                <div className="p-3 rounded-lg bg-[#EAF1FA]/60 dark:bg-[#26364B]/40 border border-[#477BC4]/20 dark:border-[#83A9E8]/20 flex items-start gap-2 text-2xs text-[#626C7A] dark:text-[#A0A8B5]">
                  <Info className="h-4 w-4 text-[#477BC4] dark:text-[#83A9E8] shrink-0 mt-0.5" />
                  <p>
                    <strong>Architectural Notice:</strong> RAMPART recommendations (PROCEED, HOLD, ROLLBACK) and Gate assessments do not directly mutate remote Flagsmith feature states or traffic weights. Operators retain authoritative control over traffic changes.
                  </p>
                </div>
              </CardContent>
            </Card>

            {/* Lifecycle Progression & Audit Card */}
            <Card className="border-[#E1E5EB] dark:border-[#303946]">
              <CardHeader>
                <CardTitle className="text-sm">Lifecycle Transition History</CardTitle>
                <CardDescription>
                  Chronological record of state changes executed on this rollout.
                </CardDescription>
              </CardHeader>
              <CardContent>
                {lifecycleHistory.length === 0 ? (
                  <div className="text-2xs text-[#8992A0] dark:text-[#737E8D] italic py-4 text-center">
                    No recorded lifecycle transitions for this rollout.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {lifecycleHistory.map((tr) => (
                      <div
                        key={tr.id}
                        className="p-2.5 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946] text-xs"
                      >
                        <div className="flex items-center justify-between text-2xs font-mono text-[#8992A0] dark:text-[#737E8D] mb-1">
                          <span className="font-semibold text-[#477BC4] dark:text-[#83A9E8]">
                            {tr.from_state} → {tr.to_state}
                          </span>
                          <span>{new Date(tr.created_at).toLocaleTimeString()}</span>
                        </div>
                        <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5]">
                          {tr.reason || 'No transition rationale provided'}
                        </p>
                        <span className="text-3xs font-mono text-[#8992A0] dark:text-[#737E8D] block mt-1">
                          Actor: @{tr.actor_username}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      )}

      {/* ─────────────────────────────────────────────────────────────────── */}
      {/* TAB 2: METRIC COMPARISON */}
      {/* ─────────────────────────────────────────────────────────────────── */}
      {activeTab === 'metrics' && (
        <div className="space-y-6">
          <Card className="border-[#E1E5EB] dark:border-[#303946]">
            <CardHeader>
              <div className="flex items-center justify-between flex-wrap gap-2">
                <div>
                  <CardTitle className="text-sm">Control vs. Treatment Telemetry Assessment</CardTitle>
                  <CardDescription>
                    Real-time metric comparisons extracted from Prometheus sliding windows.
                  </CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="outline" size="sm" className="font-mono text-2xs">
                    Quality: {rollout.evidence_quality || 'UNKNOWN'}
                  </Badge>
                  {isOperatorOrAdmin && (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleRunGuard}
                      isLoading={evaluatingGuard}
                      leftIcon={<RefreshCw className="h-3 w-3" />}
                    >
                      Run Guard Evaluation
                    </Button>
                  )}
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-5">
              {/* Telemetry Window Summary Bar */}
              <div className="p-4 rounded-xl bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946]">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 font-mono text-xs">
                  <div>
                    <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                      Guard Status
                    </span>
                    <span className="font-bold text-[#202630] dark:text-[#F1F3F6] text-sm">
                      {rollout.last_guard_status || 'NOT_EVALUATED'}
                    </span>
                  </div>
                  <div>
                    <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                      Consecutive Breaches
                    </span>
                    <span className="font-bold text-[#D6A34D] text-sm">
                      {rollout.consecutive_breaches || 0}
                    </span>
                  </div>
                  <div>
                    <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                      Recommendation
                    </span>
                    <span className="font-bold text-[#477BC4] dark:text-[#83A9E8] text-sm">
                      {rollout.last_guard_recommendation || 'NONE'}
                    </span>
                  </div>
                  <div>
                    <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                      Last Evaluated
                    </span>
                    <span className="text-[#626C7A] dark:text-[#A0A8B5] text-xs">
                      {rollout.last_evaluated_at
                        ? new Date(rollout.last_evaluated_at).toLocaleTimeString()
                        : 'Never'}
                    </span>
                  </div>
                </div>
              </div>

              {/* Detailed Metrics Table */}
              {metricItems.length === 0 ? (
                <EmptyState
                  icon={<Activity className="h-8 w-8 text-[#8992A0] dark:text-[#737E8D]" />}
                  title="No Telemetry Observations Recorded"
                  description="No Guard evaluation has been performed for this rollout yet. Connect Prometheus or run a Guard evaluation to compare metrics."
                  className="py-10"
                />
              ) : (
                <div className="space-y-4">
                  <div className="overflow-x-auto rounded-lg border border-[#E1E5EB] dark:border-[#303946]">
                    <table className="w-full text-left text-xs font-mono">
                      <thead className="bg-[#F9FAFB] dark:bg-[#252D38] border-b border-[#E1E5EB] dark:border-[#303946] text-[#626C7A] dark:text-[#A0A8B5] text-3xs uppercase tracking-wider">
                        <tr>
                          <th className="px-4 py-2.5">Metric</th>
                          <th className="px-4 py-2.5">Control</th>
                          <th className="px-4 py-2.5">Treatment</th>
                          <th className="px-4 py-2.5">Abs. Delta</th>
                          <th className="px-4 py-2.5">Rel. Delta</th>
                          <th className="px-4 py-2.5">Sample Counts</th>
                          <th className="px-4 py-2.5">Threshold</th>
                          <th className="px-4 py-2.5">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#E1E5EB] dark:divide-[#303946] bg-white dark:bg-[#202630]">
                        {metricItems.map((m, i) => (
                          <tr key={i} className="hover:bg-[#F4F5F7] dark:hover:bg-[#252D38]/50">
                            <td className="px-4 py-3 font-semibold text-[#202630] dark:text-[#F1F3F6]">
                              {m.metric_name}
                            </td>
                            <td className="px-4 py-3 text-[#626C7A] dark:text-[#A0A8B5]">
                              {formatMetricVal(m.metric_name, m.control_value)}
                            </td>
                            <td className="px-4 py-3 font-medium text-[#202630] dark:text-[#F1F3F6]">
                              {formatMetricVal(m.metric_name, m.treatment_value)}
                            </td>
                            <td className="px-4 py-3">
                              {m.absolute_difference !== null && m.absolute_difference !== undefined ? (
                                <span
                                  className={
                                    m.is_regression
                                      ? 'text-[#E36B72] font-semibold'
                                      : 'text-[#55A985] font-semibold'
                                  }
                                >
                                  {m.absolute_difference > 0 ? '+' : ''}
                                  {formatMetricVal(m.metric_name, m.absolute_difference)}
                                </span>
                              ) : (
                                <span className="text-[#8992A0] dark:text-[#737E8D]">—</span>
                              )}
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={
                                  m.is_regression && m.relative_difference_formatted !== '—'
                                    ? 'text-[#E36B72] font-semibold'
                                    : m.relative_difference_formatted !== '—'
                                    ? 'text-[#55A985] font-semibold'
                                    : 'text-[#8992A0] dark:text-[#737E8D]'
                                }
                              >
                                {m.relative_difference_formatted}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-2xs text-[#626C7A] dark:text-[#A0A8B5]">
                              {m.control_samples !== null && m.treatment_samples !== null
                                ? `Ctrl: ${m.control_samples} / Trt: ${m.treatment_samples}`
                                : 'Missing counts'}
                            </td>
                            <td className="px-4 py-3 text-2xs text-[#626C7A] dark:text-[#A0A8B5]">
                              {m.threshold !== null && m.threshold !== undefined
                                ? `Max ${formatMetricVal(m.metric_name, m.threshold)}`
                                : 'No threshold'}
                            </td>
                            <td className="px-4 py-3">
                              <StatusBadge status={m.severity} size="sm" />
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {/* Time-Series Trend Line (Only rendered when actual historical observation points exist) */}
                  {timeSeriesPoints.length >= 2 ? (
                    <div className="p-4 rounded-xl border border-[#E1E5EB] dark:border-[#303946] bg-[#F9FAFB] dark:bg-[#111318]/50 space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-[#202630] dark:text-[#F1F3F6]">
                          Telemetry Trend Over Time ({timeSeriesPoints.length} observations)
                        </span>
                        <div className="flex items-center gap-3 text-3xs font-mono">
                          <span className="flex items-center gap-1">
                            <span className="h-2 w-2 rounded-full bg-[#477BC4] dark:bg-[#83A9E8]" />
                            Treatment
                          </span>
                          <span className="flex items-center gap-1">
                            <span className="h-2 w-2 rounded-full bg-[#8992A0]" />
                            Control
                          </span>
                        </div>
                      </div>

                      {/* SVG Sparkline Chart */}
                      <div className="h-32 w-full pt-2">
                        <svg className="h-full w-full overflow-visible" viewBox="0 0 400 100">
                          {/* Grid line */}
                          <line x1="0" y1="50" x2="400" y2="50" stroke="#303946" strokeDasharray="2,2" strokeWidth="0.5" />
                          {/* Polylines */}
                          {(() => {
                            const maxVal = Math.max(
                              ...timeSeriesPoints.map((p) => Math.max(p.control, p.treatment)),
                              0.01
                            );
                            const minVal = Math.min(
                              ...timeSeriesPoints.map((p) => Math.min(p.control, p.treatment)),
                              0
                            );
                            const range = maxVal - minVal || 1;
                            const getY = (v: number) => 90 - ((v - minVal) / range) * 80;
                            const getX = (idx: number) => (idx / (timeSeriesPoints.length - 1)) * 390 + 5;

                            const ctrlPoints = timeSeriesPoints
                              .map((p, idx) => `${getX(idx)},${getY(p.control)}`)
                              .join(' ');
                            const trtPoints = timeSeriesPoints
                              .map((p, idx) => `${getX(idx)},${getY(p.treatment)}`)
                              .join(' ');

                            return (
                              <>
                                <polyline
                                  fill="none"
                                  stroke="#8992A0"
                                  strokeWidth="1.5"
                                  strokeDasharray="4,3"
                                  points={ctrlPoints}
                                />
                                <polyline
                                  fill="none"
                                  stroke="#477BC4"
                                  strokeWidth="2"
                                  points={trtPoints}
                                />
                                {timeSeriesPoints.map((p, idx) => (
                                  <circle
                                    key={idx}
                                    cx={getX(idx)}
                                    cy={getY(p.treatment)}
                                    r="2.5"
                                    className="fill-[#477BC4] dark:fill-[#83A9E8]"
                                  />
                                ))}
                              </>
                            );
                          })()}
                        </svg>
                      </div>
                      <div className="flex justify-between text-3xs font-mono text-[#8992A0] dark:text-[#737E8D]">
                        <span>First: {timeSeriesPoints[0]?.timeLabel}</span>
                        <span>Latest: {timeSeriesPoints[timeSeriesPoints.length - 1]?.timeLabel}</span>
                      </div>
                    </div>
                  ) : (
                    <div className="p-4 rounded-xl border border-[#E1E5EB] dark:border-[#303946] bg-[#F9FAFB] dark:bg-[#111318]/50 text-center py-6">
                      <Clock className="h-5 w-5 text-[#8992A0] dark:text-[#737E8D] mx-auto mb-1.5" />
                      <p className="text-xs font-semibold text-[#202630] dark:text-[#F1F3F6]">
                        Single Evaluation Window Recorded
                      </p>
                      <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5] mt-1 max-w-md mx-auto">
                        Time-series trend charts require at least two consecutive evaluation windows. As Guard continues polling, comparative trend lines will render automatically.
                      </p>
                    </div>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* ─────────────────────────────────────────────────────────────────── */}
      {/* TAB 3: INVESTIGATIONS & NOTES */}
      {/* ─────────────────────────────────────────────────────────────────── */}
      {activeTab === 'investigations' && (
        <Card className="border-[#E1E5EB] dark:border-[#303946]">
          <CardHeader>
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <CardTitle className="text-sm">Persistent Investigations & Operational Notes</CardTitle>
                <CardDescription>
                  Deduplicated breach findings, assignee owners, and collaborative team observations.
                </CardDescription>
              </div>
              <div className="flex items-center gap-2">
                <div className="flex items-center gap-1 bg-[#F4F5F7] dark:bg-[#252D38] p-0.5 rounded-md">
                  {(['ALL', 'UNRESOLVED', 'RESOLVED'] as const).map((filter) => (
                    <button
                      key={filter}
                      type="button"
                      onClick={() => setInvFilter(filter)}
                      className={`px-2.5 py-1 text-3xs font-mono font-semibold rounded ${
                        invFilter === filter
                          ? 'bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] shadow-2xs'
                          : 'text-[#626C7A] dark:text-[#A0A8B5] hover:text-[#202630] dark:hover:text-[#F1F3F6]'
                      }`}
                    >
                      {filter}
                    </button>
                  ))}
                </div>

                {isOperatorOrAdmin && (
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => setIsCreatingFinding(true)}
                    leftIcon={<Plus className="h-3 w-3" />}
                  >
                    Open Investigation
                  </Button>
                )}
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {filteredInvestigations.length === 0 ? (
              <EmptyState
                icon={<ShieldAlert className="h-8 w-8 text-[#8992A0] dark:text-[#737E8D]" />}
                title={
                  invFilter === 'UNRESOLVED'
                    ? 'No Open Investigations'
                    : invFilter === 'RESOLVED'
                    ? 'No Resolved Investigations'
                    : 'No Investigations Recorded'
                }
                description="No policy breaches or manual findings match the current filter for this rollout."
                className="py-10"
              />
            ) : (
              <div className="space-y-4">
                {filteredInvestigations.map((finding) => (
                  <div
                    key={finding.id}
                    className="p-4 rounded-xl border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] space-y-3"
                  >
                    {/* Header Row */}
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-sm font-semibold text-[#202630] dark:text-[#F1F3F6]">
                            {finding.title}
                          </span>
                          <span className="text-2xs font-mono px-1.5 py-0.5 rounded bg-[#F4F5F7] dark:bg-[#252D38] text-[#626C7A] dark:text-[#A0A8B5]">
                            {finding.finding_key}
                          </span>
                        </div>
                        {finding.description && (
                          <p className="text-xs text-[#626C7A] dark:text-[#A0A8B5] mt-1">
                            {finding.description}
                          </p>
                        )}
                      </div>

                      <div className="flex items-center gap-2">
                        <StatusBadge status={finding.status} size="sm" />
                        <Badge
                          variant={finding.severity === 'CRITICAL' ? 'accent' : 'neutral'}
                          size="sm"
                          className={
                            finding.severity === 'CRITICAL'
                              ? 'bg-[#FDF1F2] text-[#8B2127] dark:bg-[#2D1B1E] dark:text-[#F09B9F] border-[#F4B6BA] dark:border-[#4F2B30]'
                              : 'bg-[#FCF7ED] text-[#7D5715] dark:bg-[#2C2417] dark:text-[#E6C078] border-[#F2D79E] dark:border-[#4D3E25]'
                          }
                        >
                          {finding.severity}
                        </Badge>
                      </div>
                    </div>

                    {/* Metadata Row */}
                    <div className="flex flex-wrap items-center gap-3 text-2xs text-[#8992A0] dark:text-[#737E8D] font-mono">
                      <span>First seen: {new Date(finding.first_seen_at).toLocaleString()}</span>
                      <span>·</span>
                      <span>Last seen: {new Date(finding.last_seen_at).toLocaleString()}</span>
                      <span>·</span>
                      <span>Occurrences: {finding.occurrence_count}</span>
                      <span>·</span>
                      <span>
                        Owner:{' '}
                        <strong className="text-[#202630] dark:text-[#F1F3F6]">
                          {finding.assignee_username ? `@${finding.assignee_username}` : 'Unassigned'}
                        </strong>
                      </span>
                    </div>

                    {/* Resolution / Dismissal Banner */}
                    {(finding.status === 'RESOLVED' || finding.status === 'DISMISSED') && (
                      <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946] text-2xs space-y-1">
                        <span className="font-semibold text-[#202630] dark:text-[#F1F3F6] block">
                          {finding.status === 'RESOLVED' ? 'Resolution Rationale:' : 'Dismissal Reason:'}
                        </span>
                        <p className="text-[#626C7A] dark:text-[#A0A8B5] italic">
                          "{finding.resolution_reason || 'No detailed reason recorded.'}"
                        </p>
                        {finding.resolved_at && (
                          <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block font-mono">
                            Closed by @{finding.resolved_by_username || 'operator'} at{' '}
                            {new Date(finding.resolved_at).toLocaleString()}
                          </span>
                        )}
                      </div>
                    )}

                    {/* Operator Action Buttons */}
                    <div className="pt-2 border-t border-[#E1E5EB] dark:border-[#303946] flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        {isOperatorOrAdmin ? (
                          <>
                            {finding.status === 'OPEN' && (
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => handleAcknowledge(finding.id)}
                              >
                                Acknowledge
                              </Button>
                            )}
                            {['OPEN', 'ACKNOWLEDGED'].includes(finding.status) && (
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => handleMarkInvestigating(finding.id)}
                              >
                                Mark Investigating
                              </Button>
                            )}
                            {finding.status !== 'RESOLVED' && finding.status !== 'DISMISSED' && (
                              <>
                                <Button
                                  variant="outline"
                                  size="sm"
                                  leftIcon={<UserCheck className="h-3.5 w-3.5" />}
                                  onClick={() =>
                                    setAssigningFinding({
                                      id: finding.id,
                                      currentAssigneeId: finding.assignee_id,
                                    })
                                  }
                                >
                                  Assign...
                                </Button>
                                <Button
                                  variant="primary"
                                  size="sm"
                                  onClick={() =>
                                    setResolvingFinding({
                                      id: finding.id,
                                      title: finding.title,
                                    })
                                  }
                                >
                                  Resolve
                                </Button>
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  onClick={() =>
                                    setDismissingFinding({
                                      id: finding.id,
                                      title: finding.title,
                                    })
                                  }
                                  className="text-[#626C7A] dark:text-[#A0A8B5] hover:text-[#E36B72]"
                                >
                                  Dismiss
                                </Button>
                              </>
                            )}
                          </>
                        ) : (
                          <span className="text-2xs text-[#8992A0] dark:text-[#737E8D] italic">
                            Read-only investigation status (Operator/Admin role required).
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Investigation Notes Thread */}
                    <div className="mt-3 pt-3 border-t border-[#E1E5EB] dark:border-[#303946] space-y-2">
                      <div className="flex items-center gap-1.5 text-xs font-semibold text-[#202630] dark:text-[#F1F3F6]">
                        <MessageSquare className="h-3.5 w-3.5" />
                        <span>Team Notes</span>
                        {finding.notes && finding.notes.length > 0 && (
                          <span className="text-2xs text-[#8992A0] dark:text-[#737E8D]">
                            ({finding.notes.length})
                          </span>
                        )}
                      </div>

                      {/* Existing Notes */}
                      {finding.notes && finding.notes.length > 0 ? (
                        <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
                          {finding.notes.map((note) => (
                            <div
                              key={note.id}
                              className="p-2.5 rounded-lg bg-[#F9FAFB] dark:bg-[#252D38] border border-[#E1E5EB] dark:border-[#303946] text-xs"
                            >
                              <div className="flex items-center justify-between text-2xs text-[#8992A0] dark:text-[#737E8D] font-mono mb-1">
                                <span className="font-semibold text-[#202630] dark:text-[#F1F3F6]">
                                  @{note.author_username} ({note.author_role})
                                </span>
                                <span>{new Date(note.created_at).toLocaleString()}</span>
                              </div>
                              <p className="text-[#202630] dark:text-[#F1F3F6] whitespace-pre-wrap text-xs">
                                {note.content}
                              </p>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="text-2xs text-[#8992A0] dark:text-[#737E8D] italic">
                          No notes recorded yet.
                        </div>
                      )}

                      {/* Add Note Input (Available to ALL active roles: Admin, Operator, Developer) */}
                      <div className="flex gap-2 pt-2">
                        <input
                          type="text"
                          placeholder="Add an operational note or observation (press Enter or Post)..."
                          value={noteDrafts[finding.id] || ''}
                          onChange={(e) =>
                            setNoteDrafts((prev) => ({
                              ...prev,
                              [finding.id]: e.target.value,
                            }))
                          }
                          onKeyDown={(e) => {
                            if (e.key === 'Enter' && !e.shiftKey) {
                              e.preventDefault();
                              handleAddNote(finding.id);
                            }
                          }}
                          className="flex-1 text-xs rounded-md border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-[#477BC4] dark:focus:ring-[#83A9E8]"
                        />
                        <Button
                          variant="primary"
                          size="sm"
                          onClick={() => handleAddNote(finding.id)}
                          isLoading={submittingNote[finding.id]}
                          leftIcon={<Send className="h-3 w-3" />}
                        >
                          Post Note
                        </Button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* ─────────────────────────────────────────────────────────────────── */}
      {/* TAB 4: CHRONICLE HISTORY */}
      {/* ─────────────────────────────────────────────────────────────────── */}
      {activeTab === 'chronicle' && (
        <Card className="border-[#E1E5EB] dark:border-[#303946]">
          <CardHeader>
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <CardTitle className="text-sm">Chronicle Audit Timeline</CardTitle>
                <CardDescription>
                  Chronological event record of safety evaluations, lifecycle transitions, configuration changes, and operator actions.
                </CardDescription>
              </div>
              <div className="flex items-center gap-1 bg-[#F4F5F7] dark:bg-[#252D38] p-0.5 rounded-md">
                {(['ALL', 'GATE_GUARD', 'LIFECYCLE', 'INVESTIGATIONS', 'FLAGSMITH'] as const).map(
                  (f) => (
                    <button
                      key={f}
                      type="button"
                      onClick={() => setChronicleFilter(f)}
                      className={`px-2 py-1 text-3xs font-mono font-semibold rounded ${
                        chronicleFilter === f
                          ? 'bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] shadow-2xs'
                          : 'text-[#626C7A] dark:text-[#A0A8B5] hover:text-[#202630] dark:hover:text-[#F1F3F6]'
                      }`}
                    >
                      {f.replace('_', ' & ')}
                    </button>
                  )
                )}
              </div>
            </div>
          </CardHeader>
          <CardContent className="p-0">
            {filteredChronicleEvents.length === 0 ? (
              <EmptyState
                icon={<ScrollText className="h-8 w-8 text-[#8992A0] dark:text-[#737E8D]" />}
                title="No Chronicle Events"
                description="No audit events match the selected category for this rollout."
                className="py-10"
              />
            ) : (
              <div className="divide-y divide-[#E1E5EB] dark:divide-[#303946]">
                {filteredChronicleEvents.map((ev) => {
                  const actor =
                    (ev.payload?.actor_username as string) ||
                    (ev.payload?.author_username as string) ||
                    (ev.payload?.username as string) ||
                    null;
                  return (
                    <div key={ev.event_id} className="p-4 space-y-2 text-xs">
                      <div className="flex items-center justify-between flex-wrap gap-2">
                        <div className="flex items-center gap-2">
                          <Badge variant="neutral" size="sm" className="font-mono text-3xs uppercase">
                            {ev.source_component}
                          </Badge>
                          <span className="font-mono font-semibold text-[#202630] dark:text-[#F1F3F6]">
                            {ev.event_type}
                          </span>
                          {actor && (
                            <Badge variant="accent" size="sm" className="text-3xs font-mono">
                              @{actor}
                            </Badge>
                          )}
                        </div>
                        <span className="text-2xs font-mono text-[#8992A0] dark:text-[#737E8D]">
                          {new Date(ev.event_timestamp).toLocaleString()}
                        </span>
                      </div>

                      <div className="font-mono text-3xs text-[#626C7A] dark:text-[#A0A8B5] flex items-center gap-2 truncate">
                        <span>Kind: {ev.evidence_kind}</span>
                        <span>·</span>
                        <span>Hash: {ev.event_hash ? ev.event_hash.slice(0, 16) + '...' : '—'}</span>
                      </div>

                      {/* Expandable Payload */}
                      {ev.payload && Object.keys(ev.payload).length > 0 && (
                        <details className="mt-1">
                          <summary className="text-3xs text-[#477BC4] dark:text-[#83A9E8] cursor-pointer font-mono hover:underline">
                            Inspect Event Payload (JSON)
                          </summary>
                          <pre className="mt-1 p-2 rounded bg-[#F4F5F7] dark:bg-[#111318] font-mono text-3xs text-[#202630] dark:text-[#F1F3F6] overflow-x-auto max-h-40 border border-[#E1E5EB] dark:border-[#303946]">
                            {JSON.stringify(ev.payload, null, 2)}
                          </pre>
                        </details>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* ─────────────────────────────────────────────────────────────────── */}
      {/* TAB 5: FLAGSMITH CONTEXT */}
      {/* ─────────────────────────────────────────────────────────────────── */}
      {activeTab === 'flagsmith' && (
        <div className="space-y-6">
          {/* Architectural Boundary Notice */}
          <div className="p-4 rounded-xl bg-[#EAF1FA]/60 dark:bg-[#26364B]/40 border border-[#477BC4]/20 dark:border-[#83A9E8]/20 flex items-start gap-3 text-xs text-[#202630] dark:text-[#F1F3F6]">
            <Cpu className="h-5 w-5 text-[#477BC4] dark:text-[#83A9E8] shrink-0 mt-0.5" />
            <div className="space-y-1">
              <span className="font-semibold block text-[#477BC4] dark:text-[#83A9E8]">
                Read-Only Architectural Guarantee
              </span>
              <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5] leading-relaxed">
                RAMPART operates strictly read-only against the Flagsmith Management API. Configuration snapshots are ingested to evaluate safety rules, fingerprint targeting parameters, and compute pre-rollout Gate simulations. RAMPART never mutates remote flags or overwrites Flagsmith state.
              </p>
            </div>
          </div>

          {flagsmithCtx?.has_snapshot ? (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Snapshot Metadata Card */}
              <Card className="border-[#E1E5EB] dark:border-[#303946]">
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle className="text-sm">Flagsmith Snapshot Origin</CardTitle>
                      <CardDescription>
                        Metadata and validation status of the linked configuration snapshot.
                      </CardDescription>
                    </div>
                    {flagsmithCtx.flagsmith_url && (
                      <a
                        href={flagsmithCtx.flagsmith_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs text-[#477BC4] dark:text-[#83A9E8] hover:underline font-mono"
                      >
                        Open Console <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-2 gap-3 font-mono text-xs">
                    <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946]">
                      <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                        Project / Environment
                      </span>
                      <span className="font-semibold text-[#202630] dark:text-[#F1F3F6]">
                        {flagsmithCtx.project_name || 'Project'} / {flagsmithCtx.environment_name || flagsmithCtx.environment}
                      </span>
                    </div>

                    <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946]">
                      <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                        Trust & Completeness
                      </span>
                      <div className="flex items-center gap-1.5 mt-1">
                        <Badge
                          variant="neutral"
                          size="sm"
                          className={
                            flagsmithCtx.is_trusted
                              ? 'bg-[#EBF7F2] text-[#246347] dark:bg-[#182921] dark:text-[#86D1AB]'
                              : 'bg-[#FCF7ED] text-[#7D5715] dark:bg-[#2C2417] dark:text-[#E6C078]'
                          }
                        >
                          {flagsmithCtx.is_trusted ? 'TRUSTED' : 'UNTRUSTED'}
                        </Badge>
                        <span className="text-2xs text-[#626C7A] dark:text-[#A0A8B5]">
                          {flagsmithCtx.completeness || 'COMPLETE'}
                        </span>
                      </div>
                    </div>

                    <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946] col-span-2">
                      <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                        Snapshot Fingerprint (SHA-256)
                      </span>
                      <span className="font-mono text-3xs text-[#202630] dark:text-[#F1F3F6] block truncate mt-1">
                        {flagsmithCtx.fingerprint || '—'}
                      </span>
                      <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block mt-1">
                        Retrieved at:{' '}
                        {flagsmithCtx.retrieved_at
                          ? new Date(flagsmithCtx.retrieved_at).toLocaleString()
                          : 'Unknown'}
                      </span>
                    </div>
                  </div>

                  {flagsmithCtx.issues && flagsmithCtx.issues.length > 0 && (
                    <div className="p-3 rounded-lg bg-[#FCF7ED] dark:bg-[#2C2417] border border-[#F2D79E] dark:border-[#4D3E25] text-2xs text-[#7D5715] dark:text-[#E6C078] space-y-1">
                      <span className="font-semibold block">Snapshot Issues Log:</span>
                      <ul className="list-disc list-inside space-y-0.5">
                        {flagsmithCtx.issues.map((iss, idx) => (
                          <li key={idx}>{iss}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Feature & Target Specification Card */}
              <Card className="border-[#E1E5EB] dark:border-[#303946]">
                <CardHeader>
                  <CardTitle className="text-sm">Feature & Target Specification</CardTitle>
                  <CardDescription>
                    Flagsmith feature definition and active environment flag state.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-2 gap-3 font-mono text-xs">
                    <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946]">
                      <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                        Feature Name & Type
                      </span>
                      <span className="font-semibold text-[#202630] dark:text-[#F1F3F6]">
                        {flagsmithCtx.feature?.name || rollout.feature_name}
                      </span>
                      <span className="text-3xs text-[#626C7A] dark:text-[#A0A8B5] block mt-1">
                        Type: {flagsmithCtx.feature?.type || 'FLAG'}
                      </span>
                    </div>

                    <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946]">
                      <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                        Environment Flag State
                      </span>
                      <div className="flex items-center gap-2 mt-1">
                        <Badge
                          variant="neutral"
                          size="sm"
                          className={
                            flagsmithCtx.feature_state?.enabled
                              ? 'bg-[#EBF7F2] text-[#246347] dark:bg-[#182921] dark:text-[#86D1AB]'
                              : 'bg-[#F4F5F7] text-[#626C7A] dark:bg-[#252D38] dark:text-[#A0A8B5]'
                          }
                        >
                          {flagsmithCtx.feature_state?.enabled ? 'ENABLED' : 'DISABLED'}
                        </Badge>
                      </div>
                      <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block mt-1">
                        Default: {flagsmithCtx.feature?.default_enabled ? 'Enabled' : 'Disabled'}
                      </span>
                    </div>

                    <div className="p-3 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946] col-span-2">
                      <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block uppercase">
                        Configured Value & Version
                      </span>
                      <span className="font-mono text-xs text-[#202630] dark:text-[#F1F3F6] block mt-1">
                        Value:{' '}
                        {flagsmithCtx.feature_state?.value !== null && flagsmithCtx.feature_state?.value !== undefined
                          ? String(flagsmithCtx.feature_state.value)
                          : 'null'}
                      </span>
                      <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block mt-1">
                        Version: {flagsmithCtx.feature_state?.version ? `v${flagsmithCtx.feature_state.version}` : '1.0.0'} · UUID:{' '}
                        {flagsmithCtx.feature_state?.version_uuid ? flagsmithCtx.feature_state.version_uuid.slice(0, 8) + '...' : 'none'}
                      </span>
                    </div>
                  </div>

                  {/* Configured Allocation vs Observed Traffic Distribution */}
                  <div className="p-3.5 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946] space-y-2">
                    <span className="text-xs font-semibold text-[#202630] dark:text-[#F1F3F6] block">
                      Target Weights vs. Observed Distribution
                    </span>
                    <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5]">
                      Distinguishing configured target weights in Flagsmith from actual observed traffic distribution in production.
                    </p>

                    <div className="space-y-1.5 font-mono text-2xs pt-1">
                      {flagsmithCtx.configured_allocations && flagsmithCtx.configured_allocations.length > 0 ? (
                        flagsmithCtx.configured_allocations.map((ca, idx) => {
                          const observedSamples = flagsmithCtx.observed_distribution?.[ca.variant];
                          return (
                            <div key={idx} className="flex items-center justify-between border-b border-[#E1E5EB]/50 dark:border-[#303946]/50 pb-1">
                              <span className="text-[#202630] dark:text-[#F1F3F6] font-semibold">{ca.variant}</span>
                              <div className="flex items-center gap-3 text-right">
                                <span className="text-[#626C7A] dark:text-[#A0A8B5]">Target: {ca.percentage}%</span>
                                <span className="text-[#477BC4] dark:text-[#83A9E8]">
                                  Observed: {observedSamples !== undefined ? `${observedSamples} req` : 'Pending telemetry'}
                                </span>
                              </div>
                            </div>
                          );
                        })
                      ) : (
                        <div className="text-2xs text-[#8992A0] dark:text-[#737E8D] italic">
                          Boolean flag (binary 100% active state). No multivariate percentage splits configured.
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Segments & Overrides */}
                  <div className="p-3.5 rounded-lg bg-[#F9FAFB] dark:bg-[#111318]/50 border border-[#E1E5EB] dark:border-[#303946] space-y-1.5">
                    <span className="text-xs font-semibold text-[#202630] dark:text-[#F1F3F6] block">
                      Segments & Overrides
                    </span>
                    {flagsmithCtx.segments && flagsmithCtx.segments.length > 0 ? (
                      <div className="space-y-2">
                        {flagsmithCtx.segments.map((s) => (
                          <div key={s.id} className="p-2 rounded bg-white dark:bg-[#202630] border border-[#E1E5EB] dark:border-[#303946] text-2xs">
                            <span className="font-semibold text-[#202630] dark:text-[#F1F3F6]">{s.name}</span>
                            {s.description && (
                              <p className="text-[#626C7A] dark:text-[#A0A8B5] mt-0.5">{s.description}</p>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-2xs text-[#626C7A] dark:text-[#A0A8B5] italic">
                        No segment overrides configured; using default environment flag state.
                      </p>
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>
          ) : (
            <Card className="border-[#E1E5EB] dark:border-[#303946]">
              <CardContent className="py-12">
                <EmptyState
                  icon={<Cpu className="h-8 w-8 text-[#8992A0] dark:text-[#737E8D]" />}
                  title="No Flagsmith Snapshot Linked"
                  description="This rollout was created without an associated Flagsmith configuration snapshot, or the snapshot has not been retrieved yet. Connect your Flagsmith integration in Settings to sync snapshots."
                  action={
                    <Button variant="outline" size="sm" onClick={() => navigate('/app/settings')}>
                      Configure Flagsmith Integration
                    </Button>
                  }
                />
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {/* Action Modals */}
      {resolvingFinding && (
        <ResolveModal
          isOpen={true}
          onClose={() => setResolvingFinding(null)}
          onConfirm={handleConfirmResolve}
          findingTitle={resolvingFinding.title}
        />
      )}

      {dismissingFinding && (
        <DismissModal
          isOpen={true}
          onClose={() => setDismissingFinding(null)}
          onConfirm={handleConfirmDismiss}
          findingTitle={dismissingFinding.title}
        />
      )}

      {assigningFinding && (
        <AssignModal
          isOpen={true}
          onClose={() => setAssigningFinding(null)}
          onConfirm={handleConfirmAssign}
          currentAssigneeId={assigningFinding.currentAssigneeId}
          assignees={assignees}
        />
      )}

      {isCreatingFinding && (
        <CreateInvestigationModal
          isOpen={true}
          onClose={() => setIsCreatingFinding(false)}
          onConfirm={handleConfirmCreateFinding}
          assignees={assignees}
        />
      )}
    </div>
  );
};
