import React, { useState, useEffect, useCallback } from 'react';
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
} from '../../types/domain';
import * as rolloutApi from '../../api/rollouts';
import * as invApi from '../../api/investigations';
import {
  ResolveModal,
  DismissModal,
  AssignModal,
} from '../../components/command_center/InvestigationActionModals';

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

  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Investigation action modals state
  const [resolvingFinding, setResolvingFinding] = useState<{ id: string; title: string } | null>(null);
  const [dismissingFinding, setDismissingFinding] = useState<{ id: string; title: string } | null>(null);
  const [assigningFinding, setAssigningFinding] = useState<{ id: string; currentAssigneeId?: number | null } | null>(null);

  // Notes state
  const [noteDrafts, setNoteDrafts] = useState<Record<string, string>>({});
  const [submittingNote, setSubmittingNote] = useState<Record<string, boolean>>({});

  const fetchData = useCallback(async () => {
    if (!rolloutId) return;
    try {
      setError(null);
      const [rData, lData, cData, invData] = await Promise.all([
        rolloutApi.getRollout(rolloutId),
        rolloutApi.getRolloutLifecycle(rolloutId).catch(() => []),
        rolloutApi.getRolloutChronicle(rolloutId).catch(() => []),
        invApi.listRolloutInvestigations(rolloutId).catch(() => []),
      ]);
      setRollout(rData);
      setLifecycleHistory(lData);
      setChronicleEvents(cData);
      setInvestigations(invData);

      // Load eligible assignees if operator/admin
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

  const handleTransition = async (targetState: RolloutLifecycleState) => {
    if (!rolloutId) return;
    const reason = window.prompt(
      `Enter reason for transitioning rollout to ${targetState}:`,
      `Transitioned by ${user?.username || 'operator'}`
    );
    if (reason === null) return; // user cancelled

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

  if (isLoading) {
    return (
      <div className="p-12 text-center text-xs text-stone-500 animate-pulse font-mono">
        Loading rollout details and telemetry state...
      </div>
    );
  }

  if (error || !rollout) {
    return (
      <div className="space-y-4">
        <Button
          variant="outline"
          size="sm"
          onClick={() => navigate('/app')}
          leftIcon={<ArrowLeft className="h-4 w-4" />}
        >
          Back to Command Center
        </Button>
        <EmptyState
          icon={<AlertOctagon className="h-8 w-8 text-rose-500" />}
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

  return (
    <div className="space-y-6">
      {/* Header */}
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
              status={rollout.last_guard_status || 'UNKNOWN'}
              size="sm"
              label={`GUARD: ${rollout.last_guard_status || 'UNKNOWN'}`}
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

            {/* Lifecycle Transitions for Admin / Operator */}
            {isOperatorOrAdmin && !isTerminal && (
              <>
                {normStatus === 'ACTIVE' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleTransition('PAUSED')}
                    leftIcon={<Pause className="h-3.5 w-3.5 text-amber-500" />}
                  >
                    Pause
                  </Button>
                )}
                {normStatus === 'PAUSED' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleTransition('ACTIVE')}
                    leftIcon={<Play className="h-3.5 w-3.5 text-[#477BC4] dark:text-[#83A9E8]" />}
                  >
                    Resume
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
                      Complete
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleTransition('ROLLED_BACK')}
                      className="text-rose-600 dark:text-rose-400 hover:border-rose-300"
                      leftIcon={<RotateCcw className="h-3.5 w-3.5" />}
                    >
                      Roll Back
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleTransition('STOPPED')}
                      className="text-stone-500 hover:text-stone-900"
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
      <div className="flex items-center gap-1 border-b border-stone-200/80 dark:border-brand-slate-border pb-2 overflow-x-auto">
        {[
          { id: 'overview', label: '1. Overview', icon: Layers },
          { id: 'metrics', label: '2. Metric Comparison', icon: Activity },
          { id: 'investigations', label: '3. Investigation & Notes', icon: ShieldAlert },
          { id: 'chronicle', label: '4. Chronicle History', icon: ScrollText },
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

      {/* Tab 1: Overview */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          <Card className="lg:col-span-2 border-stone-200 dark:border-brand-slate-border">
            <CardHeader>
              <CardTitle className="text-sm">Configuration & Allocation Specifications</CardTitle>
              <CardDescription>
                Detailed parameters, variant distributions, and cryptographic fingerprints.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 font-mono text-xs">
                <div className="p-3 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/50 border border-stone-200 dark:border-brand-slate-border">
                  <span className="text-3xs text-stone-400 block uppercase">Rollout Type</span>
                  <span className="font-semibold text-stone-900 dark:text-stone-100 text-sm">
                    {rollout.rollout_type}
                  </span>
                  <span className="text-3xs text-stone-500 block mt-1">
                    {rollout.is_experiment ? 'Experiment enabled' : 'Operational rollout'}
                  </span>
                </div>

                <div className="p-3 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/50 border border-stone-200 dark:border-brand-slate-border">
                  <span className="text-3xs text-stone-400 block uppercase">Config Version</span>
                  <span className="font-semibold text-stone-900 dark:text-stone-100 text-sm">
                    v{rollout.config_version}
                  </span>
                  <span className="text-3xs text-stone-500 block mt-1 truncate" title={rollout.config_fingerprint}>
                    Fingerprint: {rollout.config_fingerprint ? rollout.config_fingerprint.slice(0, 16) + '...' : '—'}
                  </span>
                </div>

                <div className="p-3 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/50 border border-stone-200 dark:border-brand-slate-border">
                  <span className="text-3xs text-stone-400 block uppercase">Control Variant</span>
                  <span className="font-semibold text-stone-900 dark:text-stone-100">
                    {rollout.control_variant || 'None'}
                  </span>
                </div>

                <div className="p-3 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/50 border border-stone-200 dark:border-brand-slate-border">
                  <span className="text-3xs text-stone-400 block uppercase">Treatment Variants</span>
                  <span className="font-semibold text-stone-900 dark:text-stone-100">
                    {rollout.treatment_variants && rollout.treatment_variants.length > 0
                      ? rollout.treatment_variants.join(', ')
                      : 'None'}
                  </span>
                </div>
              </div>

              <div className="p-4 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/50 border border-stone-200 dark:border-brand-slate-border space-y-2">
                <span className="text-xs font-semibold text-stone-800 dark:text-stone-200 block">
                  Safety Engine Verification Status
                </span>
                <div className="grid grid-cols-3 gap-2 font-mono text-2xs">
                  <div>
                    <span className="text-stone-400 block">Gate Status</span>
                    <span className="font-semibold text-stone-700 dark:text-stone-300">
                      {rollout.last_gate_status || 'NOT_EVALUATED'}
                    </span>
                  </div>
                  <div>
                    <span className="text-stone-400 block">Guard Status</span>
                    <span className="font-semibold text-stone-700 dark:text-stone-300">
                      {rollout.last_guard_status || 'PENDING'}
                    </span>
                  </div>
                  <div>
                    <span className="text-stone-400 block">Recommendation</span>
                    <span className="font-semibold text-stone-700 dark:text-stone-300">
                      {rollout.last_guard_recommendation || 'NONE'}
                    </span>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Lifecycle Progression Card */}
          <Card className="border-stone-200 dark:border-brand-slate-border">
            <CardHeader>
              <CardTitle className="text-sm">Lifecycle History</CardTitle>
              <CardDescription>
                Audited state transitions executed on this rollout.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {lifecycleHistory.length === 0 ? (
                <div className="text-2xs text-stone-400 italic">
                  No recorded transitions for this rollout.
                </div>
              ) : (
                <div className="space-y-3">
                  {lifecycleHistory.map((tr) => (
                    <div
                      key={tr.id}
                      className="p-2.5 rounded bg-stone-50 dark:bg-brand-slate-shell/50 border border-stone-200 dark:border-brand-slate-border text-xs"
                    >
                      <div className="flex items-center justify-between text-2xs font-mono text-[#8992A0] dark:text-[#737E8D] mb-1">
                        <span className="font-semibold text-[#477BC4] dark:text-[#83A9E8]">
                          {tr.from_state} → {tr.to_state}
                        </span>
                        <span>{new Date(tr.created_at).toLocaleTimeString()}</span>
                      </div>
                      <p className="text-2xs text-stone-600 dark:text-stone-400">
                        {tr.reason || 'No reason provided'}
                      </p>
                      <span className="text-3xs font-mono text-stone-400 block mt-1">
                        Actor: @{tr.actor_username}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* Tab 2: Metric Comparison */}
      {activeTab === 'metrics' && (
        <Card className="border-stone-200 dark:border-brand-slate-border">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-sm">Guard Sliding Window Telemetry Assessment</CardTitle>
                <CardDescription>
                  Real-time comparison between Control and Treatment metrics queried from Prometheus.
                </CardDescription>
              </div>
              <Badge variant="outline" size="sm" className="font-mono text-xs">
                Quality: {rollout.evidence_quality || 'UNKNOWN'}
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="p-4 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/50 border border-stone-200 dark:border-brand-slate-border">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 font-mono text-xs">
                <div>
                  <span className="text-3xs text-stone-400 block">Current Status</span>
                  <span className="font-bold text-stone-800 dark:text-stone-200 text-sm">
                    {rollout.last_guard_status || 'UNKNOWN'}
                  </span>
                </div>
                <div>
                  <span className="text-3xs text-stone-400 block">Consecutive Breaches</span>
                  <span className="font-bold text-amber-600 dark:text-amber-400 text-sm">
                    {rollout.consecutive_breaches || 0}
                  </span>
                </div>
                <div>
                  <span className="text-3xs text-[#8992A0] dark:text-[#737E8D] block">Recommendation</span>
                  <span className="font-bold text-[#477BC4] dark:text-[#83A9E8] text-sm">
                    {rollout.last_guard_recommendation || 'NONE'}
                  </span>
                </div>
                <div>
                  <span className="text-3xs text-stone-400 block">Last Evaluation</span>
                  <span className="text-stone-700 dark:text-stone-300">
                    {rollout.last_evaluated_at ? new Date(rollout.last_evaluated_at).toLocaleTimeString() : 'Never'}
                  </span>
                </div>
              </div>
            </div>

            <div className="p-6 text-center text-xs text-stone-500 bg-stone-50/50 dark:bg-brand-slate-shell/30 rounded-lg border border-stone-200/80 dark:border-brand-slate-border/80">
              <Activity className="h-6 w-6 text-brand-blue mx-auto mb-2" />
              <p className="font-medium text-stone-700 dark:text-stone-300">
                Live Sliding Window Monitoring
              </p>
              <p className="text-2xs text-stone-400 mt-1 max-w-md mx-auto">
                Guard evaluates Prometheus metrics over configured 5-minute sliding windows with hysteresis dampening to prevent flapping before triggering rollback recommendations.
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Tab 3: Investigations & Notes */}
      {activeTab === 'investigations' && (
        <Card className="border-stone-200 dark:border-brand-slate-border">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-sm">Persistent Investigations & Findings</CardTitle>
                <CardDescription>
                  Unresolved alerts and collaborative operator notes linked to this rollout.
                </CardDescription>
              </div>
              <Badge variant="accent" size="sm" className="font-mono text-2xs">
                {investigations.length} Findings
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {investigations.length === 0 ? (
              <EmptyState
                icon={<ShieldAlert className="h-8 w-8 text-[#8992A0] dark:text-[#737E8D]" />}
                title="No Investigations Recorded"
                description="No policy breaches or manual investigations have been opened for this rollout."
                className="py-10"
              />
            ) : (
              <div className="space-y-4">
                {investigations.map((finding) => (
                  <div
                    key={finding.id}
                    className="p-4 rounded-lg border border-stone-200 dark:border-brand-slate-border bg-stone-50/40 dark:bg-brand-slate-shell/30 space-y-3"
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-semibold text-stone-900 dark:text-stone-100">
                            {finding.title}
                          </span>
                          <span className="text-2xs font-mono px-1.5 py-0.5 rounded bg-stone-200 dark:bg-slate-700 text-stone-700 dark:text-stone-300">
                            {finding.finding_key}
                          </span>
                        </div>
                        {finding.description && (
                          <p className="text-xs text-stone-600 dark:text-stone-400 mt-1">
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

                    <div className="flex flex-wrap items-center gap-3 text-2xs text-stone-500 font-mono">
                      <span>First seen: {new Date(finding.first_seen_at).toLocaleTimeString()}</span>
                      <span>·</span>
                      <span>Occurrences: {finding.occurrence_count}</span>
                      <span>·</span>
                      <span>
                        Owner:{' '}
                        <strong className="text-stone-700 dark:text-stone-300">
                          {finding.assignee_username ? `@${finding.assignee_username}` : 'Unassigned'}
                        </strong>
                      </span>
                    </div>

                    {/* Operator Action Buttons */}
                    <div className="pt-2 border-t border-stone-200/80 dark:border-brand-slate-border/80 flex flex-wrap items-center justify-between gap-2">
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
                              className="text-stone-500 hover:text-rose-600"
                            >
                              Dismiss
                            </Button>
                          </>
                        ) : (
                          <span className="text-2xs text-stone-500 italic">
                            Read-only mode. Operator or Admin role required to transition investigation status.
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Investigation Notes Thread */}
                    <div className="mt-3 pt-3 border-t border-stone-200/60 dark:border-brand-slate-border/60 space-y-2">
                      <div className="flex items-center gap-1.5 text-xs font-semibold text-stone-700 dark:text-stone-300">
                        <MessageSquare className="h-3.5 w-3.5" />
                        <span>Operator Notes</span>
                        {finding.notes && finding.notes.length > 0 && (
                          <span className="text-2xs text-stone-400">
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
                              className="p-2.5 rounded bg-white dark:bg-brand-slate-card border border-stone-200 dark:border-brand-slate-border text-xs"
                            >
                              <div className="flex items-center justify-between text-2xs text-stone-500 font-mono mb-1">
                                <span className="font-semibold text-stone-700 dark:text-stone-300">
                                  @{note.author_username} ({note.author_role})
                                </span>
                                <span>{new Date(note.created_at).toLocaleString()}</span>
                              </div>
                              <p className="text-stone-800 dark:text-stone-200 whitespace-pre-wrap">
                                {note.content}
                              </p>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="text-2xs text-stone-400 italic">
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

      {/* Tab 4: Chronicle History */}
      {activeTab === 'chronicle' && (
        <Card className="border-stone-200 dark:border-brand-slate-border">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-sm">Cryptographic Chronicle Audit Timeline</CardTitle>
                <CardDescription>
                  Append-only immutable record linked via SHA-256 cryptographic hashes.
                </CardDescription>
              </div>
              <Badge variant="accent" size="sm" className="font-mono text-2xs">
                {chronicleEvents.length} Events
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="p-0">
            {chronicleEvents.length === 0 ? (
              <EmptyState
                icon={<ScrollText className="h-8 w-8 text-stone-400" />}
                title="No Chronicle Events"
                description="No audit events have been cryptographically linked to this rollout ID."
                className="py-10"
              />
            ) : (
              <div className="divide-y divide-stone-200 dark:divide-brand-slate-border">
                {chronicleEvents.map((ev) => (
                  <div key={ev.event_id} className="p-4 space-y-2 text-xs">
                    <div className="flex items-center justify-between flex-wrap gap-2">
                      <div className="flex items-center gap-2">
                        <Badge variant="neutral" size="sm" className="font-mono text-2xs uppercase">
                          {ev.source_component}
                        </Badge>
                        <span className="font-mono font-semibold text-stone-800 dark:text-stone-200">
                          {ev.event_type}
                        </span>
                      </div>
                      <span className="text-2xs font-mono text-stone-400">
                        {new Date(ev.event_timestamp).toLocaleString()}
                      </span>
                    </div>

                    <div className="font-mono text-3xs text-stone-500 dark:text-stone-400 flex items-center gap-2 truncate">
                      <span>Hash: {ev.event_hash}</span>
                      <span>·</span>
                      <span>Kind: {ev.evidence_kind}</span>
                    </div>

                    {ev.payload && Object.keys(ev.payload).length > 0 && (
                      <details className="mt-1">
                        <summary className="text-3xs text-[#477BC4] dark:text-[#83A9E8] cursor-pointer font-mono hover:underline">
                          Inspect Event Payload
                        </summary>
                        <pre className="mt-1 p-2 rounded bg-stone-100 dark:bg-brand-slate-shell font-mono text-3xs text-stone-700 dark:text-stone-300 overflow-x-auto max-h-40">
                          {JSON.stringify(ev.payload, null, 2)}
                        </pre>
                      </details>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Tab 5: Flagsmith Context */}
      {activeTab === 'flagsmith' && (
        <Card className="border-stone-200 dark:border-brand-slate-border">
          <CardHeader>
            <CardTitle className="text-sm">Upstream Flagsmith Context (Read-Only)</CardTitle>
            <CardDescription>
              Snapshot details and configuration state synchronized from the Flagsmith Management API.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="p-3.5 rounded-lg bg-blue-50/50 dark:bg-blue-950/20 border border-blue-200/60 dark:border-blue-900/40 text-xs text-stone-700 dark:text-stone-300 space-y-1">
              <span className="font-semibold text-brand-blue flex items-center gap-1.5">
                <Cpu className="h-4 w-4" /> Architectural Boundary Notice
              </span>
              <p className="text-2xs">
                RAMPART operates strictly read-only against the Flagsmith Management API. RAMPART evaluates risks, gates safety checks, and manages internal operational lifecycle states, but does not overwrite, mutate, or mutate remote feature flags without operator authorization.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 font-mono text-xs">
              <div className="p-3 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/50 border border-stone-200 dark:border-brand-slate-border">
                <span className="text-3xs text-stone-400 block uppercase">Snapshot ID</span>
                <span className="font-semibold text-stone-900 dark:text-stone-100">
                  {rollout.snapshot_id || 'Embedded / Unlinked'}
                </span>
              </div>
              <div className="p-3 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/50 border border-stone-200 dark:border-brand-slate-border">
                <span className="text-3xs text-stone-400 block uppercase">Project / Environment</span>
                <span className="font-semibold text-stone-900 dark:text-stone-100">
                  {rollout.project_name || 'Flagsmith'} / {rollout.environment}
                </span>
              </div>
            </div>
          </CardContent>
        </Card>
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
    </div>
  );
};
