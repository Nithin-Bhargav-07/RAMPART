import React, { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  GitBranch,
  Search,
  ChevronRight,
  Layers,
  Pause,
  Play,
} from 'lucide-react';
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
  StatusBadge,
  Badge,
  Button,
  EmptyState,
  ErrorBanner,
} from '../ui';
import { ProvenanceBadge } from '../safety/ProvenanceBadge';
import type { RolloutSummary, RolloutLifecycleState } from '../../types/domain';
import * as rolloutApi from '../../api/rollouts';
import { formatAllocation } from '../../utils/commandCenterUtils';
import { classifyApiError } from '../../utils/safetyUtils';

interface RolloutsTableProps {
  rollouts: RolloutSummary[];
  isLoading: boolean;
  userRole?: string;
  onRefresh: () => void;
  defaultTab?: 'active' | 'completed' | 'all';
}

export const RolloutsTable: React.FC<RolloutsTableProps> = ({
  rollouts,
  isLoading,
  userRole = 'DEVELOPER',
  onRefresh,
  defaultTab = 'active',
}) => {
  const navigate = useNavigate();
  const [tab, setTab] = useState<'active' | 'completed' | 'all'>(defaultTab);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedEnv, setSelectedEnv] = useState<string>('all');
  const [selectedProvenance, setSelectedProvenance] = useState<string>('all');
  const [selectedGuard, setSelectedGuard] = useState<string>('all');
  const [selectedEvidence, setSelectedEvidence] = useState<string>('all');
  const [actionError, setActionError] = useState<string | null>(null);

  const isOperatorOrAdmin = userRole === 'ADMIN' || userRole === 'OPERATOR';

  // Extract unique environments
  const environments = useMemo(() => {
    const envs = new Set<string>();
    rollouts.forEach((r) => {
      if (r.environment) envs.add(r.environment);
    });
    return Array.from(envs).sort();
  }, [rollouts]);

  // Filter logic
  const filteredRollouts = useMemo(() => {
    return rollouts.filter((r) => {
      // Tab filter
      const normStatus = r.status.toUpperCase();
      const isActive = ['ACTIVE', 'GATE_EVALUATED', 'DRAFT', 'PAUSED'].includes(normStatus);
      const isCompleted = [
        'SUCCESSFULLY_COMPLETED',
        'STOPPED',
        'ROLLED_BACK',
        'CANCELLED',
      ].includes(normStatus);

      if (tab === 'active' && !isActive) return false;
      if (tab === 'completed' && !isCompleted) return false;

      // Text search
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const matchesFeature = r.feature_name.toLowerCase().includes(q);
        const matchesProject = (r.project_name || '').toLowerCase().includes(q);
        const matchesId = r.rollout_id.toLowerCase().includes(q);
        if (!matchesFeature && !matchesProject && !matchesId) return false;
      }

      // Environment filter
      if (selectedEnv !== 'all' && r.environment !== selectedEnv) {
        return false;
      }

      // Provenance filter
      if (selectedProvenance !== 'all') {
        const prov = (r.provenance_classification || 'UNVERIFIED').toUpperCase();
        if (prov !== selectedProvenance) return false;
      }

      // Guard filter
      if (selectedGuard !== 'all') {
        const guardStatus = (r.last_guard_status || 'UNKNOWN').toUpperCase();
        if (guardStatus !== selectedGuard) return false;
      }

      // Evidence quality filter
      if (selectedEvidence !== 'all') {
        const eq = (r.evidence_quality || 'UNKNOWN').toUpperCase();
        if (eq !== selectedEvidence) return false;
      }

      return true;
    });
  }, [rollouts, tab, searchQuery, selectedEnv, selectedProvenance, selectedGuard, selectedEvidence]);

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

  const handleQuickTransition = async (
    rolloutId: string,
    targetState: RolloutLifecycleState,
    e: React.MouseEvent
  ) => {
    e.stopPropagation();
    setActionError(null);
    try {
      await rolloutApi.transitionRolloutLifecycle(rolloutId, {
        target_state: targetState,
        reason: `Quick action via Command Center by operator`,
      });
      onRefresh();
    } catch (err) {
      setActionError(classifyApiError(err).message);
    }
  };

  return (
    <Card className="border-[#E5E5E5] dark:border-brand-slate-border">
      <CardHeader className="border-b border-[#E5E5E5] dark:border-brand-slate-border/80">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <CardTitle className="text-base flex items-center gap-2">
              <Layers className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4]" />
              Operational Rollouts
            </CardTitle>
            <CardDescription className="mt-0.5">
              Live progressive deployments, canary allocations, and safety engine status across environments.
            </CardDescription>
          </div>

          {/* Tab Selector */}
          <div className="flex items-center gap-1 bg-[#F4F4F4] dark:bg-[#12151D] p-0.5 rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] self-start sm:self-auto">
            <button
              type="button"
              onClick={() => setTab('active')}
              className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${
                tab === 'active'
                  ? 'bg-[#1F1F1F] text-white dark:bg-[#202635] dark:text-[#ECECF4] shadow-2xs'
                  : 'text-[#777777] dark:text-[#A1A5B5] hover:text-[#1F1F1F] dark:hover:text-[#ECECF4]'
              }`}
            >
              Active
            </button>
            <button
              type="button"
              onClick={() => setTab('completed')}
              className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${
                tab === 'completed'
                  ? 'bg-[#1F1F1F] text-white dark:bg-[#202635] dark:text-[#ECECF4] shadow-2xs'
                  : 'text-[#777777] dark:text-[#A1A5B5] hover:text-[#1F1F1F] dark:hover:text-[#ECECF4]'
              }`}
            >
              Completed
            </button>
            <button
              type="button"
              onClick={() => setTab('all')}
              className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${
                tab === 'all'
                  ? 'bg-[#1F1F1F] text-white dark:bg-[#202635] dark:text-[#ECECF4] shadow-2xs'
                  : 'text-[#777777] dark:text-[#A1A5B5] hover:text-[#1F1F1F] dark:hover:text-[#ECECF4]'
              }`}
            >
              All
            </button>
          </div>
        </div>

        {/* Filter Toolbar */}
        <div className="mt-4 pt-3 border-t border-[#E5E5E5] dark:border-[#2B3241] flex flex-wrap items-center gap-3">
          {/* Search Box */}
          <div className="relative flex-1 min-w-[200px]">
            <Search className="h-3.5 w-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-[#999999] dark:text-[#777F90]" />
            <input
              type="text"
              placeholder="Search by feature name, project, or rollout ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-8 pr-3 py-1.5 text-xs rounded-md border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] placeholder:text-[#999999] dark:placeholder:text-[#777F90] focus:outline-none focus:ring-1 focus:ring-[#1F1F1F] dark:focus:ring-white font-sans"
            />
          </div>

          {/* Environment Filter */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-[#999999] dark:text-[#777F90] text-2xs uppercase font-semibold">Env:</span>
            <select
              value={selectedEnv}
              onChange={(e) => setSelectedEnv(e.target.value)}
              className="text-xs rounded border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] px-2 py-1 focus:outline-none focus:ring-1 focus:ring-[#1F1F1F] dark:focus:ring-white font-mono"
            >
              <option value="all">All Envs</option>
              {environments.map((env) => (
                <option key={env} value={env}>
                  {env}
                </option>
              ))}
            </select>
          </div>

          {/* Provenance Filter */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-[#999999] dark:text-[#777F90] text-2xs uppercase font-semibold">Provenance:</span>
            <select
              value={selectedProvenance}
              onChange={(e) => setSelectedProvenance(e.target.value)}
              className="text-xs rounded border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] px-2 py-1 focus:outline-none focus:ring-1 focus:ring-[#1F1F1F] dark:focus:ring-white font-mono"
            >
              <option value="all">All Provenances</option>
              <option value="LIVE">LIVE (Operational)</option>
              <option value="DEMO">DEMO (Synthetic)</option>
              <option value="HISTORICAL_TEST">HISTORICAL TEST</option>
              <option value="UNVERIFIED">UNVERIFIED</option>
            </select>
          </div>

          {/* Guard Status Filter */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-[#999999] dark:text-[#777F90] text-2xs uppercase font-semibold">Guard:</span>
            <select
              value={selectedGuard}
              onChange={(e) => setSelectedGuard(e.target.value)}
              className="text-xs rounded border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] px-2 py-1 focus:outline-none focus:ring-1 focus:ring-[#1F1F1F] dark:focus:ring-white font-mono"
            >
              <option value="all">All Statuses</option>
              <option value="HEALTHY">HEALTHY</option>
              <option value="WARNING">WARNING</option>
              <option value="CRITICAL">CRITICAL</option>
              <option value="INSUFFICIENT_EVIDENCE">INSUFFICIENT</option>
            </select>
          </div>

          {/* Evidence Quality Filter */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-[#999999] dark:text-[#777F90] text-2xs uppercase font-semibold">Evidence:</span>
            <select
              value={selectedEvidence}
              onChange={(e) => setSelectedEvidence(e.target.value)}
              className="text-xs rounded border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] px-2 py-1 focus:outline-none focus:ring-1 focus:ring-[#1F1F1F] dark:focus:ring-white font-mono"
            >
              <option value="all">All Quality</option>
              <option value="HIGH">HIGH</option>
              <option value="ACCEPTABLE">ACCEPTABLE</option>
              <option value="DEGRADED">DEGRADED</option>
              <option value="INSUFFICIENT">INSUFFICIENT</option>
            </select>
          </div>
        </div>
      </CardHeader>

      <CardContent className="p-0">
        {actionError && (
          <div className="p-4 pb-0">
            <ErrorBanner
              title="Lifecycle action failed"
              message={actionError}
              onDismiss={() => setActionError(null)}
            />
          </div>
        )}
        {isLoading ? (
          <div className="p-8 text-center text-xs text-[#777777] animate-pulse">
            Loading operational rollouts...
          </div>
        ) : filteredRollouts.length === 0 ? (
          <EmptyState
            icon={<GitBranch className="h-8 w-8 text-[#999999] dark:text-slate-500" />}
            title={rollouts.length === 0 ? "No Progressive Rollouts" : "No Rollouts Match Filters"}
            description={
              rollouts.length === 0
                ? "No progressive rollouts exist. Connect Flagsmith to discover feature flags, or run a Gate pre-flight check."
                : tab === 'active'
                ? 'No active progressive rollouts currently running in the selected environments.'
                : 'No rollouts found matching the selected filter criteria.'
            }
            action={
              rollouts.length === 0 ? (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => navigate('/app/settings')}
                >
                  Configure Integrations
                </Button>
              ) : (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    setSearchQuery('');
                    setSelectedEnv('all');
                    setSelectedGuard('all');
                    setSelectedEvidence('all');
                    setTab('all');
                  }}
                >
                  Reset All Filters
                </Button>
              )
            }
            className="py-12"
          />
        ) : (
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Feature & Lifecycle</TableHead>
                  <TableHead>Provenance</TableHead>
                  <TableHead>Project</TableHead>
                  <TableHead>Environment</TableHead>
                  <TableHead>Allocation</TableHead>
                  <TableHead>Guard Health</TableHead>
                  <TableHead>Evidence</TableHead>
                  <TableHead>Last Evaluated</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredRollouts.map((r) => {
                  const alloc = formatAllocation(
                    r.rollout_type,
                    r.control_variant,
                    r.treatment_variants
                  );
                  const isPaused = r.status.toUpperCase() === 'PAUSED';
                  const isActive = r.status.toUpperCase() === 'ACTIVE';

                  return (
                    <TableRow
                      key={r.rollout_id}
                      onClick={() => navigate(`/app/rollouts/${r.rollout_id}`)}
                      className="cursor-pointer hover:bg-stone-50 dark:hover:bg-brand-slate-shell/60 transition-colors"
                    >
                      {/* Feature & Lifecycle State */}
                      <TableCell>
                        <div className="space-y-0.5">
                          <div className="flex items-center gap-1.5">
                            <span className="font-mono font-semibold text-xs text-[#1F1F1F] dark:text-stone-100">
                              {r.feature_name}
                            </span>
                            <span className="text-2xs font-mono text-[#999999]">
                              v{r.config_version || '1'}
                            </span>
                          </div>
                          <div className="flex items-center gap-1.5 text-2xs">
                            <Badge
                              variant="neutral"
                              size="sm"
                              className="font-mono text-3xs uppercase"
                            >
                              {r.status}
                            </Badge>
                            <span className="font-mono text-3xs text-[#999999]">
                              {r.rollout_id.slice(0, 8)}
                            </span>
                          </div>
                        </div>
                      </TableCell>

                      {/* Provenance */}
                      <TableCell>
                        <div className="space-y-1">
                          <ProvenanceBadge provenance={r.provenance_classification} size="sm" />
                          {r.is_synthetic && (
                            <span className="block text-3xs font-mono text-[#7B5B28] dark:text-[#E6B45C]">
                              Simulated
                            </span>
                          )}
                        </div>
                      </TableCell>

                      {/* Project */}
                      <TableCell>
                        <span className="text-xs text-[#1F1F1F] dark:text-stone-300">
                          {r.project_name || 'Flagsmith'}
                        </span>
                      </TableCell>

                      {/* Environment */}
                      <TableCell>
                        <Badge variant="outline" size="sm" className="font-mono text-xs">
                          {r.environment}
                        </Badge>
                      </TableCell>

                      {/* Allocation */}
                      <TableCell>
                        <div className="text-xs">
                          <span className="font-medium text-[#1F1F1F] dark:text-stone-200 block">
                            {alloc.label}
                          </span>
                          {alloc.sub && (
                            <span className="text-2xs text-[#777777] font-mono block">
                              {alloc.sub}
                            </span>
                          )}
                        </div>
                      </TableCell>

                      {/* Guard Health */}
                      <TableCell>
                        <div className="space-y-1">
                          <StatusBadge
                            status={r.last_guard_status || 'UNKNOWN'}
                            size="sm"
                            label={r.last_guard_status || 'UNKNOWN'}
                          />
                          {r.last_guard_recommendation && (
                            <div className="text-3xs font-mono text-[#999999]">
                              REC: {r.last_guard_recommendation}
                            </div>
                          )}
                        </div>
                      </TableCell>

                      {/* Evidence Quality */}
                      <TableCell>
                        <Badge
                          variant="neutral"
                          size="sm"
                          className="font-mono text-2xs uppercase"
                        >
                          {r.evidence_quality || 'UNKNOWN'}
                        </Badge>
                      </TableCell>

                      {/* Last Evaluated */}
                      <TableCell>
                        <span className="text-2xs font-mono text-[#777777] dark:text-[#999999]">
                          {formatTimeAgo(r.last_evaluated_at)}
                        </span>
                      </TableCell>

                      {/* Actions */}
                      <TableCell className="text-right">
                        <div
                          className="flex items-center justify-end gap-1.5"
                          onClick={(e) => e.stopPropagation()}
                        >
                          {isOperatorOrAdmin && isActive && (
                            <Button
                              variant="ghost"
                              size="sm"
                              title="Pause Rollout"
                              onClick={(e) => handleQuickTransition(r.rollout_id, 'PAUSED', e)}
                              className="p-1 h-7 w-7 text-[#999999] hover:text-amber-600"
                            >
                              <Pause className="h-3.5 w-3.5" />
                            </Button>
                          )}
                          {isOperatorOrAdmin && isPaused && (
                            <Button
                              variant="ghost"
                              size="sm"
                              title="Resume Rollout"
                              onClick={(e) => handleQuickTransition(r.rollout_id, 'ACTIVE', e)}
                              className="p-1 h-7 w-7 text-[#999999] hover:text-[#1F1F1F] dark:hover:text-white"
                            >
                              <Play className="h-3.5 w-3.5" />
                            </Button>
                          )}
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => navigate(`/app/rollouts/${r.rollout_id}`)}
                            className="text-xs text-[#1F1F1F] dark:text-[#ECECF4] hover:underline p-1.5 h-auto inline-flex items-center gap-1 font-medium"
                          >
                            <span>Inspect</span>
                            <ChevronRight className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
