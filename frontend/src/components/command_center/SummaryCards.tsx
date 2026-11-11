import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  GitBranch,
  AlertTriangle,
  ShieldCheck,
  Activity,
  CheckCircle2,
  AlertOctagon,
  ArrowUpRight,
  Circle,
} from 'lucide-react';
import { Card, CardContent } from '../ui';
import type { CommandCenterSummaryResponse } from '../../types/domain';

interface SummaryCardsProps {
  summary: CommandCenterSummaryResponse | null;
  isLoading: boolean;
  onFilterActiveRollouts?: () => void;
  onFilterAttention?: () => void;
}

export const SummaryCards: React.FC<SummaryCardsProps> = ({
  summary,
  isLoading,
  onFilterActiveRollouts,
  onFilterAttention,
}) => {
  const navigate = useNavigate();

  if (isLoading || !summary) {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map((i) => (
          <Card key={i} className="animate-pulse">
            <CardContent className="p-5">
              <div className="h-4 bg-stone-200 dark:bg-slate-700 rounded w-1/3 mb-3"></div>
              <div className="h-8 bg-stone-200 dark:bg-slate-700 rounded w-1/2 mb-2"></div>
              <div className="h-3 bg-stone-200 dark:bg-slate-700 rounded w-2/3"></div>
            </CardContent>
          </Card>
        ))}
      </div>
    );
  }

  const {
    active_rollouts_count,
    needs_attention_count,
    needs_attention_breakdown,
    gate_assessments_24h_count,
    gate_assessments_breakdown,
    monitoring_status,
    monitoring_label,
    flagsmith_health,
    prometheus_health,
  } = summary;

  const isAttentionRequired = needs_attention_count > 0;
  const criticalCount = needs_attention_breakdown?.CRITICAL || 0;
  const warningCount = needs_attention_breakdown?.WARNING || 0;

  const readyCount = gate_assessments_breakdown?.READY || 0;
  const gateWarnCount = gate_assessments_breakdown?.WARNING || 0;
  const blockedCount = gate_assessments_breakdown?.BLOCKED || 0;

  const isFsConfigured = Boolean(flagsmith_health?.is_configured);
  const isFsConnected = Boolean(flagsmith_health?.is_connected);

  const isPromConfigured = Boolean(prometheus_health?.is_configured);
  const isPromConnected = Boolean(prometheus_health?.is_connected);

  const isUnconfigured =
    monitoring_status === 'NOT_CONFIGURED' || (!isFsConfigured && !isPromConfigured);

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {/* 1. Active Rollouts Card */}
      <Card
        hoverable
        onClick={onFilterActiveRollouts}
        className="cursor-pointer border-stone-200 dark:border-brand-slate-border hover:border-brand-teal/40 dark:hover:border-brand-teal/50 transition-all"
      >
        <CardContent className="p-5">
          <div className="flex items-center justify-between text-stone-500 dark:text-stone-400 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Active Rollouts</span>
            <div className="h-7 w-7 rounded-md bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 flex items-center justify-center border border-stone-200 dark:border-slate-700">
              <GitBranch className="h-4 w-4 text-brand-teal" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-stone-900 dark:text-stone-100">
              {active_rollouts_count}
            </span>
            <span className="text-xs text-stone-500 dark:text-stone-400">in progression</span>
          </div>
          <div className="mt-3 flex items-center justify-between text-2xs text-stone-500 dark:text-stone-400">
            <span>{active_rollouts_count > 0 ? 'Evaluating telemetry' : 'No active rollouts'}</span>
            <span className="text-brand-teal font-medium inline-flex items-center gap-0.5">
              View rollouts <ArrowUpRight className="h-3 w-3" />
            </span>
          </div>
        </CardContent>
      </Card>

      {/* 2. Needs Attention Card */}
      <Card
        hoverable
        onClick={onFilterAttention}
        className={`cursor-pointer transition-all ${
          isAttentionRequired
            ? 'border-status-critical-border dark:border-rose-900/60 bg-rose-50/20 dark:bg-rose-950/10 hover:border-status-critical'
            : 'border-stone-200 dark:border-brand-slate-border hover:border-brand-teal/40 dark:hover:border-brand-teal/50'
        }`}
      >
        <CardContent className="p-5">
          <div className="flex items-center justify-between text-stone-500 dark:text-stone-400 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Needs Attention</span>
            <div
              className={`h-7 w-7 rounded-md flex items-center justify-center border ${
                isAttentionRequired
                  ? 'bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-400 border-rose-300 dark:border-rose-900/60'
                  : 'bg-stone-100 dark:bg-slate-800 text-stone-600 dark:text-stone-300 border-stone-200 dark:border-slate-700'
              }`}
            >
              {isAttentionRequired ? (
                <AlertOctagon className="h-4 w-4" />
              ) : (
                <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
              )}
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span
              className={`text-2xl font-bold font-mono ${
                isAttentionRequired
                  ? 'text-rose-700 dark:text-rose-400'
                  : 'text-stone-900 dark:text-stone-100'
              }`}
            >
              {needs_attention_count}
            </span>
            <span className="text-xs text-stone-500 dark:text-stone-400">
              {needs_attention_count === 1 ? 'finding' : 'findings'}
            </span>
          </div>
          <div className="mt-3 flex items-center justify-between text-2xs">
            {isAttentionRequired ? (
              <div className="flex items-center gap-1.5 font-mono">
                {criticalCount > 0 && (
                  <span className="text-rose-600 dark:text-rose-400 font-semibold">
                    {criticalCount} Crit
                  </span>
                )}
                {criticalCount > 0 && warningCount > 0 && (
                  <span className="text-stone-300 dark:text-stone-600">·</span>
                )}
                {warningCount > 0 && (
                  <span className="text-amber-600 dark:text-amber-400 font-semibold">
                    {warningCount} Warn
                  </span>
                )}
              </div>
            ) : (
              <span className="text-stone-500 dark:text-stone-400 font-mono">
                All nominal
              </span>
            )}
            <span className="text-brand-teal font-medium inline-flex items-center gap-0.5">
              Inspect queue <ArrowUpRight className="h-3 w-3" />
            </span>
          </div>
        </CardContent>
      </Card>

      {/* 3. Gate Assessments Card */}
      <Card
        hoverable
        onClick={() => navigate('/app/gate')}
        className="cursor-pointer border-stone-200 dark:border-brand-slate-border hover:border-brand-teal/40 dark:hover:border-brand-teal/50 transition-all"
      >
        <CardContent className="p-5">
          <div className="flex items-center justify-between text-stone-500 dark:text-stone-400 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Gate Assessments</span>
            <div className="h-7 w-7 rounded-md bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 flex items-center justify-center border border-stone-200 dark:border-slate-700">
              <ShieldCheck className="h-4 w-4 text-brand-teal" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-stone-900 dark:text-stone-100">
              {gate_assessments_24h_count}
            </span>
            <span className="text-xs text-stone-500 dark:text-stone-400">last 24h</span>
          </div>
          <div className="mt-3 flex items-center justify-between text-2xs font-mono">
            {gate_assessments_24h_count > 0 ? (
              <div className="flex items-center gap-1.5">
                <span className="text-emerald-600 dark:text-emerald-400">{readyCount} Rdy</span>
                <span className="text-stone-300 dark:text-stone-600">·</span>
                <span className="text-amber-600 dark:text-amber-400">{gateWarnCount} Wrn</span>
                <span className="text-stone-300 dark:text-stone-600">·</span>
                <span className="text-rose-600 dark:text-rose-400">{blockedCount} Blk</span>
              </div>
            ) : (
              <span className="text-stone-400 dark:text-stone-500">
                0 evaluations executed
              </span>
            )}
            <span className="text-brand-teal font-medium inline-flex items-center gap-0.5 font-sans">
              Gate engine <ArrowUpRight className="h-3 w-3" />
            </span>
          </div>
        </CardContent>
      </Card>

      {/* 4. Monitoring Status Card */}
      <Card
        hoverable
        onClick={() => navigate('/app/settings')}
        className="cursor-pointer border-stone-200 dark:border-brand-slate-border hover:border-brand-teal/40 dark:hover:border-brand-teal/50 transition-all"
      >
        <CardContent className="p-5">
          <div className="flex items-center justify-between text-stone-500 dark:text-stone-400 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Monitoring Health</span>
            <div className="h-7 w-7 rounded-md bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 flex items-center justify-center border border-stone-200 dark:border-slate-700">
              <Activity className="h-4 w-4 text-brand-teal" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            {monitoring_status === 'BOTH_CONNECTED_HEALTHY' && (
              <span className="text-sm font-semibold text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4" /> Telemetry Active
              </span>
            )}
            {monitoring_status === 'PARTIALLY_CONFIGURED' && (
              <span className="text-sm font-semibold text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4" /> Setup Incomplete
              </span>
            )}
            {isUnconfigured && (
              <span className="text-sm font-semibold text-stone-600 dark:text-stone-300 flex items-center gap-1.5">
                <Circle className="h-3 w-3 text-stone-400 dark:text-slate-500" /> Not Configured
              </span>
            )}
            {!isUnconfigured && monitoring_status === 'ONE_UNAVAILABLE' && (
              <span className="text-sm font-semibold text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4" /> Degraded
              </span>
            )}
            {!isUnconfigured && monitoring_status === 'BOTH_UNAVAILABLE' && (
              <span className="text-sm font-semibold text-rose-600 dark:text-rose-400 flex items-center gap-1.5">
                <AlertOctagon className="h-4 w-4" /> {monitoring_label || 'Disconnected'}
              </span>
            )}
            {!isUnconfigured && monitoring_status === 'DEGRADED' && (
              <span className="text-sm font-semibold text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4" /> Degraded
              </span>
            )}
          </div>
          <div className="mt-3 flex items-center justify-between text-2xs text-stone-500 dark:text-stone-400 font-mono">
            <div className="flex items-center gap-2">
              <span
                className={`inline-flex items-center gap-1 ${
                  isFsConnected
                    ? 'text-emerald-600 dark:text-emerald-400'
                    : isFsConfigured
                    ? 'text-rose-600 dark:text-rose-400'
                    : 'text-stone-500 dark:text-slate-400'
                }`}
              >
                Flagsmith: {isFsConnected ? 'OK' : isFsConfigured ? 'ERR' : 'Not set'}
              </span>
              <span className="text-stone-300 dark:text-stone-600">·</span>
              <span
                className={`inline-flex items-center gap-1 ${
                  isPromConnected
                    ? 'text-emerald-600 dark:text-emerald-400'
                    : isPromConfigured
                    ? 'text-rose-600 dark:text-rose-400'
                    : 'text-stone-500 dark:text-slate-400'
                }`}
              >
                Prom: {isPromConnected ? 'OK' : isPromConfigured ? 'ERR' : 'Not set'}
              </span>
            </div>
            <span className="text-brand-teal font-medium inline-flex items-center gap-0.5 font-sans">
              Settings <ArrowUpRight className="h-3 w-3" />
            </span>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
