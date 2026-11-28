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

  const isDemoMode = summary.operating_mode === 'DEMO';
  const displayedActiveCount = isDemoMode
    ? summary.demo_rollouts_count || 0
    : active_rollouts_count;
  const displayedAttentionCount = isDemoMode
    ? summary.demo_attention_count || 0
    : needs_attention_count;

  const isAttentionRequired = displayedAttentionCount > 0;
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
        className="cursor-pointer border-[#E5E5E5] dark:border-[#2B3241] hover:border-[#1F1F1F]/40 dark:hover:border-white/40 transition-all"
      >
        <CardContent className="p-5">
          <div className="flex items-center justify-between text-[#777777] dark:text-[#A1A5B5] mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Active Rollouts</span>
            <div className="h-7 w-7 rounded-md bg-[#F4F4F4] dark:bg-[#202635] text-[#1F1F1F] dark:text-[#ECECF4] flex items-center justify-center border border-[#E5E5E5] dark:border-[#2B3241]">
              <GitBranch className="h-4 w-4" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-[#1F1F1F] dark:text-[#ECECF4]">
              {displayedActiveCount}
            </span>
            <span className="text-xs text-[#999999] dark:text-[#777F90]">
              {isDemoMode ? 'simulated demo' : 'live operational'}
            </span>
          </div>
          <div className="mt-3 flex items-center justify-between text-2xs text-[#999999] dark:text-[#777F90]">
            <span>
              {isDemoMode
                ? 'Isolated synthetic scenario rollouts'
                : active_rollouts_count > 0
                ? 'Evaluating live telemetry'
                : (summary.demo_rollouts_count || 0) + (summary.historical_test_rollouts_count || 0) > 0
                ? `${summary.demo_rollouts_count || 0} demo · ${summary.historical_test_rollouts_count || 0} test isolated`
                : 'No active live rollouts'}
            </span>
            <span className="text-[#1F1F1F] dark:text-[#ECECF4] font-medium inline-flex items-center gap-0.5">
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
            ? 'border-[#E36B72]/40 dark:border-[#E36B72]/50 bg-[#FDF1F2]/40 dark:bg-[#2B171A]/30 hover:border-[#E36B72]'
            : 'border-[#E5E5E5] dark:border-[#2B3241] hover:border-[#1F1F1F]/40 dark:hover:border-white/40'
        }`}
      >
        <CardContent className="p-5">
          <div className="flex items-center justify-between text-[#777777] dark:text-[#A1A5B5] mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Needs Attention</span>
            <div
              className={`h-7 w-7 rounded-md flex items-center justify-center border ${
                isAttentionRequired
                  ? 'bg-[#FDF1F2] dark:bg-[#2D1B1E] text-[#EF727C] border-[#F4B6BA] dark:border-[#4E2228]'
                  : 'bg-[#F4F4F4] dark:bg-[#202635] text-[#59B99A] border-[#E5E5E5] dark:border-[#2B3241]'
              }`}
            >
              {isAttentionRequired ? (
                <AlertOctagon className="h-4 w-4" />
              ) : (
                <CheckCircle2 className="h-4 w-4 text-[#59B99A]" />
              )}
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span
              className={`text-2xl font-bold font-mono ${
                isAttentionRequired
                  ? 'text-[#EF727C]'
                  : 'text-[#1F1F1F] dark:text-[#ECECF4]'
              }`}
            >
              {displayedAttentionCount}
            </span>
            <span className="text-xs text-[#999999] dark:text-[#777F90]">
              {isDemoMode ? 'simulated findings' : 'live operational findings'}
            </span>
          </div>
          <div className="mt-3 flex items-center justify-between text-2xs">
            {isAttentionRequired ? (
              <div className="flex items-center gap-1.5 font-mono">
                {criticalCount > 0 && (
                  <span className="text-[#EF727C] font-semibold">
                    {criticalCount} Crit
                  </span>
                )}
                {criticalCount > 0 && warningCount > 0 && (
                  <span className="text-[#999999] dark:text-[#777F90]">·</span>
                )}
                {warningCount > 0 && (
                  <span className="text-[#E6B45C] font-semibold">
                    {warningCount} Warn
                  </span>
                )}
              </div>
            ) : (
              <span className="text-[#999999] dark:text-[#777F90] font-mono">
                {(summary.demo_attention_count || 0) > 0
                  ? `${summary.demo_attention_count} simulated demo finding(s)`
                  : 'All operational nominal'}
              </span>
            )}
            <span className="text-[#1F1F1F] dark:text-[#ECECF4] font-medium inline-flex items-center gap-0.5">
              Inspect queue <ArrowUpRight className="h-3 w-3" />
            </span>
          </div>
        </CardContent>
      </Card>

      {/* 3. Gate Assessments Card */}
      <Card
        hoverable
        onClick={() => navigate('/app/gate')}
        className="cursor-pointer border-[#E5E5E5] dark:border-[#2B3241] hover:border-[#1F1F1F]/40 dark:hover:border-white/40 transition-all"
      >
        <CardContent className="p-5">
          <div className="flex items-center justify-between text-[#777777] dark:text-[#A1A5B5] mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Gate Assessments</span>
            <div className="h-7 w-7 rounded-md bg-[#F4F4F4] dark:bg-[#202635] text-[#1F1F1F] dark:text-[#ECECF4] flex items-center justify-center border border-[#E5E5E5] dark:border-[#2B3241]">
              <ShieldCheck className="h-4 w-4" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono text-[#1F1F1F] dark:text-[#ECECF4]">
              {gate_assessments_24h_count}
            </span>
            <span className="text-xs text-[#999999] dark:text-[#777F90]">last 24h</span>
          </div>
          <div className="mt-3 flex items-center justify-between text-2xs font-mono">
            {gate_assessments_24h_count > 0 ? (
              <div className="flex items-center gap-1.5">
                <span className="text-[#59B99A]">{readyCount} Rdy</span>
                <span className="text-[#999999] dark:text-[#777F90]">·</span>
                <span className="text-[#E6B45C]">{gateWarnCount} Wrn</span>
                <span className="text-[#999999] dark:text-[#777F90]">·</span>
                <span className="text-[#EF727C]">{blockedCount} Blk</span>
              </div>
            ) : (
              <span className="text-[#999999] dark:text-[#777F90]">
                0 evaluations executed
              </span>
            )}
            <span className="text-[#1F1F1F] dark:text-[#ECECF4] font-medium inline-flex items-center gap-0.5 font-sans">
              Gate engine <ArrowUpRight className="h-3 w-3" />
            </span>
          </div>
        </CardContent>
      </Card>

      {/* 4. Monitoring Status Card */}
      <Card
        hoverable
        onClick={() => navigate('/app/settings')}
        className="cursor-pointer border-[#E5E5E5] dark:border-[#2B3241] hover:border-[#1F1F1F]/40 dark:hover:border-white/40 transition-all"
      >
        <CardContent className="p-5">
          <div className="flex items-center justify-between text-[#777777] dark:text-[#A1A5B5] mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Monitoring Health</span>
            <div className="h-7 w-7 rounded-md bg-[#F4F4F4] dark:bg-[#202635] text-[#0891B2] dark:text-[#55C6D8] flex items-center justify-center border border-[#E5E5E5] dark:border-[#2B3241]">
              <Activity className="h-4 w-4" />
            </div>
          </div>
          <div className="flex items-baseline gap-2">
            {monitoring_status === 'BOTH_CONNECTED_HEALTHY' && (
              <span className="text-sm font-semibold text-[#59B99A] flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4" /> Telemetry Active
              </span>
            )}
            {monitoring_status === 'PARTIALLY_CONFIGURED' && (
              <span className="text-sm font-semibold text-[#E6B45C] flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4" /> Setup Incomplete
              </span>
            )}
            {isUnconfigured && (
              <span className="text-sm font-semibold text-[#777777] dark:text-[#A1A5B5] flex items-center gap-1.5">
                <Circle className="h-3 w-3 text-[#999999] dark:text-[#777F90]" /> Not Configured
              </span>
            )}
            {!isUnconfigured && monitoring_status === 'ONE_UNAVAILABLE' && (
              <span className="text-sm font-semibold text-[#E6B45C] flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4" /> Degraded
              </span>
            )}
            {!isUnconfigured && monitoring_status === 'BOTH_UNAVAILABLE' && (
              <span className="text-sm font-semibold text-[#EF727C] flex items-center gap-1.5">
                <AlertOctagon className="h-4 w-4" /> {monitoring_label || 'Disconnected'}
              </span>
            )}
            {!isUnconfigured && monitoring_status === 'DEGRADED' && (
              <span className="text-sm font-semibold text-[#E6B45C] flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4" /> Degraded
              </span>
            )}
          </div>
          <div className="mt-3 flex items-center justify-between text-2xs text-[#999999] dark:text-[#777F90] font-mono">
            <div className="flex items-center gap-2">
              <span
                className={`inline-flex items-center gap-1 ${
                  isFsConnected
                    ? 'text-[#59B99A]'
                    : isFsConfigured
                    ? 'text-[#EF727C]'
                    : 'text-[#999999] dark:text-[#777F90]'
                }`}
              >
                Flagsmith: {isFsConnected ? 'OK' : isFsConfigured ? 'ERR' : 'Not set'}
              </span>
              <span className="text-[#999999] dark:text-[#777F90]">·</span>
              <span
                className={`inline-flex items-center gap-1 ${
                  isPromConnected
                    ? 'text-[#59B99A]'
                    : isPromConfigured
                    ? 'text-[#EF727C]'
                    : 'text-[#999999] dark:text-[#777F90]'
                }`}
              >
                Prom: {isPromConnected ? 'OK' : isPromConfigured ? 'ERR' : 'Not set'}
              </span>
            </div>
            <span className="text-[#1F1F1F] dark:text-[#ECECF4] font-medium inline-flex items-center gap-0.5 font-sans">
              Settings <ArrowUpRight className="h-3 w-3" />
            </span>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
