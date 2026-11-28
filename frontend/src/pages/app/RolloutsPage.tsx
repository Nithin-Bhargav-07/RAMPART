import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  ChevronRight,
  GitBranch,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import {
  Badge,
  Button,
  Card,
  CardContent,
  EmptyState,
  ErrorBanner,
  Input,
  LoadingState,
  Modal,
  PageHeader,
  Select,
  StatusBadge,
} from '../../components/ui';
import { ProvenanceBadge } from '../../components/safety/ProvenanceBadge';
import { useAuth } from '../../context/AuthContext';
import * as rolloutApi from '../../api/rollouts';
import * as flagsmithApi from '../../api/flagsmith';
import type {
  CreateRolloutRequest,
  FlagsmithIntegrationStatus,
  FlagsmithSnapshotSummary,
  RolloutSummary,
} from '../../types/domain';
import {
  classifyApiError,
  formatTimestamp,
  type ClassifiedApiError,
} from '../../utils/safetyUtils';
import { formatAllocation } from '../../utils/commandCenterUtils';
import { filterSnapshotsForTarget, getSnapshotTarget } from '../../utils/flagsmithHelpers';
import { filterRollouts, type LifecycleFilterTab } from '../../utils/rolloutUtils';

const TAB_DEFINITIONS: { id: LifecycleFilterTab; label: string }[] = [
  { id: 'all', label: 'All Rollouts' },
  { id: 'evaluating', label: 'Draft & Gate Evaluated' },
  { id: 'active', label: 'Active & Paused' },
  { id: 'completed', label: 'Completed' },
  { id: 'terminated', label: 'Stopped & Rolled Back' },
];

