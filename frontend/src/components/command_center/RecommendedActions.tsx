import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Sparkles,
  ArrowRight,
  AlertTriangle,
  AlertOctagon,
  Info,
  CheckCircle2,
  ShieldCheck,
  Activity,
  Sliders,
  Eye,
} from 'lucide-react';
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  Badge,
  Button,
  EmptyState,
} from '../ui';
import type { RecommendedActionItem } from '../../types/domain';

interface RecommendedActionsProps {
  actions: RecommendedActionItem[];
  isLoading: boolean;
  userRole?: string;
  onRefresh?: () => void;
}

export const RecommendedActions: React.FC<RecommendedActionsProps> = ({
  actions,
  isLoading,
  userRole = 'DEVELOPER',
}) => {
  const navigate = useNavigate();

  // Role filtering: DEVELOPER should only see developer-permitted recommendations
  const permittedActions = actions.filter((action) => {
    if (userRole === 'ADMIN') return true;
    if (userRole === 'OPERATOR') {
      return action.required_role === 'OPERATOR' || action.required_role === 'DEVELOPER';
    }
    // DEVELOPER
    return action.required_role === 'DEVELOPER';
  });

  const getActionIcon = (url: string) => {
    if (url.includes('/gate')) {
      return <ShieldCheck className="h-4 w-4 text-[#477BC4] dark:text-[#83A9E8]" />;
    }
    if (url.includes('/settings')) {
      return <Sliders className="h-4 w-4 text-[#477BC4] dark:text-[#83A9E8]" />;
    }
    if (url.includes('/guard')) {
      return <Activity className="h-4 w-4 text-[#626C7A] dark:text-[#A0A8B5]" />;
    }
    return <Eye className="h-4 w-4 text-[#626C7A] dark:text-[#A0A8B5]" />;
  };

  const getSeverityBadge = (severity: string) => {
    switch (severity) {
      case 'CRITICAL':
        return (
          <span className="px-2 py-0.5 text-2xs font-semibold rounded font-mono bg-[#FDF1F2] text-[#8B2127] dark:bg-[#2D1B1E] dark:text-[#F09B9F] border border-[#F4B6BA] dark:border-[#4F2B30] inline-flex items-center gap-1">
            <AlertOctagon className="h-3 w-3" /> CRITICAL
          </span>
        );
      case 'WARNING':
        return (
          <span className="px-2 py-0.5 text-2xs font-semibold rounded font-mono bg-[#FCF7ED] text-[#7D5715] dark:bg-[#2C2417] dark:text-[#E6C078] border border-[#F2D79E] dark:border-[#4D3E25] inline-flex items-center gap-1">
            <AlertTriangle className="h-3 w-3" /> WARNING
          </span>
        );
      default:
        return (
          <span className="px-2 py-0.5 text-2xs font-semibold rounded font-mono bg-[#F4F5F7] text-[#626C7A] dark:bg-[#252D38] dark:text-[#A0A8B5] border border-[#E1E5EB] dark:border-[#303946] inline-flex items-center gap-1">
            <Info className="h-3 w-3 text-[#8992A0] dark:text-[#737E8D]" /> INFO
          </span>
        );
    }
  };

  const handleActionClick = (action: RecommendedActionItem) => {
    if (action.action_url) {
      navigate(action.action_url);
    }
  };

  return (
    <Card className="border-[#E1E5EB] dark:border-[#303946]">
      <CardHeader className="border-b border-[#E1E5EB] dark:border-[#303946]">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-base flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[#477BC4] dark:text-[#83A9E8]" />
              Recommended Operator Actions
            </CardTitle>
            <CardDescription className="mt-0.5">
              Targeted, evidence-backed operational interventions derived from Gate pre-flight checks, Guard telemetry breaches, and integration status.
            </CardDescription>
          </div>
          {permittedActions.length > 0 && (
            <Badge variant="neutral" size="sm" className="font-mono">
              {permittedActions.length} Pending
            </Badge>
          )}
        </div>
      </CardHeader>

      <CardContent className="p-0">
        {isLoading ? (
          <div className="p-8 text-center text-xs text-stone-500 animate-pulse">
            Evaluating evidence recommendations...
          </div>
        ) : permittedActions.length === 0 ? (
          <EmptyState
            icon={<CheckCircle2 className="h-8 w-8 text-stone-400 dark:text-slate-500" />}
            title="No Interventions Required"
            description="System telemetry, gate pre-validations, and active rollouts have no pending actions."
            className="py-8"
          />
        ) : (
          <div className="divide-y divide-stone-200/80 dark:divide-brand-slate-border/80">
            {permittedActions.map((action) => (
              <div
                key={action.id}
                className="p-4 hover:bg-stone-50/40 dark:hover:bg-brand-slate-shell/30 transition-colors flex flex-col sm:flex-row sm:items-center justify-between gap-3"
              >
                <div className="flex items-start gap-3">
                  <div className="mt-0.5 h-8 w-8 rounded-lg bg-stone-100 dark:bg-slate-800 flex items-center justify-center border border-stone-200 dark:border-slate-700 flex-shrink-0">
                    {getActionIcon(action.action_url)}
                  </div>

                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-xs text-stone-900 dark:text-stone-100">
                        {action.title}
                      </span>
                      {getSeverityBadge(action.severity)}
                      {action.target && (
                        <span className="text-2xs font-mono px-1.5 py-0.2 rounded bg-stone-100 dark:bg-slate-800 text-stone-600 dark:text-stone-300">
                          {action.target}
                        </span>
                      )}
                    </div>

                    <p className="text-xs text-stone-600 dark:text-stone-400">
                      {action.reason}
                    </p>

                    {action.evidence && (
                      <p className="text-2xs font-mono text-stone-500 dark:text-stone-400 italic">
                        Evidence: {action.evidence}
                      </p>
                    )}
                  </div>
                </div>

                <div className="self-end sm:self-center flex-shrink-0">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleActionClick(action)}
                    rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
                    className="text-xs hover:border-[#477BC4] dark:hover:border-[#83A9E8] hover:text-[#477BC4] dark:hover:text-[#83A9E8]"
                  >
                    {action.action_label || 'Act Now'}
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};
