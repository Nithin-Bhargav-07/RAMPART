import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ChevronDown,
  ChevronUp,
  Clock,
  User,
  ExternalLink,
  CheckCircle2,
  MessageSquare,
  Send,
  UserCheck,
  ShieldAlert,
} from 'lucide-react';
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  StatusBadge,
  Badge,
  Button,
  EmptyState,
} from '../ui';
import type {
  AttentionQueueItem,
  AssigneeUser,
} from '../../types/domain';
import {
  ResolveModal,
  DismissModal,
  AssignModal,
} from './InvestigationActionModals';
import * as invApi from '../../api/investigations';

interface AttentionQueueProps {
  items: AttentionQueueItem[];
  isLoading: boolean;
  userRole?: string;
  assignees: AssigneeUser[];
  onRefresh: () => void;
}

export const AttentionQueue: React.FC<AttentionQueueProps> = ({
  items,
  isLoading,
  userRole = 'DEVELOPER',
  assignees,
  onRefresh,
}) => {
  const navigate = useNavigate();
  const [expandedRolloutId, setExpandedRolloutId] = useState<string | null>(null);

  // Note entry state: key is investigationId, value is note draft
  const [noteDrafts, setNoteDrafts] = useState<Record<string, string>>({});
  const [submittingNote, setSubmittingNote] = useState<Record<string, boolean>>({});

  // Modals state
  const [resolvingFinding, setResolvingFinding] = useState<{ id: string; title: string } | null>(null);
  const [dismissingFinding, setDismissingFinding] = useState<{ id: string; title: string } | null>(null);
  const [assigningFinding, setAssigningFinding] = useState<{ id: string; currentAssigneeId?: number | null } | null>(null);

  const isOperatorOrAdmin = userRole === 'ADMIN' || userRole === 'OPERATOR';

  const toggleExpand = (rolloutId: string) => {
    setExpandedRolloutId((prev) => (prev === rolloutId ? null : rolloutId));
  };

  const formatTimeAgo = (timestamp?: string | null): string => {
    if (!timestamp) return 'Never';
    const date = new Date(timestamp);
    if (isNaN(date.getTime())) return '—';
    const now = new Date();
    const diffSec = Math.floor((now.getTime() - date.getTime()) / 1000);
    if (diffSec < 60) return `${Math.max(0, diffSec)}s ago`;
    const diffMin = Math.floor(diffSec / 60);
    if (diffMin < 60) return `${diffMin}m ago`;
    const diffHrs = Math.floor(diffMin / 60);
    if (diffHrs < 24) return `${diffHrs}h ago`;
    return date.toLocaleDateString();
  };

  const formatMetricNumber = (val?: number | null): string => {
    if (val === undefined || val === null) return '—';
    if (typeof val === 'number') {
      return Number.isInteger(val) ? val.toString() : val.toFixed(4);
    }
    return String(val);
  };

  const handleAcknowledge = async (investigationId: string) => {
    try {
      await invApi.updateInvestigation(investigationId, { status: 'ACKNOWLEDGED' });
      onRefresh();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to acknowledge investigation.');
    }
  };

  const handleMarkInvestigating = async (investigationId: string) => {
    try {
      await invApi.updateInvestigation(investigationId, { status: 'INVESTIGATING' });
      onRefresh();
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
    onRefresh();
  };

  const handleConfirmDismiss = async (reason: string) => {
    if (!dismissingFinding) return;
    await invApi.updateInvestigation(dismissingFinding.id, {
      status: 'DISMISSED',
      resolution_reason: reason,
    });
    setDismissingFinding(null);
    onRefresh();
  };

  const handleConfirmAssign = async (assigneeId: number | null) => {
    if (!assigningFinding) return;
    await invApi.updateInvestigation(assigningFinding.id, {
      assignee_id: assigneeId ?? -1,
    });
    setAssigningFinding(null);
    onRefresh();
  };

  const handleAddNote = async (investigationId: string) => {
    const draft = noteDrafts[investigationId]?.trim();
    if (!draft) return;
    setSubmittingNote((prev) => ({ ...prev, [investigationId]: true }));
    try {
      await invApi.addInvestigationNote(investigationId, { content: draft });
      setNoteDrafts((prev) => ({ ...prev, [investigationId]: '' }));
      onRefresh();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to add note.');
    } finally {
      setSubmittingNote((prev) => ({ ...prev, [investigationId]: false }));
    }
  };

  return (
    <Card className="border-stone-200 dark:border-brand-slate-border">
      <CardHeader className="border-b border-stone-200/80 dark:border-brand-slate-border/80">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <CardTitle className="text-base flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-rose-600 dark:text-rose-400" />
                Attention Queue
              </CardTitle>
              {items.length > 0 && (
                <span className="px-2 py-0.5 text-xs font-mono font-semibold rounded-full bg-rose-100 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300 border border-rose-200 dark:border-rose-900/60">
                  {items.length} {items.length === 1 ? 'rollout' : 'rollouts'}
                </span>
              )}
            </div>
            <CardDescription className="mt-0.5">
              Active policy breaches, sustained threshold violations, and unresolved investigation findings requiring operator intervention.
            </CardDescription>
          </div>
        </div>
      </CardHeader>

      <CardContent className="p-0">
        {isLoading ? (
          <div className="p-8 text-center text-xs text-stone-500 animate-pulse">
            Loading operational attention queue...
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            icon={<CheckCircle2 className="h-8 w-8 text-stone-400 dark:text-slate-500" />}
            title="No Items in Attention Queue"
            description="No active policy breaches, critical metric violations, or open operator investigations require intervention."
            className="py-12"
          />
        ) : (
          <div className="divide-y divide-stone-200/80 dark:divide-brand-slate-border/80">
            {items.map((item) => {
              const isExpanded = expandedRolloutId === item.rollout_id;
              const hasCritical = item.highest_severity === 'CRITICAL';
              const m = item.metric_details;

              return (
                <div
                  key={item.rollout_id}
                  className={`transition-colors ${
                    isExpanded
                      ? 'bg-stone-50/50 dark:bg-brand-slate-shell/60'
                      : 'hover:bg-stone-50/30 dark:hover:bg-brand-slate-shell/30'
                  }`}
                >
                  {/* Collapsed Header Bar */}
                  <div
                    onClick={() => toggleExpand(item.rollout_id)}
                    className="p-4 cursor-pointer flex flex-col lg:flex-row lg:items-center justify-between gap-3"
                  >
                    <div className="flex items-start lg:items-center gap-3">
                      <button
                        type="button"
                        className="mt-0.5 lg:mt-0 text-stone-400 hover:text-stone-700 dark:hover:text-stone-200 p-1"
                        aria-label={isExpanded ? 'Collapse row' : 'Expand row'}
                      >
                        {isExpanded ? (
                          <ChevronUp className="h-4 w-4" />
                        ) : (
                          <ChevronDown className="h-4 w-4" />
                        )}
                      </button>

                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono font-semibold text-sm text-stone-900 dark:text-stone-100">
                            {item.feature_name}
                          </span>
                          <span className="text-2xs font-mono text-stone-400 dark:text-stone-500">
                            ({item.rollout_id.slice(0, 8)})
                          </span>
                          <Badge variant="neutral" size="sm">
                            {item.project_name || 'Flagsmith'}
                          </Badge>
                          <Badge variant="outline" size="sm" className="font-mono">
                            {item.environment}
                          </Badge>
                          <StatusBadge
                            status={item.guard_status}
                            size="sm"
                            label={`GUARD: ${item.guard_status}`}
                          />
                          <StatusBadge
                            status={item.investigation_status}
                            size="sm"
                            label={`INV: ${item.investigation_status}`}
                          />
                          <Badge
                            variant={hasCritical ? 'accent' : 'neutral'}
                            size="sm"
                            className={
                              hasCritical
                                ? 'bg-[#FDF1F2] text-[#8B2127] border-[#F4B6BA] dark:bg-[#2D1B1E] dark:text-[#F09B9F] dark:border-[#4F2B30]'
                                : 'bg-[#FCF7ED] text-[#7D5715] border-[#F2D79E] dark:bg-[#2C2417] dark:text-[#E6C078] dark:border-[#4D3E25]'
                            }
                          >
                            {item.highest_severity}
                          </Badge>
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-3 lg:gap-4 pl-7 lg:pl-0 text-xs">
                      {/* Metric info */}
                      {item.main_metric && (
                        <div className="font-mono text-stone-700 dark:text-stone-300">
                          <span className="text-stone-400 dark:text-stone-500 text-2xs mr-1">
                            {item.main_metric}:
                          </span>
                          <span className="font-semibold text-rose-600 dark:text-rose-400">
                            {item.observed_value_formatted}
                          </span>
                        </div>
                      )}

                      {/* Evidence Quality */}
                      <Badge variant="outline" size="sm" className="text-2xs font-mono">
                        Evidence: {item.evidence_quality || 'UNKNOWN'}
                      </Badge>

                      {/* Duration */}
                      {item.duration_sustained_breach && (
                        <div className="flex items-center gap-1 text-2xs font-mono text-amber-600 dark:text-amber-400">
                          <Clock className="h-3 w-3" />
                          {item.duration_sustained_breach}
                        </div>
                      )}

                      {/* Evaluated at */}
                      <div className="text-2xs text-stone-400 font-mono">
                        {formatTimeAgo(item.last_evaluated_at)}
                      </div>

                      {/* Assigned Operator */}
                      <div className="flex items-center gap-1 text-2xs text-stone-500 dark:text-stone-400">
                        <User className="h-3 w-3" />
                        <span>
                          {item.assigned_operator ? `@${item.assigned_operator}` : 'Unassigned'}
                        </span>
                      </div>

                      {/* Details link */}
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={(e) => {
                          e.stopPropagation();
                          navigate(`/app/rollouts/${item.rollout_id}`);
                        }}
                        className="text-xs text-[#477BC4] dark:text-[#83A9E8] hover:text-[#356BAF] dark:hover:text-[#9AB9ED] p-1.5 h-auto"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                      </Button>
                    </div>
                  </div>

                  {/* Expanded Detail Panel */}
                  {isExpanded && (
                    <div className="border-t border-stone-200/80 dark:border-brand-slate-border/80 p-5 space-y-6 bg-white dark:bg-brand-slate-card">
                      {/* Metric Comparison & Observation Section */}
                      <div>
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-stone-500 dark:text-stone-400 mb-3">
                          Telemetry & Threshold Comparison
                        </h4>
                        {m ? (
                          <div className="p-4 rounded-lg border border-stone-200 dark:border-brand-slate-border bg-stone-50/50 dark:bg-brand-slate-shell/40 space-y-3">
                            <div className="flex items-center justify-between">
                              <span className="font-mono font-semibold text-xs text-stone-800 dark:text-stone-200 truncate">
                                {m.metric_name}
                              </span>
                              {m.guard_recommendation && (
                                <Badge
                                  variant={
                                    m.guard_recommendation === 'ROLLBACK'
                                      ? 'outline'
                                      : m.guard_recommendation === 'HOLD'
                                      ? 'neutral'
                                      : 'accent'
                                  }
                                  size="sm"
                                  className="font-mono text-2xs"
                                >
                                  REC: {m.guard_recommendation}
                                </Badge>
                              )}
                            </div>

                            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
                              <div>
                                <span className="text-2xs text-stone-400 block">Observed</span>
                                <span className="font-bold text-rose-600 dark:text-rose-400">
                                  {m.observed_value_formatted}
                                </span>
                              </div>
                              <div>
                                <span className="text-2xs text-stone-400 block">Freshness</span>
                                <span className="text-stone-600 dark:text-stone-300">
                                  {m.evidence_freshness_seconds !== undefined &&
                                  m.evidence_freshness_seconds !== null
                                    ? `${Math.round(m.evidence_freshness_seconds)}s ago`
                                    : '—'}
                                </span>
                              </div>
                              <div>
                                <span className="text-2xs text-stone-400 block">Configured Threshold</span>
                                <span className="text-stone-700 dark:text-stone-300">
                                  {formatMetricNumber(m.configured_threshold)}
                                </span>
                              </div>
                              <div>
                                <span className="text-2xs text-stone-400 block">Evidence Quality</span>
                                <span className="text-stone-700 dark:text-stone-300">
                                  {m.evidence_quality}
                                </span>
                              </div>
                            </div>

                            {/* Comparison block */}
                            <div className="pt-2 border-t border-stone-200/60 dark:border-brand-slate-border/60">
                              {m.has_valid_comparison ? (
                                <div className="grid grid-cols-2 gap-4 text-xs font-mono">
                                  <div>
                                    <span className="text-2xs text-stone-400 block">Control Baseline</span>
                                    <span className="text-stone-700 dark:text-stone-300 font-semibold">
                                      {formatMetricNumber(m.control_value)}
                                      <span className="text-2xs text-stone-400 block font-normal">
                                        (Samples: {m.sample_count_control ?? '—'})
                                      </span>
                                    </span>
                                  </div>
                                  <div>
                                    <span className="text-2xs text-stone-400 block">Canary Treatment</span>
                                    <span className="text-stone-700 dark:text-stone-300 font-semibold">
                                      {formatMetricNumber(m.treatment_value)}
                                      <span className="text-2xs text-stone-400 block font-normal">
                                        (Samples: {m.sample_count_treatment ?? '—'})
                                      </span>
                                    </span>
                                  </div>
                                </div>
                              ) : (
                                <div className="text-2xs text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/40 p-2.5 rounded border border-amber-200 dark:border-amber-900/60">
                                  Relative comparison unavailable (single-variant rollout or missing baseline telemetry). Absolute metrics and threshold breaches are evaluated independently.
                                </div>
                              )}
                            </div>
                          </div>
                        ) : (
                          <div className="text-xs text-stone-500 italic">
                            No granular telemetry details available for this evaluation window.
                          </div>
                        )}
                      </div>

                      {/* Unresolved Findings List */}
                      <div>
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-stone-500 dark:text-stone-400 mb-3">
                          Active Findings & Operator Actions
                        </h4>
                        <div className="space-y-4">
                          {item.investigations && item.investigations.length > 0 ? (
                            item.investigations.map((finding) => (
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
                                            onClick={() => handleAcknowledge(String(finding.id))}
                                          >
                                            Acknowledge
                                          </Button>
                                        )}
                                        {['OPEN', 'ACKNOWLEDGED'].includes(finding.status) && (
                                          <Button
                                            variant="outline"
                                            size="sm"
                                            onClick={() => handleMarkInvestigating(String(finding.id))}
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
                                              id: String(finding.id),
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
                                              id: String(finding.id),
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
                                              id: String(finding.id),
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

                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => navigate(`/app/rollouts/${item.rollout_id}`)}
                                    leftIcon={<ExternalLink className="h-3.5 w-3.5" />}
                                    className="text-xs text-[#477BC4] dark:text-[#83A9E8] hover:text-[#356BAF] dark:hover:text-[#9AB9ED]"
                                  >
                                    Open Rollout Detail
                                  </Button>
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
                                      value={noteDrafts[String(finding.id)] || ''}
                                      onChange={(e) =>
                                        setNoteDrafts((prev) => ({
                                          ...prev,
                                          [String(finding.id)]: e.target.value,
                                        }))
                                      }
                                      onKeyDown={(e) => {
                                        if (e.key === 'Enter' && !e.shiftKey) {
                                          e.preventDefault();
                                          handleAddNote(String(finding.id));
                                        }
                                      }}
                                      className="flex-1 text-xs rounded-md border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-[#477BC4] dark:focus:ring-[#83A9E8]"
                                    />
                                    <Button
                                      variant="primary"
                                      size="sm"
                                      onClick={() => handleAddNote(String(finding.id))}
                                      isLoading={submittingNote[String(finding.id)]}
                                      leftIcon={<Send className="h-3 w-3" />}
                                    >
                                      Post Note
                                    </Button>
                                  </div>
                                </div>
                              </div>
                            ))
                          ) : (
                            <div className="text-xs text-stone-500 italic">
                              No unresolved finding records associated with this rollout.
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </CardContent>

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
    </Card>
  );
};
