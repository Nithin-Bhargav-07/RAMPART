/**
 * Utility functions for RAMPART Command Center formatting, safety checks, and RBAC helpers.
 */

export function formatDuration(seconds?: number | null): string {
  if (seconds === undefined || seconds === null) return '—';
  if (seconds < 60) return `${Math.round(seconds)}s sustained`;
  const mins = Math.floor(seconds / 60);
  const secs = Math.round(seconds % 60);
  return secs > 0 ? `${mins}m ${secs}s sustained` : `${mins}m sustained`;
}

export function formatMetricValue(val?: number | null): string {
  if (val === undefined || val === null) return '—';
  if (typeof val === 'number') {
    return Number.isInteger(val) ? val.toString() : val.toFixed(4);
  }
  return String(val);
}

export interface AllocationDisplay {
  label: string;
  sub?: string;
}

export function formatAllocation(rolloutType?: string, controlVariant?: string, treatmentVariants?: string[]): AllocationDisplay {
  const type = (rolloutType || '').toUpperCase();
  if (type === 'BOOLEAN' || type === 'BOOLEAN_TOGGLE') {
    return {
      label: 'Boolean Flag',
      sub: 'Enabled / Disabled state',
    };
  }
  if (type === 'CANARY') {
    const treatmentCount = treatmentVariants?.length || 1;
    return {
      label: `Canary (${treatmentCount} treatment)`,
      sub: `Control: ${controlVariant || 'standard'}`,
    };
  }
  if (type === 'MULTIVARIATE') {
    const count = (treatmentVariants?.length || 0) + 1;
    return {
      label: `Multivariate (${count} variants)`,
      sub: `Base: ${controlVariant || 'default'}`,
    };
  }
  return {
    label: rolloutType || 'Standard',
    sub: `Ctrl: ${controlVariant || 'off'}`,
  };
}

export function canPerformOperatorAction(role?: string): boolean {
  return role === 'ADMIN' || role === 'OPERATOR';
}

export function canAddInvestigationNote(role?: string): boolean {
  return role === 'ADMIN' || role === 'OPERATOR' || role === 'DEVELOPER';
}

