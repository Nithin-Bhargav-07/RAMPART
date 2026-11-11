import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Cpu,
  Activity,
  Database,
  CheckCircle2,
  AlertOctagon,
  ArrowRight,
  Sliders,
  Circle,
} from 'lucide-react';
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  Button,
} from '../ui';
import type { MonitoringIntegrationHealth } from '../../types/domain';

interface IntegrationHealthCardsProps {
  flagsmithHealth?: MonitoringIntegrationHealth | null;
  prometheusHealth?: MonitoringIntegrationHealth | null;
  dbConnected: boolean | null;
  systemVersion: string;
}

export const IntegrationHealthCards: React.FC<IntegrationHealthCardsProps> = ({
  flagsmithHealth,
  prometheusHealth,
  dbConnected,
  systemVersion,
}) => {
  const navigate = useNavigate();

  const formatTimeAgo = (timestamp?: string | null): string => {
    if (!timestamp) return 'Unavailable';
    const date = new Date(timestamp);
    if (isNaN(date.getTime())) return 'Unavailable';
    const now = new Date();
    const diffSec = Math.floor((now.getTime() - date.getTime()) / 1000);
    if (diffSec < 60) return `${Math.max(0, diffSec)}s ago`;
    const diffMin = Math.floor(diffSec / 60);
    if (diffMin < 60) return `${diffMin}m ago`;
    const diffHrs = Math.floor(diffMin / 60);
    if (diffHrs < 24) return `${diffHrs}h ago`;
    return date.toLocaleDateString();
  };

  const isFsConfigured = Boolean(flagsmithHealth?.is_configured);
  const isFsConnected = Boolean(flagsmithHealth?.is_connected);

  const isPromConfigured = Boolean(prometheusHealth?.is_configured);
  const isPromConnected = Boolean(prometheusHealth?.is_connected);

  return (
    <Card className="border-stone-200 dark:border-brand-slate-border h-full flex flex-col">
      <CardHeader className="border-b border-stone-200/80 dark:border-brand-slate-border/80 flex-shrink-0">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-base flex items-center gap-2">
              <Sliders className="h-4 w-4 text-brand-teal" />
              Integration & Backing Store Health
            </CardTitle>
            <CardDescription className="mt-0.5">
              Live status of upstream feature management, metrics store, and database.
            </CardDescription>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate('/app/settings')}
            className="text-xs text-brand-teal dark:text-teal-400 hover:text-brand-teal-dark p-1"
          >
            Settings <ArrowRight className="h-3 w-3 ml-1" />
          </Button>
        </div>
      </CardHeader>

      <CardContent className="p-4 space-y-3 flex-1 overflow-y-auto">
        {/* Flagsmith Card */}
        <div className="p-3.5 rounded-lg border border-stone-200 dark:border-brand-slate-border bg-stone-50/50 dark:bg-brand-slate-shell/40 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="h-7 w-7 rounded bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 flex items-center justify-center border border-stone-200 dark:border-slate-700">
                <Cpu className="h-4 w-4 text-brand-teal" />
              </div>
              <div>
                <span className="text-xs font-semibold text-stone-900 dark:text-stone-100 block">
                  Flagsmith Management API
                </span>
                <span className="text-3xs font-mono text-stone-400 block">
                  Feature Flags & Allocations
                </span>
              </div>
            </div>

            {isFsConnected ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 inline-flex items-center gap-1">
                <CheckCircle2 className="h-3 w-3 text-emerald-600 dark:text-emerald-400" /> CONNECTED
              </span>
            ) : isFsConfigured ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300 border border-rose-200 dark:border-rose-800 inline-flex items-center gap-1">
                <AlertOctagon className="h-3 w-3 text-rose-600 dark:text-rose-400" /> DISCONNECTED
              </span>
            ) : (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-stone-100 text-stone-600 dark:bg-slate-800 dark:text-slate-400 border border-stone-200 dark:border-slate-700 inline-flex items-center gap-1">
                <Circle className="h-2.5 w-2.5 text-stone-400 dark:text-slate-500" /> NOT CONFIGURED
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 gap-2 text-2xs font-mono text-stone-600 dark:text-stone-400 pt-1 border-t border-stone-200/60 dark:border-brand-slate-border/60">
            <div>
              <span className="text-stone-400 block text-3xs">Target Context:</span>
              <span className="text-stone-800 dark:text-stone-200 font-semibold truncate block">
                {flagsmithHealth?.target_info || 'Not selected'}
              </span>
            </div>
            <div>
              <span className="text-stone-400 block text-3xs">Last Snapshot:</span>
              <span className="text-stone-800 dark:text-stone-200 block">
                {isFsConfigured ? formatTimeAgo(flagsmithHealth?.last_activity_at) : 'Unavailable'}
              </span>
            </div>
          </div>
        </div>

        {/* Prometheus Card */}
        <div className="p-3.5 rounded-lg border border-stone-200 dark:border-brand-slate-border bg-stone-50/50 dark:bg-brand-slate-shell/40 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="h-7 w-7 rounded bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 flex items-center justify-center border border-stone-200 dark:border-slate-700">
                <Activity className="h-4 w-4 text-brand-teal" />
              </div>
              <div>
                <span className="text-xs font-semibold text-stone-900 dark:text-stone-100 block">
                  Prometheus Telemetry
                </span>
                <span className="text-3xs font-mono text-stone-400 block">
                  PromQL Sliding Window Queries
                </span>
              </div>
            </div>

            {isPromConnected ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 inline-flex items-center gap-1">
                <CheckCircle2 className="h-3 w-3 text-emerald-600 dark:text-emerald-400" /> CONNECTED
              </span>
            ) : isPromConfigured ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300 border border-rose-200 dark:border-rose-800 inline-flex items-center gap-1">
                <AlertOctagon className="h-3 w-3 text-rose-600 dark:text-rose-400" /> UNREACHABLE
              </span>
            ) : (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-stone-100 text-stone-600 dark:bg-slate-800 dark:text-slate-400 border border-stone-200 dark:border-slate-700 inline-flex items-center gap-1">
                <Circle className="h-2.5 w-2.5 text-stone-400 dark:text-slate-500" /> NOT CONFIGURED
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 gap-2 text-2xs font-mono text-stone-600 dark:text-stone-400 pt-1 border-t border-stone-200/60 dark:border-brand-slate-border/60">
            <div>
              <span className="text-stone-400 block text-3xs">Engine Status:</span>
              <span className="text-stone-800 dark:text-stone-200 block truncate">
                {isPromConfigured ? prometheusHealth?.status || 'Configured' : 'Not configured'}
              </span>
            </div>
            <div>
              <span className="text-stone-400 block text-3xs">Telemetry Evidence:</span>
              <span className="text-stone-800 dark:text-stone-200 block">
                {isPromConnected
                  ? prometheusHealth?.has_trusted_evidence
                    ? 'Available'
                    : 'Insufficient evidence'
                  : 'Unavailable'}
              </span>
            </div>
          </div>
        </div>

        {/* Database & Application Service Card */}
        <div className="p-3.5 rounded-lg border border-stone-200 dark:border-brand-slate-border bg-stone-50/50 dark:bg-brand-slate-shell/40 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="h-7 w-7 rounded bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 flex items-center justify-center border border-stone-200 dark:border-slate-700">
                <Database className="h-4 w-4 text-brand-teal" />
              </div>
              <div>
                <span className="text-xs font-semibold text-stone-900 dark:text-stone-100 block">
                  Application ACID Store
                </span>
                <span className="text-3xs font-mono text-stone-400 block">
                  Alembic Migrated DB · RAMPART v{systemVersion}
                </span>
              </div>
            </div>

            {dbConnected ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 inline-flex items-center gap-1">
                <CheckCircle2 className="h-3 w-3 text-emerald-600 dark:text-emerald-400" /> CONNECTED
              </span>
            ) : (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300 border border-rose-200 dark:border-rose-800 inline-flex items-center gap-1">
                <AlertOctagon className="h-3 w-3 text-rose-600 dark:text-rose-400" /> DISCONNECTED
              </span>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
