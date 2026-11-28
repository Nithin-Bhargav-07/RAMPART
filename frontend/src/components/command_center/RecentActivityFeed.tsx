import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Clock,
  ScrollText,
  ShieldCheck,
  Activity,
  GitBranch,
  ExternalLink,
  MessageSquare,
} from 'lucide-react';
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  EmptyState,
  Button,
} from '../ui';
import type { CommandCenterActivityItem } from '../../types/domain';

interface RecentActivityFeedProps {
  activities: CommandCenterActivityItem[];
  isLoading: boolean;
  onRefresh?: () => void;
}

export const RecentActivityFeed: React.FC<RecentActivityFeedProps> = ({
  activities,
  isLoading,
}) => {
  const navigate = useNavigate();

  const getComponentBadge = (type: string) => {
    const s = (type || '').toLowerCase();
    if (s.includes('gate')) {
      return (
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-[#F6F7ED] text-[#1F1F1F] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#ECECF4] dark:border-[#2B3241]">
          GATE
        </span>
      );
    }
    if (s.includes('guard')) {
      return (
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-[#F4F4F4] text-[#777777] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]">
          GUARD
        </span>
      );
    }
    if (s.includes('investigation')) {
      return (
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-[#FCF7ED] text-[#7D5715] border border-[#F2D79E] dark:bg-[#282216] dark:text-[#E6B45C] dark:border-[#463923]">
          INVESTIGATION
        </span>
      );
    }
    if (s.includes('rollout')) {
      return (
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-[#F4F4F4] text-[#777777] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]">
          ROLLOUT
        </span>
      );
    }
    return (
      <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-[#F4F4F4] text-[#777777] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]">
        CHRONICLE
      </span>
    );
  };

  const getEventIcon = (type: string) => {
    const s = (type || '').toLowerCase();
    if (s.includes('gate')) return <ShieldCheck className="h-3.5 w-3.5 text-[#1F1F1F] dark:text-[#ECECF4]" />;
    if (s.includes('guard')) return <Activity className="h-3.5 w-3.5 text-[#777777] dark:text-[#A1A5B5]" />;
    if (s.includes('investigation')) return <MessageSquare className="h-3.5 w-3.5 text-[#E6B45C]" />;
    if (s.includes('rollout')) return <GitBranch className="h-3.5 w-3.5 text-[#1F1F1F] dark:text-[#ECECF4]" />;
    return <ScrollText className="h-3.5 w-3.5 text-[#999999] dark:text-[#777F90]" />;
  };

  const formatTimeAgo = (timestamp: string): string => {
    const date = new Date(timestamp);
    if (isNaN(date.getTime())) return '—';
    const now = new Date();
    const diffSec = Math.floor((now.getTime() - date.getTime()) / 1000);
    if (diffSec < 60) return `${Math.max(0, diffSec)}s ago`;
    const diffMin = Math.floor(diffSec / 60);
    if (diffMin < 60) return `${diffMin}m ago`;
    const diffHrs = Math.floor(diffMin / 60);
    if (diffHrs < 24) return `${diffHrs}h ago`;
    return date.toLocaleDateString();
  };

  return (
    <Card className="border-[#E5E5E5] dark:border-[#2B3241] h-full flex flex-col">
      <CardHeader className="border-b border-[#E5E5E5] dark:border-[#2B3241] flex-shrink-0">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-base flex items-center gap-2">
              <ScrollText className="h-4 w-4 text-[#777777] dark:text-[#A1A5B5]" />
              Recent Chronicle Audit Activity
            </CardTitle>
            <CardDescription className="mt-0.5">
              Cryptographically verified audit events from the last 24 hours.
            </CardDescription>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate('/app/chronicle')}
            className="text-xs text-[#1F1F1F] dark:text-[#ECECF4] hover:underline p-1"
          >
            Audit Log <ExternalLink className="h-3 w-3 ml-1" />
          </Button>
        </div>
      </CardHeader>

      <CardContent className="p-0 flex-1 overflow-y-auto max-h-[460px]">
        {isLoading ? (
          <div className="p-6 text-center text-xs text-[#999999] dark:text-[#777F90] animate-pulse">
            Loading Chronicle audit events...
          </div>
        ) : activities.length === 0 ? (
          <EmptyState
            icon={<Clock className="h-6 w-6 text-[#999999] dark:text-[#777F90]" />}
            title="No Recent Chronicle Activity"
            description="Audit events, Gate evaluations, and Guard telemetry transitions will appear here as rollouts progress."
            className="py-10"
          />
        ) : (
          <div className="divide-y divide-[#E1E5EB] dark:divide-[#2B3241]">
            {activities.map((item) => (
              <div
                key={item.event_id}
                className="p-3.5 hover:bg-[#F4F4F4] dark:hover:bg-[#202635]/50 transition-colors flex items-start gap-3"
              >
                <div className="mt-0.5 h-6 w-6 rounded bg-[#F4F4F4] dark:bg-[#202635] flex items-center justify-center flex-shrink-0">
                  {getEventIcon(item.event_type)}
                </div>

                <div className="flex-1 min-w-0 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      {getComponentBadge(item.event_type)}
                      <span className="text-2xs font-mono text-[#999999] dark:text-[#777F90]">
                        {item.event_type}
                      </span>
                    </div>
                    <span className="text-3xs font-mono text-[#999999] dark:text-[#777F90] whitespace-nowrap">
                      {formatTimeAgo(item.timestamp)}
                    </span>
                  </div>

                  <p className="text-xs text-[#1F1F1F] dark:text-[#ECECF4] line-clamp-2">
                    {item.description}
                  </p>

                  <div className="flex items-center justify-between text-3xs font-mono text-[#999999] dark:text-[#777F90] pt-0.5">
                    <span>
                      Actor:{' '}
                      <strong className="text-[#777777] dark:text-[#A1A5B5]">
                        {item.actor_username ? `@${item.actor_username}` : 'system'}
                      </strong>
                    </span>

                    {item.rollout_id && (
                      <button
                        type="button"
                        onClick={() => navigate(`/app/rollouts/${item.rollout_id}`)}
                        className="text-[#1F1F1F] dark:text-[#ECECF4] hover:underline inline-flex items-center gap-0.5"
                      >
                        {item.feature_name || 'Rollout'} ({item.rollout_id.slice(0, 6)})
                        <ExternalLink className="h-2.5 w-2.5" />
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};