export const RolloutsPage: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const isOperatorOrAdmin = user?.role === 'ADMIN' || user?.role === 'OPERATOR';

  // State
  const [rollouts, setRollouts] = useState<RolloutSummary[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<ClassifiedApiError | null>(null);

  const [activeTab, setActiveTab] = useState<LifecycleFilterTab>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedEnv, setSelectedEnv] = useState<string>('all');
  const [selectedProvenance, setSelectedProvenance] = useState<string>('all');

  // Create Modal State
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [snapshots, setSnapshots] = useState<FlagsmithSnapshotSummary[]>([]);
  const [snapshotsLoading, setSnapshotsLoading] = useState(false);
  const [snapshotsError, setSnapshotsError] = useState<string | null>(null);
  const [targetStatus, setTargetStatus] = useState<FlagsmithIntegrationStatus | null>(null);
  const [snapshotTargetNote, setSnapshotTargetNote] = useState<string | null>(null);

  const [selectedSnapshotId, setSelectedSnapshotId] = useState('');
  const [selectedFeatureName, setSelectedFeatureName] = useState('');
  const [customFeatureName, setCustomFeatureName] = useState('');
  const [canaryPercentage, setCanaryPercentage] = useState('5');
  const [minTraffic, setMinTraffic] = useState('100');
  const [isCreating, setIsCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  // Load rollouts
  const fetchRollouts = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await rolloutApi.listRollouts();
      setRollouts(data);
    } catch (err) {
      setError(classifyApiError(err));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchRollouts();
  }, [fetchRollouts]);

  // Load snapshots when modal opens
  const openCreateModal = useCallback(async () => {
    setIsCreateModalOpen(true);
    setSnapshotsLoading(true);
    setSnapshotsError(null);
    setCreateError(null);
    setSnapshotTargetNote(null);
    setSelectedSnapshotId('');
    setSelectedFeatureName('');

    // Resolve the saved Flagsmith target first: a snapshot captured from another
    // project or environment must never be preselected for a new rollout.
    setTargetStatus(null);
    let status: FlagsmithIntegrationStatus | null = null;
    try {
      status = await flagsmithApi.getFlagsmithStatus();
      setTargetStatus(status);
    } catch {
      status = null;
    }

    try {
      // Fetch available trusted snapshots
      let candidates = await flagsmithApi.listFlagsmithSnapshots({ trusted_only: true, limit: 20 });
      if (candidates.length === 0) {
        // Fallback: check latest snapshot
        try {
          const latest = await flagsmithApi.getLatestFlagsmithSnapshot();
          candidates = latest && latest.is_trusted ? [latest] : [];
        } catch {
          // No latest snapshot
        }
      }

      const aligned = filterSnapshotsForTarget(candidates, status);
      const ignored = candidates.length - aligned.length;
      if (ignored > 0) {
        const target = getSnapshotTarget(status);
        setSnapshotTargetNote(
          target.label
            ? `Ignored ${ignored} stored snapshot${ignored === 1 ? '' : 's'} captured from a different project or environment than the saved target (${target.label}). Refresh the snapshot to capture the current target.`
            : `Ignored ${ignored} stored snapshot${ignored === 1 ? '' : 's'} captured from a different project or environment than the saved target.`
        );
      }

      setSnapshots(aligned);
      if (aligned.length > 0) {
        setSelectedSnapshotId(aligned[0].snapshot_id);
        const fNames = aligned[0].feature_names || [];
        setSelectedFeatureName(fNames.length > 0 ? fNames[0] : '');
      }
    } catch (err) {
      const classified = classifyApiError(err);
      setSnapshotsError(classified.message);
    } finally {
      setSnapshotsLoading(false);
    }
  }, []);

  // Currently selected snapshot model
  const selectedSnapshot = useMemo(() => {
    return snapshots.find((s) => s.snapshot_id === selectedSnapshotId);
  }, [snapshots, selectedSnapshotId]);

  const isSyntheticSnapshot = selectedSnapshot?.provenance !== 'FLAGSMITH_LIVE';
  const isProductionOrStaging = useMemo(() => {
    if (!selectedSnapshot?.environment_name) return false;
    const env = selectedSnapshot.environment_name.trim().toLowerCase();
    return ['production', 'prod', 'live', 'staging', 'stage', 'preprod', 'pre-prod', 'uat'].includes(env);
  }, [selectedSnapshot]);
  const isBlockedByPolicy = isSyntheticSnapshot && isProductionOrStaging;

  const snapshotTarget = useMemo(() => getSnapshotTarget(targetStatus), [targetStatus]);

  // When snapshot selection changes, update feature options
  const handleSnapshotChange = (snapId: string) => {
    setSelectedSnapshotId(snapId);
    const snap = snapshots.find((s) => s.snapshot_id === snapId);
    const fNames = snap?.feature_names || [];
    if (fNames.length > 0) {
      setSelectedFeatureName(fNames[0]);
    } else {
      setSelectedFeatureName('');
    }
  };

  // Unique environments in current rollouts
  const environments = useMemo(() => {
    const set = new Set<string>();
    rollouts.forEach((r) => {
      if (r.environment) set.add(r.environment);
    });
    return Array.from(set).sort();
  }, [rollouts]);

  // Filtered rollouts
  const filteredRollouts = useMemo(() => {
    const base = filterRollouts(rollouts, activeTab, searchQuery, selectedEnv);
    if (selectedProvenance === 'all') return base;
    return base.filter((r) => (r.provenance_classification || 'UNVERIFIED').toUpperCase() === selectedProvenance);
  }, [rollouts, activeTab, searchQuery, selectedEnv, selectedProvenance]);

  // Handle Create Rollout Submission
  const handleCreateRollout = async (e?: React.FormEvent | React.MouseEvent) => {
    if (e && 'preventDefault' in e) e.preventDefault();
    setCreateError(null);

    const featureToUse =
      selectedFeatureName === '__custom__'
        ? customFeatureName.trim()
        : selectedFeatureName || customFeatureName.trim();

    if (!selectedSnapshotId) {
      setCreateError('A trusted configuration snapshot is required.');
      return;
    }

    if (isBlockedByPolicy) {
      setCreateError(
        `Production and staging rollouts require live Flagsmith provenance. Snapshot '${selectedSnapshot?.snapshot_id}' is a synthetic fixture.`
      );
      return;
    }

    if (!featureToUse) {
      setCreateError('Feature name is required.');
      return;
    }

    const canaryPctNum = parseFloat(canaryPercentage);
    if (Number.isNaN(canaryPctNum) || canaryPctNum < 0 || canaryPctNum > 100) {
      setCreateError('Canary percentage must be between 0 and 100.');
      return;
    }

    const minTrafficNum = parseInt(minTraffic, 10);
    if (Number.isNaN(minTrafficNum) || minTrafficNum < 1) {
      setCreateError('Minimum traffic per window must be at least 1.');
      return;
    }

    setIsCreating(true);
    try {
      const payload: CreateRolloutRequest = {
        snapshot_id: selectedSnapshotId,
        feature_name: featureToUse,
        canary_percentage: canaryPctNum,
        minimum_traffic_per_window: minTrafficNum,
      };

      const created = await rolloutApi.createRollout(payload);
      setIsCreateModalOpen(false);
      navigate(`/app/rollouts/${encodeURIComponent(created.rollout_id)}`);
    } catch (err) {
      const classified = classifyApiError(err);
      setCreateError(classified.message);
    } finally {
      setIsCreating(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Rollouts"
        description="Progressive feature rollouts, canary percentage allocations, and active telemetry monitoring."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Rollouts' }]}
        badge={<Badge variant="blue">OPERATIONAL</Badge>}
        actions={
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
              onClick={fetchRollouts}
              isLoading={isLoading}
            >
              Refresh
            </Button>
            <Button
              type="button"
              data-testid="open-create-rollout-modal-btn"
              variant="primary"
              size="sm"
              leftIcon={<Plus className="h-3.5 w-3.5" />}
              onClick={openCreateModal}
              disabled={!isOperatorOrAdmin}
              title={
                isOperatorOrAdmin
                  ? 'Create a new operational rollout'
                  : 'Operator or Administrator role required to create rollouts'
              }
            >
              Create Rollout
            </Button>
          </div>
        }
      />

      {!isOperatorOrAdmin && (
        <div className="rounded-lg border border-[#E1E5EB] dark:border-[#2B3241] bg-[#F9FAFB] dark:bg-[#12151D]/50 p-3 text-xs text-[#626C7A] dark:text-[#A1A5B5]">
          You are signed in as <span className="font-mono font-semibold">{user?.role || 'DEVELOPER'}</span>.
          Rollout creation and lifecycle transitions are restricted to ADMIN and OPERATOR roles.
        </div>
      )}

      {error && (
        <ErrorBanner
          title="Failed to load rollouts"
          message={error.message}
          onDismiss={() => setError(null)}
        />
      )}

      {/* Filter Tabs & Search Controls */}
      <div className="flex flex-col gap-3">
        <div className="flex items-center justify-between border-b border-[#E1E5EB] dark:border-[#2B3241] pb-2 overflow-x-auto">
          <div className="flex items-center gap-1.5 min-w-max">
            {TAB_DEFINITIONS.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                  activeTab === tab.id
                    ? 'bg-[#1F1F1F] text-white dark:bg-[#202635] dark:text-[#ECECF4] font-semibold shadow-2xs'
                    : 'text-[#777777] dark:text-[#A1A5B5] hover:text-[#1F1F1F] dark:hover:text-[#ECECF4] hover:bg-[#F4F4F4] dark:hover:bg-[#202635]'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
          {/* Search bar */}
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-[#8992A0] dark:text-[#777F90]" />
            <input
              type="text"
              placeholder="Search by feature name, rollout ID, or project..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-8 pr-3 py-1.5 text-xs rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] placeholder:text-[#999999] dark:placeholder:text-[#777F90] focus:outline-none focus:ring-1 focus:ring-[#1F1F1F] dark:focus:ring-white font-sans"
            />
          </div>

              {environments.length > 0 && (
                <div className="flex items-center gap-2 text-xs">
                  <span className="text-2xs font-semibold uppercase text-[#777777] dark:text-[#777F90]">
                    Environment:
                  </span>
                  <select
                    value={selectedEnv}
                    onChange={(e) => setSelectedEnv(e.target.value)}
                    className="text-xs rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] px-2.5 py-1 font-mono focus:outline-none focus:ring-1 focus:ring-[#1F1F1F] dark:focus:ring-white"
                  >
                    <option value="all">All Environments</option>
                    {environments.map((env) => (
                      <option key={env} value={env}>
                        {env}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              {/* Provenance filter */}
              <div className="flex items-center gap-2 text-xs">
                <span className="text-2xs font-semibold uppercase text-[#777777] dark:text-[#777F90]">
                  Provenance:
                </span>
                <select
                  value={selectedProvenance}
                  onChange={(e) => setSelectedProvenance(e.target.value)}
                  className="text-xs rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] px-2.5 py-1 font-mono focus:outline-none focus:ring-1 focus:ring-[#1F1F1F] dark:focus:ring-white"
                >
                  <option value="all">All Provenance</option>
                  <option value="LIVE">LIVE (Operational)</option>
                  <option value="DEMO">DEMO (Synthetic)</option>
                  <option value="HISTORICAL_TEST">HISTORICAL TEST</option>
                  <option value="UNVERIFIED">UNVERIFIED</option>
                </select>
              </div>
        </div>
      </div>

      {/* Rollouts Table / View */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="p-12">
              <LoadingState message="Loading operational rollouts..." />
            </div>
          ) : filteredRollouts.length === 0 ? (
            <EmptyState
              icon={<GitBranch className="h-8 w-8 text-[#8992A0] dark:text-[#777F90]" />}
              title={rollouts.length === 0 ? 'No Rollouts Found' : 'No Rollouts Match Filters'}
              description={
                rollouts.length === 0
                  ? 'No operational rollouts have been created yet. Ensure Flagsmith is configured with a complete snapshot, then create your first rollout.'
                  : 'No rollouts matched your active status or search filters.'
              }
              action={
                rollouts.length === 0 ? (
                  <div className="flex flex-wrap gap-2.5 justify-center">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => navigate('/app/settings')}
                    >
                      Flagsmith Settings
                    </Button>
                    {isOperatorOrAdmin && (
                      <Button
                        variant="primary"
                        size="sm"
                        leftIcon={<Plus className="h-3.5 w-3.5" />}
                        onClick={openCreateModal}
                      >
                        Create Rollout
                      </Button>
                    )}
                  </div>
                ) : (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      setSearchQuery('');
                      setSelectedEnv('all');
                      setActiveTab('all');
                    }}
                  >
                    Reset Filters
                  </Button>
                )
              }
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs font-sans">
                <thead className="bg-[#F9FAFB] dark:bg-[#202635] border-b border-[#E1E5EB] dark:border-[#2B3241] text-[#626C7A] dark:text-[#A1A5B5] text-3xs uppercase tracking-wider font-mono">
                  <tr>
                    <th className="px-4 py-3">Feature & Lifecycle</th>
                    <th className="px-4 py-3">Provenance</th>
                    <th className="px-4 py-3">Environment</th>
                    <th className="px-4 py-3">Allocation</th>
                    <th className="px-4 py-3">Gate Status</th>
                    <th className="px-4 py-3">Guard Recommendation</th>
                    <th className="px-4 py-3">Last Evaluated</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E1E5EB] dark:divide-[#2B3241] bg-white dark:bg-[#191E29]">
                  {filteredRollouts.map((r) => {
                    const alloc = formatAllocation(r.rollout_type, r.control_variant, r.treatment_variants);
                    return (
                      <tr
                        key={r.rollout_id}
                        onClick={() => navigate(`/app/rollouts/${encodeURIComponent(r.rollout_id)}`)}
                        className="cursor-pointer hover:bg-[#F4F5F7] dark:hover:bg-[#202635]/50 transition-colors"
                      >
                        {/* Feature & Lifecycle State */}
                        <td className="px-4 py-3">
                          <div className="space-y-0.5">
                            <div className="flex items-center gap-2">
                              <span className="font-semibold text-[#202630] dark:text-[#ECECF4]">
                                {r.feature_name}
                              </span>
                              <span className="text-3xs font-mono text-[#8992A0] dark:text-[#777F90]">
                                v{r.config_version || '1'}
                              </span>
                            </div>
                            <div className="flex items-center gap-1.5 text-2xs">
                              <StatusBadge status={r.status} size="sm" />
                              <span className="font-mono text-3xs text-[#8992A0] dark:text-[#777F90]">
                                {r.rollout_id}
                              </span>
                            </div>
                          </div>
                        </td>

                        {/* Provenance */}
                        <td className="px-4 py-3">
                          <div className="space-y-0.5">
                            <ProvenanceBadge provenance={r.provenance_classification} size="sm" />
                            {r.is_synthetic && (
                              <span className="block text-3xs font-mono text-[#7B5B28] dark:text-[#E6B45C]">
                                Simulated Fixture
                              </span>
                            )}
                          </div>
                        </td>

                        {/* Environment */}
                        <td className="px-4 py-3">
                          <div className="space-y-0.5">
                            <Badge variant="outline" size="sm" className="font-mono text-3xs">
                              {r.environment}
                            </Badge>
                            {r.project_name && (
                              <span className="block text-3xs text-[#626C7A] dark:text-[#A1A5B5]">
                                {r.project_name}
                              </span>
                            )}
                          </div>
                        </td>

                        {/* Allocation */}
                        <td className="px-4 py-3">
                          <div className="text-2xs">
                            <span className="font-medium text-[#202630] dark:text-[#ECECF4] block">
                              {alloc.label}
                            </span>
                            {alloc.sub && (
                              <span className="text-3xs text-[#626C7A] dark:text-[#A1A5B5] font-mono block">
                                {alloc.sub}
                              </span>
                            )}
                          </div>
                        </td>

                        {/* Gate Status */}
                        <td className="px-4 py-3">
                          {r.last_gate_status ? (
                            <StatusBadge status={r.last_gate_status} size="sm" />
                          ) : (
                            <span className="text-2xs text-[#8992A0] dark:text-[#777F90] italic">
                              Not evaluated
                            </span>
                          )}
                        </td>

                        {/* Guard Recommendation */}
                        <td className="px-4 py-3">
                          {r.last_guard_recommendation ? (
                            <StatusBadge
                              status={r.last_guard_recommendation}
                              size="sm"
                              label={`REC: ${r.last_guard_recommendation.replace(/_/g, ' ')}`}
                            />
                          ) : (
                            <span className="text-2xs text-[#8992A0] dark:text-[#777F90] italic">
                              —
                            </span>
                          )}
                        </td>

                        {/* Last Evaluated */}
                        <td className="px-4 py-3 font-mono text-2xs text-[#626C7A] dark:text-[#A1A5B5]">
                          {formatTimestamp(r.last_evaluated_at)}
                        </td>

                        {/* Actions */}
                        <td className="px-4 py-3 text-right">
                          <span className="inline-flex items-center text-xs font-medium text-[#1F1F1F] dark:text-white hover:underline">
                            Details <ChevronRight className="h-3 w-3 ml-0.5" />
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Real Create Rollout Modal */}
      <Modal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        title="Create Operational Rollout"
        description="Initialize a progressive rollout from a trusted Flagsmith configuration snapshot."
      >
        <form data-testid="create-rollout-form" onSubmit={handleCreateRollout} className="space-y-4 pt-2">
          {createError && (
            <ErrorBanner
              title="Failed to create rollout"
              message={createError}
              onDismiss={() => setCreateError(null)}
            />
          )}

          {snapshotsError && (
            <ErrorBanner
              title="Snapshot Retrieval Issue"
              message={snapshotsError}
              onDismiss={() => setSnapshotsError(null)}
            />
          )}

          {snapshotsLoading ? (
            <LoadingState message="Checking available Flagsmith snapshots..." />
          ) : snapshots.length === 0 ? (
            <div className="rounded-lg border border-[#F2D79E] dark:border-[#4D3E25] bg-[#FCF7ED] dark:bg-[#2C2417] p-4 space-y-3">
              <div className="flex items-start gap-2">
                <ShieldAlert className="h-5 w-5 text-[#D6A34D] shrink-0 mt-0.5" />
                <div className="space-y-1">
                  <p className="text-xs font-semibold text-[#7D5715] dark:text-[#E6C078]">
                    {snapshotTargetNote ? 'No Snapshot For The Current Target' : 'No Trusted Snapshots Found'}
                  </p>
                  <p className="text-2xs text-[#7D5715] dark:text-[#E6C078]">
                    {snapshotTargetNote ??
                      'RAMPART requires a complete, verified Flagsmith configuration snapshot before a rollout can be instantiated. Connect to Flagsmith and retrieve a snapshot first.'}
                  </p>
                  {snapshotTarget && snapshotTarget.label && (
                    <p className="text-2xs font-mono text-[#7D5715] dark:text-[#E6C078]">
                      Saved target: {snapshotTarget.label}
                    </p>
                  )}
                </div>
              </div>
              <div className="flex justify-end pt-1">
                <Button
                  type="button"
                  variant="primary"
                  size="sm"
                  onClick={() => {
                    setIsCreateModalOpen(false);
                    navigate('/app/settings');
                  }}
                >
                  Configure Flagsmith in Settings
                </Button>
              </div>
            </div>
          ) : (
            <>
              {/* Advisory-only notification banner */}
              <div className="rounded-lg border border-[#E1E5EB] dark:border-[#2B3241] bg-[#F9FAFB] dark:bg-[#12151D]/50 p-3 text-2xs text-[#626C7A] dark:text-[#A1A5B5] space-y-1">
                <p className="font-semibold text-[#202630] dark:text-[#ECECF4] flex items-center gap-1.5">
                  <ShieldCheck className="h-3.5 w-3.5 text-[#1F1F1F] dark:text-[#ECECF4]" />
                  Advisory-Only Safety Model
                </p>
                <p>
                  RAMPART monitors telemetry, calculates risk recommendations, and preserves audit
                  history. Creating a rollout here records operational evidence in Chronicle; it does
                  not mutate Flagsmith configurations or modify production traffic.
                </p>
              </div>

              {snapshotTargetNote && (
                <div className="rounded-lg border border-[#F2D79E] dark:border-[#4D3E25] bg-[#FCF7ED] dark:bg-[#2C2417] p-3 text-2xs text-[#7D5715] dark:text-[#E6C078] flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-[#B45309] dark:text-[#FBBF24] mt-0.5" />
                  <div className="space-y-1">
                    <p className="font-semibold text-xs">Snapshots Filtered To Saved Target</p>
                    <p>{snapshotTargetNote}</p>
                  </div>
                </div>
              )}

              {/* Policy Warning or Dev Notice */}
              {isBlockedByPolicy && (
                <div className="rounded-lg border border-[#F2D79E] dark:border-[#4D3E25] bg-[#FCF7ED] dark:bg-[#2C2417] p-3 text-2xs text-[#7D5715] dark:text-[#E6C078] flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-[#B45309] dark:text-[#FBBF24] mt-0.5" />
                  <div className="space-y-1">
                    <p className="font-semibold text-xs">
                      Live Flagsmith Provenance Required
                    </p>
                    <p>
                      Snapshot <strong>{selectedSnapshot?.snapshot_id}</strong> is a synthetic test fixture for environment <strong>{selectedSnapshot?.environment_name}</strong>. Production and staging rollouts strictly require live Flagsmith synchronization.
                    </p>
                  </div>
                </div>
              )}

              {isSyntheticSnapshot && !isProductionOrStaging && (
                <div className="rounded-lg border border-[#E1E5EB] dark:border-[#2B3241] bg-[#F9FAFB] dark:bg-[#12151D] p-2.5 text-3xs text-[#626C7A] dark:text-[#A1A5B5] flex items-center gap-1.5">
                  <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-bold bg-[#FFF8E6] text-[#8C6D1F] border border-[#FFE699] dark:bg-[#2A2416] dark:text-[#E5C365] dark:border-[#4D3F1E]">
                    SYNTHETIC FIXTURE
                  </span>
                  <span>
                    Allowed for non-production environment ({selectedSnapshot?.environment_name}). Logged as simulated evidence in Chronicle.
                  </span>
                </div>
              )}

              {/* Snapshot Selection */}
              <div>
                <label className="block text-xs font-medium text-[#202630] dark:text-[#ECECF4] mb-1">
                  Configuration Snapshot
                </label>
                {snapshots.length === 1 ? (
                  <div className="p-2.5 rounded-lg border border-[#E1E5EB] dark:border-[#2B3241] bg-[#F9FAFB] dark:bg-[#12151D]/50 text-2xs space-y-1">
                    <div className="flex items-center justify-between font-mono">
                      <span className="font-semibold text-[#202630] dark:text-[#ECECF4]">
                        {snapshots[0].snapshot_id}
                      </span>
                      <div className="flex items-center gap-1.5">
                        <span
                          className={`px-2 py-0.5 rounded-full border text-3xs font-bold ${
                            snapshots[0].provenance === 'FLAGSMITH_LIVE'
                              ? 'bg-[#EBF6F1] text-[#245942] border-[#B6DEC9] dark:bg-[#1B2B23] dark:text-[#7BCBB0] dark:border-[#2D4A3B]'
                              : 'bg-[#FFF8E6] text-[#8C6D1F] border-[#FFE699] dark:bg-[#2A2416] dark:text-[#E5C365] dark:border-[#4D3F1E]'
                          }`}
                        >
                          {snapshots[0].provenance === 'FLAGSMITH_LIVE' ? 'LIVE' : 'SYNTHETIC'}
                        </span>
                        <Badge variant="blue" size="sm">
                          {snapshots[0].completeness || 'COMPLETE'}
                        </Badge>
                      </div>
                    </div>
                    <p className="text-[#626C7A] dark:text-[#A1A5B5] font-mono">
                      Env: {snapshots[0].environment_name} · Project: {snapshots[0].project_name} ·
                      Fingerprint: {snapshots[0].fingerprint.slice(0, 12)}…
                    </p>
                  </div>
                ) : (
                  <Select
                    value={selectedSnapshotId}
                    onChange={(e) => handleSnapshotChange(e.target.value)}
                    helperText="Select a verified Flagsmith snapshot to derive rollout targeting rules."
                  >
                    {snapshots.map((snap) => (
                      <option key={snap.snapshot_id} value={snap.snapshot_id}>
                        {snap.snapshot_id} · {snap.environment_name} ({snap.project_name}) ·{' '}
                        {snap.provenance === 'FLAGSMITH_LIVE' ? 'LIVE' : 'SYNTHETIC'} ·{' '}
                        {snap.fingerprint.slice(0, 8)}
                      </option>
                    ))}
                  </Select>
                )}
              </div>

              {/* Feature Name Selector (derived from snapshot feature_names) */}
              <div>
                <label className="block text-xs font-medium text-[#202630] dark:text-[#ECECF4] mb-1">
                  Feature Flag
                </label>
                {selectedSnapshot?.feature_names && selectedSnapshot.feature_names.length > 0 ? (
                  <div className="space-y-2">
                    <Select
                      value={selectedFeatureName}
                      onChange={(e) => setSelectedFeatureName(e.target.value)}
                      helperText="Populated from features present in the selected trusted snapshot."
                    >
                      {selectedSnapshot.feature_names.map((fname) => (
                        <option key={fname} value={fname}>
                          {fname}
                        </option>
                      ))}
                      <option value="__custom__">Enter custom feature name...</option>
                    </Select>
                    {selectedFeatureName === '__custom__' && (
                      <Input
                        placeholder="e.g. checkout_new_flow"
                        value={customFeatureName}
                        onChange={(e) => setCustomFeatureName(e.target.value)}
                        helperText="Ensure the feature name matches a flag configured in this Flagsmith environment."
                      />
                    )}
                  </div>
                ) : (
                  <Input
                    placeholder="e.g. checkout_new_flow"
                    value={selectedFeatureName}
                    onChange={(e) => setSelectedFeatureName(e.target.value)}
                    helperText="Target feature flag configured in the selected Flagsmith snapshot."
                  />
                )}
              </div>

              {/* Advisory Canary Percentage */}
              <div>
                <Input
                  label="Advisory Canary Traffic (%)"
                  type="number"
                  min="0"
                  max="100"
                  step="0.5"
                  value={canaryPercentage}
                  onChange={(e) => setCanaryPercentage(e.target.value)}
                  helperText="Expected percentage allocation of traffic to treatment variant for telemetry comparison (0–100%)."
                />
              </div>

              {/* Minimum traffic threshold */}
              <div>
                <Input
                  label="Minimum Traffic Threshold (per window)"
                  type="number"
                  min="1"
                  step="1"
                  value={minTraffic}
                  onChange={(e) => setMinTraffic(e.target.value)}
                  helperText="Minimum requests per variant before Guard evaluates telemetry."
                />
              </div>

              <div className="flex justify-end gap-2.5 pt-4 border-t border-[#E1E5EB] dark:border-[#2B3241]">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setIsCreateModalOpen(false)}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  data-testid="submit-create-rollout-btn"
                  variant="primary"
                  size="sm"
                  isLoading={isCreating}
                  disabled={isCreating || isBlockedByPolicy}
                  title={
                    isBlockedByPolicy
                      ? 'Production and staging rollouts require live Flagsmith provenance'
                      : undefined
                  }
                  onClick={handleCreateRollout}
                  rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
                >
                  Create Rollout
                </Button>
              </div>
            </>
          )}
        </form>
      </Modal>
    </div>
  );
};
