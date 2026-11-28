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
    <Card className="border-[#E5E5E5] dark:border-[#2B3241] h-full flex flex-col">
      <CardHeader className="border-b border-[#E5E5E5] dark:border-[#2B3241] flex-shrink-0">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-base flex items-center gap-2">
              <Sliders className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4]" />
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
            className="text-xs text-[#1F1F1F] dark:text-[#ECECF4] hover:underline p-1"
          >
            Settings <ArrowRight className="h-3 w-3 ml-1" />
          </Button>
        </div>
      </CardHeader>

      <CardContent className="p-4 space-y-3 flex-1 overflow-y-auto">
        {/* Flagsmith Card */}
        <div className="p-3.5 rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] bg-[#F4F4F4] dark:bg-[#202635]/60 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="h-7 w-7 rounded bg-[#F4F4F4] dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] flex items-center justify-center border border-[#E5E5E5] dark:border-[#2B3241]">
                <Cpu className="h-4 w-4" />
              </div>
              <div>
                <span className="text-xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4] block">
                  Flagsmith Management API
                </span>
                <span className="text-3xs font-mono text-[#999999] dark:text-[#777F90] block">
                  Feature Flags & Allocations
                </span>
              </div>
            </div>

            {isFsConnected ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#EBF6F1] text-[#245942] border border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437] inline-flex items-center gap-1">
                <CheckCircle2 className="h-3 w-3 text-[#59B99A]" /> CONNECTED
              </span>
            ) : isFsConfigured ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#FDF1F2] text-[#8B2127] border border-[#F4B6BA] dark:bg-[#2B171A] dark:text-[#EF727C] dark:border-[#4E2228] inline-flex items-center gap-1">
                <AlertOctagon className="h-3 w-3 text-[#EF727C]" /> DISCONNECTED
              </span>
            ) : (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#F4F4F4] text-[#777777] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241] inline-flex items-center gap-1">
                <Circle className="h-2.5 w-2.5 text-[#999999] dark:text-[#777F90]" /> NOT CONFIGURED
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 gap-2 text-2xs font-mono text-[#777777] dark:text-[#A1A5B5] pt-1 border-t border-[#E5E5E5] dark:border-[#2B3241]">
            <div>
              <span className="text-[#999999] dark:text-[#777F90] block text-3xs">Target Context:</span>
              <span className="text-[#1F1F1F] dark:text-[#ECECF4] font-semibold truncate block">
                {flagsmithHealth?.target_info || 'Not selected'}
              </span>
            </div>
            <div>
              <span className="text-[#999999] dark:text-[#777F90] block text-3xs">Last Snapshot:</span>
              <span className="text-[#1F1F1F] dark:text-[#ECECF4] block">
                {isFsConfigured ? formatTimeAgo(flagsmithHealth?.last_activity_at) : 'Unavailable'}
              </span>
            </div>
          </div>

          {isFsConfigured && (
            <div className="pt-1">
              {flagsmithHealth?.latest_snapshot_provenance === 'FLAGSMITH_LIVE' ? (
                <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#EBF6F1] text-[#245942] border border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437] inline-flex items-center gap-1">
                  <CheckCircle2 className="h-3 w-3 text-[#59B99A]" /> LIVE SNAPSHOT
                </span>
              ) : (
                <span
                  className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#FFF8E6] text-[#8C6D1F] border border-[#FFE699] dark:bg-[#282216] dark:text-[#E6B45C] dark:border-[#463923] inline-flex items-center gap-1"
                  title="The latest configuration snapshot is not verified against live Flagsmith. Gate and rollout creation treat it as non-production evidence."
                >
                  <AlertOctagon className="h-3 w-3" />
                  {flagsmithHealth?.latest_snapshot_provenance === 'SYNTHETIC_FIXTURE'
                    ? 'SYNTHETIC FIXTURE'
                    : 'NO LIVE SNAPSHOT'}
                </span>
              )}
            </div>
          )}
        </div>

        {/* Prometheus Card */}
        <div className="p-3.5 rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] bg-[#F4F4F4] dark:bg-[#202635]/60 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="h-7 w-7 rounded bg-[#F4F4F4] dark:bg-[#191E29] text-[#0891B2] dark:text-[#55C6D8] flex items-center justify-center border border-[#E5E5E5] dark:border-[#2B3241]">
                <Activity className="h-4 w-4" />
              </div>
              <div>
                <span className="text-xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4] block">
                  Prometheus Telemetry
                </span>
                <span className="text-3xs font-mono text-[#999999] dark:text-[#777F90] block">
                  PromQL Sliding Window Queries
                </span>
              </div>
            </div>

            {isPromConnected ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#EBF6F1] text-[#245942] border border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437] inline-flex items-center gap-1">
                <CheckCircle2 className="h-3 w-3 text-[#59B99A]" /> CONNECTED
              </span>
            ) : isPromConfigured ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#FDF1F2] text-[#8B2127] border border-[#F4B6BA] dark:bg-[#2B171A] dark:text-[#EF727C] dark:border-[#4E2228] inline-flex items-center gap-1">
                <AlertOctagon className="h-3 w-3 text-[#EF727C]" /> UNREACHABLE
              </span>
            ) : (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#F4F4F4] text-[#777777] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241] inline-flex items-center gap-1">
                <Circle className="h-2.5 w-2.5 text-[#999999] dark:text-[#777F90]" /> NOT CONFIGURED
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 gap-2 text-2xs font-mono text-[#777777] dark:text-[#A1A5B5] pt-1 border-t border-[#E5E5E5] dark:border-[#2B3241]">
            <div>
              <span className="text-[#999999] dark:text-[#777F90] block text-3xs">Engine Status:</span>
              <span className="text-[#1F1F1F] dark:text-[#ECECF4] block truncate">
                {isPromConfigured ? prometheusHealth?.status || 'Configured' : 'Not configured'}
              </span>
            </div>
            <div>
              <span className="text-[#999999] dark:text-[#777F90] block text-3xs">Telemetry Evidence:</span>
              <span className="text-[#1F1F1F] dark:text-[#ECECF4] block">
                {isPromConnected
                  ? prometheusHealth?.has_trusted_evidence
                    ? 'Available'
                    : 'Insufficient evidence'
                  : prometheusHealth === null
                  ? 'Checking...'
                  : 'Unavailable'}
              </span>
            </div>
          </div>
        </div>

        {/* Database & Application Service Card */}
        <div className="p-3.5 rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] bg-[#F4F4F4] dark:bg-[#202635]/60 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="h-7 w-7 rounded bg-[#F4F4F4] dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] flex items-center justify-center border border-[#E5E5E5] dark:border-[#2B3241]">
                <Database className="h-4 w-4" />
              </div>
              <div>
                <span className="text-xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4] block">
                  Application ACID Store
                </span>
                <span className="text-3xs font-mono text-[#999999] dark:text-[#777F90] block">
                  Alembic Migrated DB · RAMPART v{systemVersion}
                </span>
              </div>
            </div>

            {dbConnected === true ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#EBF6F1] text-[#245942] border border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437] inline-flex items-center gap-1">
                <CheckCircle2 className="h-3 w-3 text-[#59B99A]" /> CONNECTED
              </span>
            ) : dbConnected === false ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#FDF1F2] text-[#8B2127] border border-[#F4B6BA] dark:bg-[#2B171A] dark:text-[#EF727C] dark:border-[#4E2228] inline-flex items-center gap-1">
                <AlertOctagon className="h-3 w-3 text-rose-600 dark:text-rose-400" /> DISCONNECTED
              </span>
            ) : (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#F4F4F4] text-[#777777] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241] inline-flex items-center gap-1">
                <Circle className="h-2.5 w-2.5 text-[#999999] dark:text-[#777F90]" /> CHECKING
              </span>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
