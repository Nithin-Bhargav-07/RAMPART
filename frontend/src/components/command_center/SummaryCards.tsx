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
            <div className="h-7 w-7 rounded-md bg-teal-50 dark:bg-teal-950/60 text-brand-teal dark:text-teal-400 flex items-center justify-center border border-brand-teal/20">
              <GitBranch className="h-4 w-4" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-stone-900 dark:text-stone-100">
              {active_rollouts_count}
            </span>
            <span className="text-xs text-stone-500 dark:text-stone-400">in progression</span>
          </div>
          <div className="mt-3 flex items-center justify-between text-2xs text-stone-500 dark:text-stone-400">
            <span>Evaluating telemetry</span>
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
                  ? 'bg-rose-100 dark:bg-rose-950/60 text-status-critical-text dark:text-rose-400 border-status-critical-border'
                  : 'bg-emerald-50 dark:bg-emerald-950/60 text-status-healthy-text dark:text-emerald-400 border-status-healthy-border'
              }`}
            >
              {isAttentionRequired ? (
                <AlertOctagon className="h-4 w-4" />
              ) : (
                <CheckCircle2 className="h-4 w-4" />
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
            <div className="flex items-center gap-1.5 font-mono">
              <span className="text-rose-600 dark:text-rose-400 font-semibold">
                {criticalCount} Crit
              </span>
              <span className="text-stone-300 dark:text-stone-600">·</span>
              <span className="text-amber-600 dark:text-amber-400 font-semibold">
                {warningCount} Warn
              </span>
            </div>
            <span className="text-stone-500 dark:text-stone-400 font-medium inline-flex items-center gap-0.5">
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
            <div className="flex items-center gap-1.5">
              <span className="text-emerald-600 dark:text-emerald-400">{readyCount} Rdy</span>
              <span className="text-stone-300 dark:text-stone-600">·</span>
              <span className="text-amber-600 dark:text-amber-400">{gateWarnCount} Wrn</span>
              <span className="text-stone-300 dark:text-stone-600">·</span>
              <span className="text-rose-600 dark:text-rose-400">{blockedCount} Blk</span>
            </div>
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
              <Activity className="h-4 w-4 text-brand-blue" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            {monitoring_status === 'BOTH_CONNECTED_HEALTHY' && (
              <span className="text-sm font-semibold text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4" /> Telemetry Active
              </span>
            )}
            {monitoring_status === 'ONE_UNAVAILABLE' && (
              <span className="text-sm font-semibold text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4" /> Degraded
              </span>
            )}
            {monitoring_status === 'BOTH_UNAVAILABLE' && (
              <span className="text-sm font-semibold text-rose-600 dark:text-rose-400 flex items-center gap-1.5">
                <AlertOctagon className="h-4 w-4" /> {monitoring_label || 'Disconnected'}
              </span>
            )}
            {monitoring_status === 'DEGRADED' && (
              <span className="text-sm font-semibold text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4" /> Degraded
              </span>
            )}
          </div>
          <div className="mt-3 flex items-center justify-between text-2xs text-stone-500 dark:text-stone-400">
            <div className="flex items-center gap-2">
              <span
                className={`inline-flex items-center gap-1 ${
                  flagsmith_health?.is_connected
                    ? 'text-emerald-600 dark:text-emerald-400'
                    : 'text-rose-600 dark:text-rose-400'
                }`}
              >
                Flagsmith: {flagsmith_health?.is_connected ? 'OK' : 'ERR'}
              </span>
              <span className="text-stone-300 dark:text-stone-600">·</span>
              <span
                className={`inline-flex items-center gap-1 ${
                  prometheus_health?.is_connected
                    ? 'text-emerald-600 dark:text-emerald-400'
                    : 'text-rose-600 dark:text-rose-400'
                }`}
              >
                Prom: {prometheus_health?.is_connected ? 'OK' : 'ERR'}
              </span>
            </div>
            <span className="text-brand-blue font-medium inline-flex items-center gap-0.5">
              Settings <ArrowUpRight className="h-3 w-3" />
            </span>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
