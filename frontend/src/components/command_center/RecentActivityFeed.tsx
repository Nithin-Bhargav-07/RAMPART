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
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-[#EAF1FA] text-[#477BC4] border border-[#477BC4]/30 dark:bg-[#26364B] dark:text-[#83A9E8] dark:border-[#83A9E8]/35">
          GATE
        </span>
      );
    }
    if (s.includes('guard')) {
      return (
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-[#F4F5F7] text-[#626C7A] border border-[#E1E5EB] dark:bg-[#252D38] dark:text-[#A0A8B5] dark:border-[#303946]">
          GUARD
        </span>
      );
    }
    if (s.includes('investigation')) {
      return (
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-[#FCF7ED] text-[#7D5715] border border-[#F2D79E] dark:bg-[#2C2417] dark:text-[#E6C078] dark:border-[#4D3E25]">
          INVESTIGATION
        </span>
      );
    }
    if (s.includes('rollout')) {
      return (
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-[#F4F5F7] text-[#626C7A] border border-[#E1E5EB] dark:bg-[#252D38] dark:text-[#A0A8B5] dark:border-[#303946]">
          ROLLOUT
        </span>
      );
    }
    return (
      <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-[#F4F5F7] text-[#626C7A] border border-[#E1E5EB] dark:bg-[#252D38] dark:text-[#A0A8B5] dark:border-[#303946]">
        CHRONICLE
      </span>
    );
  };

  const getEventIcon = (type: string) => {
    const s = (type || '').toLowerCase();
    if (s.includes('gate')) return <ShieldCheck className="h-3.5 w-3.5 text-[#477BC4] dark:text-[#83A9E8]" />;
    if (s.includes('guard')) return <Activity className="h-3.5 w-3.5 text-[#626C7A] dark:text-[#A0A8B5]" />;
    if (s.includes('investigation')) return <MessageSquare className="h-3.5 w-3.5 text-[#D6A34D]" />;
    if (s.includes('rollout')) return <GitBranch className="h-3.5 w-3.5 text-[#477BC4] dark:text-[#83A9E8]" />;
    return <ScrollText className="h-3.5 w-3.5 text-[#8992A0] dark:text-[#737E8D]" />;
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
    <Card className="border-[#E1E5EB] dark:border-[#303946] h-full flex flex-col">
      <CardHeader className="border-b border-[#E1E5EB] dark:border-[#303946] flex-shrink-0">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-base flex items-center gap-2">
              <ScrollText className="h-4 w-4 text-[#626C7A] dark:text-[#A0A8B5]" />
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
            className="text-xs text-[#477BC4] dark:text-[#83A9E8] hover:text-[#356BAF] dark:hover:text-[#9AB9ED] p-1"
          >
            Audit Log <ExternalLink className="h-3 w-3 ml-1" />
          </Button>
        </div>
      </CardHeader>

      <CardContent className="p-0 flex-1 overflow-y-auto max-h-[460px]">
        {isLoading ? (
          <div className="p-6 text-center text-xs text-[#8992A0] dark:text-[#737E8D] animate-pulse">
            Loading Chronicle audit events...
          </div>
        ) : activities.length === 0 ? (
          <EmptyState
            icon={<Clock className="h-6 w-6 text-[#8992A0] dark:text-[#737E8D]" />}
            title="No Recent Chronicle Activity"
            description="Audit events, Gate evaluations, and Guard telemetry transitions will appear here as rollouts progress."
            className="py-10"
          />
        ) : (
          <div className="divide-y divide-[#E1E5EB] dark:divide-[#303946]">
            {activities.map((item) => (
              <div
                key={item.event_id}
                className="p-3.5 hover:bg-[#F9FAFB] dark:hover:bg-[#252D38]/50 transition-colors flex items-start gap-3"
              >
                <div className="mt-0.5 h-6 w-6 rounded bg-[#F4F5F7] dark:bg-[#252D38] flex items-center justify-center flex-shrink-0">
                  {getEventIcon(item.event_type)}
                </div>

                <div className="flex-1 min-w-0 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      {getComponentBadge(item.event_type)}
                      <span className="text-2xs font-mono text-[#8992A0] dark:text-[#737E8D]">
                        {item.event_type}
                      </span>
                    </div>
                    <span className="text-3xs font-mono text-[#8992A0] dark:text-[#737E8D] whitespace-nowrap">
                      {formatTimeAgo(item.timestamp)}
                    </span>
                  </div>

                  <p className="text-xs text-[#202630] dark:text-[#F1F3F6] line-clamp-2">
                    {item.description}
                  </p>

                  <div className="flex items-center justify-between text-3xs font-mono text-[#8992A0] dark:text-[#737E8D] pt-0.5">
                    <span>
                      Actor:{' '}
                      <strong className="text-[#626C7A] dark:text-[#A0A8B5]">
                        {item.actor_username ? `@${item.actor_username}` : 'system'}
                      </strong>
                    </span>

                    {item.rollout_id && (
                      <button
                        type="button"
                        onClick={() => navigate(`/app/rollouts/${item.rollout_id}`)}
                        className="text-[#477BC4] dark:text-[#83A9E8] hover:underline inline-flex items-center gap-0.5"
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
