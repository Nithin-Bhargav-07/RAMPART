import type { RolloutSummary } from '../types/domain';

export type LifecycleFilterTab = 'all' | 'evaluating' | 'active' | 'completed' | 'terminated';

export const LIFECYCLE_TAB_STATUSES: Record<Exclude<LifecycleFilterTab, 'all'>, string[]> = {
  evaluating: ['DRAFT', 'GATE_EVALUATED'],
  active: ['ACTIVE', 'PAUSED'],
  completed: ['SUCCESSFULLY_COMPLETED'],
  terminated: ['STOPPED', 'ROLLED_BACK', 'CANCELLED'],
};

export function mapStatusToLifecycleTab(status: string): Exclude<LifecycleFilterTab, 'all'> | 'unknown' {
  const norm = (status || '').toUpperCase().trim();
  for (const [tab, statuses] of Object.entries(LIFECYCLE_TAB_STATUSES)) {
    if (statuses.includes(norm)) {
      return tab as Exclude<LifecycleFilterTab, 'all'>;
    }
  }
  return 'unknown';
}

export function filterRollouts(
  rollouts: RolloutSummary[],
  activeTab: LifecycleFilterTab = 'all',
  searchQuery: string = '',
  selectedEnv: string = 'all'
): RolloutSummary[] {
  const q = searchQuery.trim().toLowerCase();

  return rollouts.filter((r) => {
    // 1. Tab filter
    if (activeTab !== 'all') {
      const allowed = LIFECYCLE_TAB_STATUSES[activeTab] || [];
      if (!allowed.includes(r.status.toUpperCase())) {
        return false;
      }
    }

    // 2. Search query filter (matches feature_name, rollout_id, or project_name)
    if (q) {
      const matchesFeature = (r.feature_name || '').toLowerCase().includes(q);
      const matchesId = (r.rollout_id || '').toLowerCase().includes(q);
      const matchesProject = (r.project_name || '').toLowerCase().includes(q);
      if (!matchesFeature && !matchesId && !matchesProject) {
        return false;
      }
    }

    // 3. Environment filter
    if (selectedEnv !== 'all' && r.environment !== selectedEnv) {
      return false;
    }

    return true;
  });
}

export function isValidCanaryPercentage(value: unknown): boolean {
  if (value === null || value === undefined || value === '') return false;
  const num = typeof value === 'number' ? value : parseFloat(String(value));
  return !Number.isNaN(num) && num >= 0 && num <= 100;
}

export const PRODUCTION_TIER_ENVIRONMENTS = new Set([
  'production',
  'prod',
  'live',
  'staging',
  'stage',
  'preprod',
  'pre-prod',
  'uat',
]);

export function isLiveProvenanceRequiredForEnvironment(environmentName?: string | null): boolean {
  if (!environmentName) return true;
  return PRODUCTION_TIER_ENVIRONMENTS.has(environmentName.trim().toLowerCase());
}

export function isSnapshotEligibleForEnvironment(
  provenance: string | undefined,
  environmentName: string | undefined
): { eligible: boolean; reason?: string } {
  const isLive = provenance === 'FLAGSMITH_LIVE';
  const requiresLive = isLiveProvenanceRequiredForEnvironment(environmentName);

  if (requiresLive && !isLive) {
    return {
      eligible: false,
      reason: `Production and staging environments require verified live Flagsmith provenance. Selected snapshot has '${provenance || 'SYNTHETIC_FIXTURE'}' provenance.`,
    };
  }

  return { eligible: true };
}

