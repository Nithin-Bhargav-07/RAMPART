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
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-teal-50 text-teal-800 border border-teal-200 dark:bg-teal-950/60 dark:text-teal-300 dark:border-teal-800">
          GATE
        </span>
      );
    }
    if (s.includes('guard')) {
      return (
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-stone-100 text-stone-700 border border-stone-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700">
          GUARD
        </span>
      );
    }
    if (s.includes('investigation')) {
      return (
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-amber-50 text-amber-800 border border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800">
          INVESTIGATION
        </span>
      );
    }
    if (s.includes('rollout')) {
      return (
        <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-stone-100 text-stone-700 border border-stone-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700">
          ROLLOUT
        </span>
      );
    }
    return (
      <span className="px-1.5 py-0.5 rounded text-3xs font-mono font-semibold bg-stone-100 text-stone-700 border border-stone-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700">
        CHRONICLE
      </span>
    );
  };

  const getEventIcon = (type: string) => {
    const s = (type || '').toLowerCase();
    if (s.includes('gate')) return <ShieldCheck className="h-3.5 w-3.5 text-brand-teal" />;
    if (s.includes('guard')) return <Activity className="h-3.5 w-3.5 text-stone-600 dark:text-stone-300" />;
    if (s.includes('investigation')) return <MessageSquare className="h-3.5 w-3.5 text-amber-600 dark:text-amber-400" />;
    if (s.includes('rollout')) return <GitBranch className="h-3.5 w-3.5 text-brand-teal" />;
    return <ScrollText className="h-3.5 w-3.5 text-stone-400" />;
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
    <Card className="border-stone-200 dark:border-brand-slate-border h-full flex flex-col">
      <CardHeader className="border-b border-stone-200/80 dark:border-brand-slate-border/80 flex-shrink-0">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-base flex items-center gap-2">
              <ScrollText className="h-4 w-4 text-stone-600 dark:text-stone-300" />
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
            className="text-xs text-brand-teal dark:text-teal-400 hover:text-brand-teal-dark p-1"
          >
            Audit Log <ExternalLink className="h-3 w-3 ml-1" />
          </Button>
        </div>
      </CardHeader>

      <CardContent className="p-0 flex-1 overflow-y-auto max-h-[460px]">
        {isLoading ? (
          <div className="p-6 text-center text-xs text-stone-500 animate-pulse">
            Loading Chronicle audit events...
          </div>
        ) : activities.length === 0 ? (
          <EmptyState
            icon={<Clock className="h-6 w-6 text-stone-400 dark:text-slate-500" />}
            title="No Recent Chronicle Activity"
            description="Audit events, Gate evaluations, and Guard telemetry transitions will appear here as rollouts progress."
            className="py-10"
          />
        ) : (
          <div className="divide-y divide-stone-100 dark:divide-brand-slate-border/60">
            {activities.map((item) => (
              <div
                key={item.event_id}
                className="p-3.5 hover:bg-stone-50/50 dark:hover:bg-brand-slate-shell/40 transition-colors flex items-start gap-3"
              >
                <div className="mt-0.5 h-6 w-6 rounded bg-stone-100 dark:bg-slate-800 flex items-center justify-center flex-shrink-0">
                  {getEventIcon(item.event_type)}
                </div>

                <div className="flex-1 min-w-0 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      {getComponentBadge(item.event_type)}
                      <span className="text-2xs font-mono text-stone-500 dark:text-stone-400">
                        {item.event_type}
                      </span>
                    </div>
                    <span className="text-3xs font-mono text-stone-400 whitespace-nowrap">
                      {formatTimeAgo(item.timestamp)}
                    </span>
                  </div>

                  <p className="text-xs text-stone-800 dark:text-stone-200 line-clamp-2">
                    {item.description}
                  </p>

                  <div className="flex items-center justify-between text-3xs font-mono text-stone-400 pt-0.5">
                    <span>
                      Actor:{' '}
                      <strong className="text-stone-600 dark:text-stone-300">
                        {item.actor_username ? `@${item.actor_username}` : 'system'}
                      </strong>
                    </span>

                    {item.rollout_id && (
                      <button
                        type="button"
                        onClick={() => navigate(`/app/rollouts/${item.rollout_id}`)}
                        className="text-brand-teal dark:text-teal-400 hover:underline inline-flex items-center gap-0.5"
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
