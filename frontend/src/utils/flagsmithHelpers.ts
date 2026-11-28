/**
 * Flagsmith Integration Utility Functions
 */

import type { FlagsmithIntegrationStatus, FlagsmithSnapshotSummary } from '../types/domain';

/**
 * Format relative time elapsed from an ISO timestamp string.
 */
export function formatTimeAgo(timestamp?: string | null, referenceNow?: Date): string {
  if (!timestamp) return 'Never';
  const date = new Date(timestamp);
  if (isNaN(date.getTime())) return 'Never';

  const now = referenceNow || new Date();
  const diffSec = Math.floor((now.getTime() - date.getTime()) / 1000);

  if (diffSec < 0) return 'Just now';
  if (diffSec < 60) return `${diffSec}s ago`;
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHrs = Math.floor(diffMin / 60);
  if (diffHrs < 24) return `${diffHrs}h ago`;
  const diffDays = Math.floor(diffHrs / 24);
  if (diffDays === 1) return '1 day ago';
  if (diffDays < 7) return `${diffDays} days ago`;
  return date.toLocaleDateString();
}

export interface SnapshotStatus {
  badgeStatus: 'CONNECTED' | 'STALE' | 'UNCONFIGURED' | 'WARNING';
  label: string;
  isStale: boolean;
  /** True when the stored snapshot was captured from a different project/environment than the saved target. */
  isTargetMismatch: boolean;
  /** Human readable explanation of the mismatch, when one exists. */
  mismatchDescription?: string;
}

/**
 * Categorize snapshot availability, target alignment and freshness into standard statuses:
 * - 'SNAPSHOT TARGET MISMATCH' (stored snapshot belongs to another project/environment)
 * - 'SNAPSHOT AVAILABLE'
 * - 'SNAPSHOT STALE' (stale > 24h or flagged by backend)
 * - 'SNAPSHOT UNAVAILABLE'
 */
export function getSnapshotStatus(
  status: FlagsmithIntegrationStatus | null,
  snapshot: FlagsmithSnapshotSummary | null
): SnapshotStatus {
  if (!status?.is_configured || !snapshot) {
    return {
      badgeStatus: 'UNCONFIGURED',
      label: 'SNAPSHOT UNAVAILABLE',
      isStale: false,
      isTargetMismatch: false,
    };
  }

  const target = getSnapshotTarget(status);
  const isTargetMismatch =
    target.isKnown &&
    (snapshot.project_id !== target.projectId ||
      snapshot.environment_id !== target.environmentId);

  const isStale = Boolean(
    status.is_snapshot_stale ||
      (status.snapshot_freshness_seconds !== undefined &&
        status.snapshot_freshness_seconds !== null &&
        status.snapshot_freshness_seconds > 86400)
  );

  if (isTargetMismatch) {
    return {
      badgeStatus: 'WARNING',
      label: 'SNAPSHOT TARGET MISMATCH',
      isStale,
      isTargetMismatch: true,
      mismatchDescription: `This snapshot was captured from ${snapshot.project_name} / ${snapshot.environment_name}, but the saved target is ${target.label}. It does not describe the environment you are about to roll out to.`,
    };
  }

  if (isStale) {
    return {
      badgeStatus: 'STALE',
      label: 'SNAPSHOT STALE',
      isStale: true,
      isTargetMismatch: false,
    };
  }

  return {
    badgeStatus: 'CONNECTED',
    label: 'SNAPSHOT AVAILABLE',
    isStale: false,
    isTargetMismatch: false,
  };
}

export interface SnapshotTarget {
  projectId: number | null;
  environmentId: number | null;
  /** "Project / Environment" label for messages, or null when no target is saved. */
  label: string | null;
  isKnown: boolean;
}

/**
 * Extract the saved Flagsmith target (project + environment) the app is pointed at.
 */
export function getSnapshotTarget(status: FlagsmithIntegrationStatus | null): SnapshotTarget {
  const projectId = status?.is_configured ? status.selected_project_id ?? null : null;
  const environmentId = status?.is_configured ? status.selected_environment_id ?? null : null;

  if (projectId === null || environmentId === null) {
    return { projectId: null, environmentId: null, label: null, isKnown: false };
  }

  const projectLabel = status?.selected_project_name || `project ${projectId}`;
  const environmentLabel = status?.selected_environment_name || `environment ${environmentId}`;

  return {
    projectId,
    environmentId,
    label: `${projectLabel} / ${environmentLabel}`,
    isKnown: true,
  };
}

/**
 * Keep only snapshots captured from the saved target. Passes everything through when
 * no target is saved, so an unconfigured selection never silently hides snapshots.
 */
export function filterSnapshotsForTarget(
  snapshots: FlagsmithSnapshotSummary[],
  status: FlagsmithIntegrationStatus | null
): FlagsmithSnapshotSummary[] {
  const target = getSnapshotTarget(status);
  if (!target.isKnown) return snapshots;
  return snapshots.filter(
    (snapshot) =>
      snapshot.project_id === target.projectId && snapshot.environment_id === target.environmentId
  );
}

/**
 * Mask API key displaying only last four characters.
 */
export function formatMaskedApiKey(lastFour?: string | null): string {
  if (!lastFour) return '••••••••••••••••';
  return `••••••••••••••••••••${lastFour}`;
}

