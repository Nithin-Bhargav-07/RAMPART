import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  RefreshCw,
  GitBranch,
  Sliders,
  AlertCircle,
  ShieldAlert,
  Presentation,
} from 'lucide-react';
import { PageHeader, Button, StatusBadge } from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import { useDemo } from '../../context/DemoContext';
import { getHealth, getReadiness } from '../../api/health';
import * as ccApi from '../../api/commandCenter';
import * as rolloutApi from '../../api/rollouts';
import * as invApi from '../../api/investigations';
import type {
  CommandCenterSummaryResponse,
  AttentionQueueItem,
  CommandCenterActivityItem,
  RecommendedActionItem,
  RolloutSummary,
  AssigneeUser,
} from '../../types/domain';
import { SummaryCards } from '../../components/command_center/SummaryCards';
import { OnboardingBanner } from '../../components/command_center/OnboardingBanner';
import { AttentionQueue } from '../../components/command_center/AttentionQueue';
import { RolloutsTable } from '../../components/command_center/RolloutsTable';
import { RecommendedActions } from '../../components/command_center/RecommendedActions';
import { RecentActivityFeed } from '../../components/command_center/RecentActivityFeed';
import { IntegrationHealthCards } from '../../components/command_center/IntegrationHealthCards';

export const OverviewPage: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { demoStatus, openManager } = useDemo();
  const userRole = user?.role || 'DEVELOPER';

  // Section references for in-page navigation from summary cards
  const attentionQueueRef = useRef<HTMLDivElement>(null);
  const rolloutsTableRef = useRef<HTMLDivElement>(null);

  // State
  const [summary, setSummary] = useState<CommandCenterSummaryResponse | null>(null);
  const [attentionItems, setAttentionItems] = useState<AttentionQueueItem[]>([]);
  const [activities, setActivities] = useState<CommandCenterActivityItem[]>([]);
  const [recommendations, setRecommendations] = useState<RecommendedActionItem[]>([]);
  const [rollouts, setRollouts] = useState<RolloutSummary[]>([]);
  const [assignees, setAssignees] = useState<AssigneeUser[]>([]);

  const [dbConnected, setDbConnected] = useState<boolean | null>(null);
  const [systemVersion, setSystemVersion] = useState<string>('0.1.0');
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchAllData = useCallback(async (silent = false) => {
    if (!silent) setIsRefreshing(true);
    setError(null);

    try {
      const [
        summaryRes,
        queueRes,
        activityRes,
        recRes,
        rolloutsRes,
        healthRes,
        readinessRes,
      ] = await Promise.all([
        ccApi.getCommandCenterSummary().catch((e) => {
          console.warn('Failed to load command center summary:', e);
          return null;
        }),
        ccApi.getAttentionQueue().catch((e) => {
          console.warn('Failed to load attention queue:', e);
          return [];
        }),
        ccApi.getActivityFeed(24).catch((e) => {
          console.warn('Failed to load activity feed:', e);
          return [];
        }),
        ccApi.getRecommendedActions().catch((e) => {
          console.warn('Failed to load recommendations:', e);
          return [];
        }),
        rolloutApi.listRollouts().catch((e) => {
          console.warn('Failed to list rollouts:', e);
          return [];
        }),
        getHealth().catch(() => null),
        getReadiness().catch(() => null),
      ]);

      if (summaryRes) setSummary(summaryRes);
      setAttentionItems(queueRes || []);
      setActivities(activityRes || []);
      setRecommendations(recRes || []);
      setRollouts(rolloutsRes || []);

      if (healthRes?.version) setSystemVersion(healthRes.version);
      if (readinessRes) setDbConnected(readinessRes.database === 'connected');

      // Load eligible assignees if operator/admin
      if (userRole === 'ADMIN' || userRole === 'OPERATOR') {
        invApi.listEligibleAssignees().then(setAssignees).catch(() => {});
      }

      setLastUpdated(new Date());
    } catch (err) {
      console.error('Command center data fetch error:', err);
      setError(err instanceof Error ? err.message : 'Failed to fetch operational data.');
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  }, [userRole]);

  useEffect(() => {
    fetchAllData();

    // 30-second background polling for operational overview
    const interval = setInterval(() => {
      fetchAllData(true);
    }, 30000);

    return () => clearInterval(interval);
  }, [fetchAllData]);

  const handleManualRefresh = () => {
    fetchAllData(false);
  };

  const scrollToAttentionQueue = () => {
    attentionQueueRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const scrollToRolloutsTable = () => {
    rolloutsTableRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const formatLastUpdatedTime = () => {
    if (!lastUpdated) return 'Never';
    return lastUpdated.toLocaleTimeString();
  };

  return (
    <div className="space-y-6">
      {/* Section A: Header */}
      <PageHeader
        title="Command Center"
        description="Operational overview of rollouts, risks and monitoring health."
        badge={
          <div className="flex items-center gap-2">
            {dbConnected === false ? (
              <StatusBadge status="CRITICAL" label="DATABASE DISCONNECTED" />
            ) : summary?.needs_attention_count && summary.needs_attention_count > 0 ? (
              <span className="px-2 py-0.5 text-xs font-mono font-semibold rounded-full bg-[#FDF1F2] text-[#8B2127] dark:bg-[#2D1B1E] dark:text-[#F09B9F] border border-[#F4B6BA] dark:border-[#4F2B30] inline-flex items-center gap-1">
                <ShieldAlert className="h-3 w-3 text-[#E36B72]" /> {summary.needs_attention_count} ATTENTION REQUIRED
              </span>
            ) : summary?.monitoring_status === 'BOTH_CONNECTED_HEALTHY' ? (
              <StatusBadge status="HEALTHY" label="MONITORING ACTIVE" />
            ) : summary?.monitoring_status === 'PARTIALLY_CONFIGURED' ? (
              <StatusBadge status="WARNING" label="SETUP INCOMPLETE" />
            ) : (
              <span className="px-2.5 py-0.5 text-2xs font-mono font-semibold uppercase tracking-wider rounded-full bg-[#F4F5F7] text-[#626C7A] dark:bg-[#202635] dark:text-[#A1A5B5] border border-[#E1E5EB] dark:border-[#2B3241]">
                INTEGRATIONS NOT CONFIGURED
              </span>
            )}
          </div>
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <div className="text-2xs font-mono text-[#8992A0] dark:text-[#777F90] mr-1 hidden sm:block">
              Updated: {formatLastUpdatedTime()}
            </div>

            <Button
              variant="outline"
              size="sm"
              onClick={handleManualRefresh}
              isLoading={isRefreshing}
              leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
              title="Refresh operational telemetry and findings"
            >
              Refresh
            </Button>

            <Button
              variant="outline"
              size="sm"
              leftIcon={<Presentation className="h-4 w-4" />}
              onClick={openManager}
              data-testid="open-demo-manager-btn"
            >
              {demoStatus?.active ? 'Demo Scenarios' : 'Demo Mode'}
            </Button>

            <Button
              variant="outline"
              size="sm"
              leftIcon={<Sliders className="h-4 w-4" />}
              onClick={() => navigate('/app/settings')}
            >
              Settings
            </Button>

            <Button
              variant="primary"
              size="sm"
              leftIcon={<GitBranch className="h-4 w-4" />}
              onClick={() => navigate('/app/rollouts')}
            >
              Manage Rollouts
            </Button>
          </div>
        }
      />

      {/* Global Error Banner if API failed */}
      {error && (
        <div className="p-4 rounded-lg bg-[#FDF1F2] dark:bg-[#2D1B1E] border border-[#F4B6BA] dark:border-[#4F2B30] text-xs text-[#8B2127] dark:text-[#F09B9F] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 flex-shrink-0" />
            <span>Failed to sync live operational telemetry: {error}</span>
          </div>
          <Button variant="outline" size="sm" onClick={handleManualRefresh}>
            Retry
          </Button>
        </div>
      )}

      {/* First-time Onboarding / Connection Banner */}
      <OnboardingBanner summary={summary} rolloutsCount={rollouts.length} />

      {/* Section B: Operational Summary (4 Compact Cards) */}
      <SummaryCards
        summary={summary}
        isLoading={isLoading}
        onFilterActiveRollouts={scrollToRolloutsTable}
        onFilterAttention={scrollToAttentionQueue}
      />

      {/* Section C: Attention Queue (Primary Operational Surface) */}
      <div ref={attentionQueueRef} id="attention-queue">
        <AttentionQueue
          items={attentionItems}
          isLoading={isLoading}
          userRole={userRole}
          assignees={assignees}
          onRefresh={fetchAllData}
        />
      </div>

      {/* Section D: Active Rollouts Section (Tabs: Active vs Completed) */}
      <div ref={rolloutsTableRef} id="active-rollouts">
        <RolloutsTable
          rollouts={rollouts}
          isLoading={isLoading}
          userRole={userRole}
          onRefresh={fetchAllData}
          defaultTab="active"
        />
      </div>

      {/* Section E: Recommended Actions */}
      <RecommendedActions
        actions={recommendations}
        isLoading={isLoading}
        userRole={userRole}
        onRefresh={fetchAllData}
      />

      {/* Section F & G: Recent Activity Feed & Integration Health (2-Column Grid) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-stretch">
        {/* Left Column: Recent Activity Feed */}
        <RecentActivityFeed
          activities={activities}
          isLoading={isLoading}
          onRefresh={fetchAllData}
        />

        {/* Right Column: Integration Health Cards */}
        <IntegrationHealthCards
          flagsmithHealth={summary?.flagsmith_health || null}
          prometheusHealth={summary?.prometheus_health || null}
          dbConnected={dbConnected}
          systemVersion={systemVersion}
        />
      </div>
    </div>
  );
};
