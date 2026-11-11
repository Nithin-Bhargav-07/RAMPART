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
    <Card className="border-[#E1E5EB] dark:border-[#303946] h-full flex flex-col">
      <CardHeader className="border-b border-[#E1E5EB] dark:border-[#303946] flex-shrink-0">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-base flex items-center gap-2">
              <Sliders className="h-4 w-4 text-[#477BC4] dark:text-[#83A9E8]" />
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
            className="text-xs text-[#477BC4] dark:text-[#83A9E8] hover:text-[#356BAF] dark:hover:text-[#9AB9ED] p-1"
          >
            Settings <ArrowRight className="h-3 w-3 ml-1" />
          </Button>
        </div>
      </CardHeader>

      <CardContent className="p-4 space-y-3 flex-1 overflow-y-auto">
        {/* Flagsmith Card */}
        <div className="p-3.5 rounded-lg border border-[#E1E5EB] dark:border-[#303946] bg-[#F9FAFB] dark:bg-[#252D38]/60 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="h-7 w-7 rounded bg-[#F4F5F7] dark:bg-[#202630] text-[#477BC4] dark:text-[#83A9E8] flex items-center justify-center border border-[#E1E5EB] dark:border-[#303946]">
                <Cpu className="h-4 w-4" />
              </div>
              <div>
                <span className="text-xs font-semibold text-[#202630] dark:text-[#F1F3F6] block">
                  Flagsmith Management API
                </span>
                <span className="text-3xs font-mono text-[#8992A0] dark:text-[#737E8D] block">
                  Feature Flags & Allocations
                </span>
              </div>
            </div>

            {isFsConnected ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#EBF6F1] text-[#245942] border border-[#B6DEC9] dark:bg-[#1B2B23] dark:text-[#7BCBB0] dark:border-[#2D4A3B] inline-flex items-center gap-1">
                <CheckCircle2 className="h-3 w-3 text-[#55A985]" /> CONNECTED
              </span>
            ) : isFsConfigured ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#FDF1F2] text-[#8B2127] border border-[#F4B6BA] dark:bg-[#2D1B1E] dark:text-[#F09B9F] dark:border-[#4F2B30] inline-flex items-center gap-1">
                <AlertOctagon className="h-3 w-3 text-[#E36B72]" /> DISCONNECTED
              </span>
            ) : (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#F4F5F7] text-[#626C7A] border border-[#E1E5EB] dark:bg-[#202630] dark:text-[#A0A8B5] dark:border-[#303946] inline-flex items-center gap-1">
                <Circle className="h-2.5 w-2.5 text-[#8992A0] dark:text-[#737E8D]" /> NOT CONFIGURED
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 gap-2 text-2xs font-mono text-[#626C7A] dark:text-[#A0A8B5] pt-1 border-t border-[#E1E5EB] dark:border-[#303946]">
            <div>
              <span className="text-[#8992A0] dark:text-[#737E8D] block text-3xs">Target Context:</span>
              <span className="text-[#202630] dark:text-[#F1F3F6] font-semibold truncate block">
                {flagsmithHealth?.target_info || 'Not selected'}
              </span>
            </div>
            <div>
              <span className="text-[#8992A0] dark:text-[#737E8D] block text-3xs">Last Snapshot:</span>
              <span className="text-[#202630] dark:text-[#F1F3F6] block">
                {isFsConfigured ? formatTimeAgo(flagsmithHealth?.last_activity_at) : 'Unavailable'}
              </span>
            </div>
          </div>
        </div>

        {/* Prometheus Card */}
        <div className="p-3.5 rounded-lg border border-[#E1E5EB] dark:border-[#303946] bg-[#F9FAFB] dark:bg-[#252D38]/60 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="h-7 w-7 rounded bg-[#F4F5F7] dark:bg-[#202630] text-[#477BC4] dark:text-[#83A9E8] flex items-center justify-center border border-[#E1E5EB] dark:border-[#303946]">
                <Activity className="h-4 w-4" />
              </div>
              <div>
                <span className="text-xs font-semibold text-[#202630] dark:text-[#F1F3F6] block">
                  Prometheus Telemetry
                </span>
                <span className="text-3xs font-mono text-[#8992A0] dark:text-[#737E8D] block">
                  PromQL Sliding Window Queries
                </span>
              </div>
            </div>

            {isPromConnected ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#EBF6F1] text-[#245942] border border-[#B6DEC9] dark:bg-[#1B2B23] dark:text-[#7BCBB0] dark:border-[#2D4A3B] inline-flex items-center gap-1">
                <CheckCircle2 className="h-3 w-3 text-[#55A985]" /> CONNECTED
              </span>
            ) : isPromConfigured ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#FDF1F2] text-[#8B2127] border border-[#F4B6BA] dark:bg-[#2D1B1E] dark:text-[#F09B9F] dark:border-[#4F2B30] inline-flex items-center gap-1">
                <AlertOctagon className="h-3 w-3 text-[#E36B72]" /> UNREACHABLE
              </span>
            ) : (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#F4F5F7] text-[#626C7A] border border-[#E1E5EB] dark:bg-[#202630] dark:text-[#A0A8B5] dark:border-[#303946] inline-flex items-center gap-1">
                <Circle className="h-2.5 w-2.5 text-[#8992A0] dark:text-[#737E8D]" /> NOT CONFIGURED
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 gap-2 text-2xs font-mono text-[#626C7A] dark:text-[#A0A8B5] pt-1 border-t border-[#E1E5EB] dark:border-[#303946]">
            <div>
              <span className="text-[#8992A0] dark:text-[#737E8D] block text-3xs">Engine Status:</span>
              <span className="text-[#202630] dark:text-[#F1F3F6] block truncate">
                {isPromConfigured ? prometheusHealth?.status || 'Configured' : 'Not configured'}
              </span>
            </div>
            <div>
              <span className="text-[#8992A0] dark:text-[#737E8D] block text-3xs">Telemetry Evidence:</span>
              <span className="text-[#202630] dark:text-[#F1F3F6] block">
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
        <div className="p-3.5 rounded-lg border border-[#E1E5EB] dark:border-[#303946] bg-[#F9FAFB] dark:bg-[#252D38]/60 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="h-7 w-7 rounded bg-[#F4F5F7] dark:bg-[#202630] text-[#477BC4] dark:text-[#83A9E8] flex items-center justify-center border border-[#E1E5EB] dark:border-[#303946]">
                <Database className="h-4 w-4" />
              </div>
              <div>
                <span className="text-xs font-semibold text-[#202630] dark:text-[#F1F3F6] block">
                  Application ACID Store
                </span>
                <span className="text-3xs font-mono text-[#8992A0] dark:text-[#737E8D] block">
                  Alembic Migrated DB · RAMPART v{systemVersion}
                </span>
              </div>
            </div>

            {dbConnected ? (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#EBF6F1] text-[#245942] border border-[#B6DEC9] dark:bg-[#1B2B23] dark:text-[#7BCBB0] dark:border-[#2D4A3B] inline-flex items-center gap-1">
                <CheckCircle2 className="h-3 w-3 text-[#55A985]" /> CONNECTED
              </span>
            ) : (
              <span className="px-2 py-0.5 text-3xs font-mono font-semibold rounded-full bg-[#FDF1F2] text-[#8B2127] border border-[#F4B6BA] dark:bg-[#2D1B1E] dark:text-[#F09B9F] dark:border-[#4F2B30] inline-flex items-center gap-1">
                <AlertOctagon className="h-3 w-3 text-rose-600 dark:text-rose-400" /> DISCONNECTED
              </span>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
