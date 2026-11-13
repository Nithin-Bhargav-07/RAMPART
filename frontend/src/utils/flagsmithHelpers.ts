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

/**
 * Categorize snapshot availability and freshness into standard statuses:
 * - 'SNAPSHOT AVAILABLE'
 * - 'SNAPSHOT STALE' (stale > 24h or flagged by backend)
 * - 'SNAPSHOT UNAVAILABLE'
 */
export function getSnapshotStatus(
  status: FlagsmithIntegrationStatus | null,
  snapshot: FlagsmithSnapshotSummary | null
): {
  badgeStatus: 'CONNECTED' | 'STALE' | 'UNCONFIGURED';
  label: string;
  isStale: boolean;
  isAvailable: boolean;
} {
  if (!status?.is_configured || !snapshot) {
    return {
      badgeStatus: 'UNCONFIGURED',
      label: 'SNAPSHOT UNAVAILABLE',
      isStale: false,
      isAvailable: false,
    };
  }

  const isStale = Boolean(
    status.is_snapshot_stale ||
      (status.snapshot_freshness_seconds !== undefined &&
        status.snapshot_freshness_seconds !== null &&
        status.snapshot_freshness_seconds > 86400)
  );

  if (isStale) {
    return {
      badgeStatus: 'STALE',
      label: 'SNAPSHOT STALE',
      isStale: true,
      isAvailable: true,
    };
  }

  return {
    badgeStatus: 'CONNECTED',
    label: 'SNAPSHOT AVAILABLE',
    isStale: false,
    isAvailable: true,
  };
}

/**
 * Mask API key displaying only last four characters.
 */
export function formatMaskedApiKey(lastFour?: string | null): string {
  if (!lastFour) return '••••••••••••••••';
  return `••••••••••••••••••••${lastFour}`;
}

