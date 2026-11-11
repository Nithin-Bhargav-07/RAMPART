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
} from '../ui';
import type { RolloutSummary, RolloutLifecycleState } from '../../types/domain';
import * as rolloutApi from '../../api/rollouts';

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
  const [selectedGuard, setSelectedGuard] = useState<string>('all');
  const [selectedEvidence, setSelectedEvidence] = useState<string>('all');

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
  }, [rollouts, tab, searchQuery, selectedEnv, selectedGuard, selectedEvidence]);

  const formatAllocation = (r: RolloutSummary): { label: string; sub?: string } => {
    const type = (r.rollout_type || '').toUpperCase();
    if (type === 'BOOLEAN') {
      return {
        label: 'Boolean Flag',
        sub: 'Enabled / Disabled state',
      };
    }
    if (type === 'CANARY') {
      const treatmentCount = r.treatment_variants?.length || 1;
      return {
        label: `Canary (${treatmentCount} treatment)`,
        sub: `Control: ${r.control_variant || 'standard'}`,
      };
    }
    if (type === 'MULTIVARIATE') {
      const count = (r.treatment_variants?.length || 0) + 1;
      return {
        label: `Multivariate (${count} variants)`,
        sub: `Base: ${r.control_variant || 'default'}`,
      };
    }
    return {
      label: r.rollout_type || 'Standard',
      sub: `Ctrl: ${r.control_variant || 'off'}`,
    };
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

  const handleQuickTransition = async (
    rolloutId: string,
    targetState: RolloutLifecycleState,
    e: React.MouseEvent
  ) => {
    e.stopPropagation();
    try {
      await rolloutApi.transitionRolloutLifecycle(rolloutId, {
        target_state: targetState,
        reason: `Quick action via Command Center by operator`,
      });
      onRefresh();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Lifecycle transition failed.');
    }
  };

  return (
    <Card className="border-stone-200 dark:border-brand-slate-border">
      <CardHeader className="border-b border-stone-200/80 dark:border-brand-slate-border/80">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <CardTitle className="text-base flex items-center gap-2">
              <Layers className="h-4 w-4 text-[#477BC4] dark:text-[#83A9E8]" />
              Operational Rollouts
            </CardTitle>
            <CardDescription className="mt-0.5">
              Live progressive deployments, canary allocations, and safety engine status across environments.
            </CardDescription>
          </div>

          {/* Tab Selector */}
          <div className="flex items-center gap-1 bg-[#F4F5F7] dark:bg-[#191D25] p-0.5 rounded-lg border border-[#E1E5EB] dark:border-[#303946] self-start sm:self-auto">
            <button
              type="button"
              onClick={() => setTab('active')}
              className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${
                tab === 'active'
                  ? 'bg-[#EAF1FA] dark:bg-[#26364B] text-[#477BC4] dark:text-[#83A9E8] shadow-2xs'
                  : 'text-[#626C7A] dark:text-[#A0A8B5] hover:text-[#202630] dark:hover:text-[#F1F3F6]'
              }`}
            >
              Active
            </button>
            <button
              type="button"
              onClick={() => setTab('completed')}
              className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${
                tab === 'completed'
                  ? 'bg-[#EAF1FA] dark:bg-[#26364B] text-[#477BC4] dark:text-[#83A9E8] shadow-2xs'
                  : 'text-[#626C7A] dark:text-[#A0A8B5] hover:text-[#202630] dark:hover:text-[#F1F3F6]'
              }`}
            >
              Completed
            </button>
            <button
              type="button"
              onClick={() => setTab('all')}
              className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${
                tab === 'all'
                  ? 'bg-[#EAF1FA] dark:bg-[#26364B] text-[#477BC4] dark:text-[#83A9E8] shadow-2xs'
                  : 'text-[#626C7A] dark:text-[#A0A8B5] hover:text-[#202630] dark:hover:text-[#F1F3F6]'
              }`}
            >
              All
            </button>
          </div>
        </div>

        {/* Filter Toolbar */}
        <div className="mt-4 pt-3 border-t border-[#E1E5EB] dark:border-[#303946] flex flex-wrap items-center gap-3">
          {/* Search Box */}
          <div className="relative flex-1 min-w-[200px]">
            <Search className="h-3.5 w-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-[#8992A0] dark:text-[#737E8D]" />
            <input
              type="text"
              placeholder="Search by feature name, project, or rollout ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-8 pr-3 py-1.5 text-xs rounded-md border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] placeholder:text-[#8992A0] dark:placeholder:text-[#737E8D] focus:outline-none focus:ring-1 focus:ring-[#477BC4] dark:focus:ring-[#83A9E8] font-sans"
            />
          </div>

          {/* Environment Filter */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-[#8992A0] dark:text-[#737E8D] text-2xs uppercase font-semibold">Env:</span>
            <select
              value={selectedEnv}
              onChange={(e) => setSelectedEnv(e.target.value)}
              className="text-xs rounded border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] px-2 py-1 focus:outline-none focus:ring-1 focus:ring-[#477BC4] dark:focus:ring-[#83A9E8] font-mono"
            >
              <option value="all">All Envs</option>
              {environments.map((env) => (
                <option key={env} value={env}>
                  {env}
                </option>
              ))}
            </select>
          </div>

          {/* Guard Status Filter */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-[#8992A0] dark:text-[#737E8D] text-2xs uppercase font-semibold">Guard:</span>
            <select
              value={selectedGuard}
              onChange={(e) => setSelectedGuard(e.target.value)}
              className="text-xs rounded border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] px-2 py-1 focus:outline-none focus:ring-1 focus:ring-[#477BC4] dark:focus:ring-[#83A9E8] font-mono"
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
            <span className="text-[#8992A0] dark:text-[#737E8D] text-2xs uppercase font-semibold">Evidence:</span>
            <select
              value={selectedEvidence}
              onChange={(e) => setSelectedEvidence(e.target.value)}
              className="text-xs rounded border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] px-2 py-1 focus:outline-none focus:ring-1 focus:ring-[#477BC4] dark:focus:ring-[#83A9E8] font-mono"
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
        {isLoading ? (
          <div className="p-8 text-center text-xs text-stone-500 animate-pulse">
            Loading operational rollouts...
          </div>
        ) : filteredRollouts.length === 0 ? (
          <EmptyState
            icon={<GitBranch className="h-8 w-8 text-stone-400 dark:text-slate-500" />}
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
                  const alloc = formatAllocation(r);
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
                            <span className="font-mono font-semibold text-xs text-stone-900 dark:text-stone-100">
                              {r.feature_name}
                            </span>
                            <span className="text-2xs font-mono text-stone-400">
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
                            <span className="font-mono text-3xs text-stone-400">
                              {r.rollout_id.slice(0, 8)}
                            </span>
                          </div>
                        </div>
                      </TableCell>

                      {/* Project */}
                      <TableCell>
                        <span className="text-xs text-stone-700 dark:text-stone-300">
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
                          <span className="font-medium text-stone-800 dark:text-stone-200 block">
                            {alloc.label}
                          </span>
                          {alloc.sub && (
                            <span className="text-2xs text-stone-500 font-mono block">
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
                            <div className="text-3xs font-mono text-stone-400">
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
                        <span className="text-2xs font-mono text-stone-500 dark:text-stone-400">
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
                              className="p-1 h-7 w-7 text-stone-400 hover:text-amber-600"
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
                              className="p-1 h-7 w-7 text-[#8992A0] hover:text-[#477BC4] dark:hover:text-[#83A9E8]"
                            >
                              <Play className="h-3.5 w-3.5" />
                            </Button>
                          )}
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => navigate(`/app/rollouts/${r.rollout_id}`)}
                            className="text-xs text-[#477BC4] dark:text-[#83A9E8] hover:text-[#356BAF] dark:hover:text-[#9AB9ED] p-1.5 h-auto inline-flex items-center gap-1 font-medium"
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
