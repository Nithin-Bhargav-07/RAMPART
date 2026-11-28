import React, { useState, useEffect, useCallback } from 'react';
import {
  Cpu,
  Activity,
  CheckCircle2,
  AlertTriangle,
  AlertOctagon,
  RefreshCw,
  KeyRound,
  Shield,
  Copy,
  Check,
  Trash2,
} from 'lucide-react';
import {
  Badge,
  PageHeader,
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardFooter,
  Button,
  Input,
  Select,
  StatusBadge,
  ErrorBanner,
} from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import { useDemo } from '../../context/DemoContext';
import * as flagsmithApi from '../../api/flagsmith';
import * as prometheusApi from '../../api/prometheus';
import { changePassword } from '../../api/auth';
import { formatTimeAgo, getSnapshotStatus } from '../../utils/flagsmithHelpers';
import { classifyApiError } from '../../utils/safetyUtils';
import type {
  FlagsmithEnvironment,
  FlagsmithIntegrationStatus,
  FlagsmithProject,
  FlagsmithSnapshotSummary,
  PrometheusAuthType,
  PrometheusIntegrationStatus,
  PrometheusMetricMappings,
} from '../../types/domain';

const DEFAULT_PROMETHEUS_MAPPINGS: PrometheusMetricMappings = {
  evaluations_metric: 'rampart_feature_evaluations_total',
  http_requests_metric: 'rampart_http_requests_total',
  latency_bucket_metric: 'rampart_http_request_duration_seconds_bucket',
  feature_label: 'feature',
  variant_label: 'variant',
  outcome_label: 'outcome',
  error_outcome_value: 'http_error',
  success_outcome_value: 'http_success',
};

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const { demoStatus, openManager, resetScenario, exitDemo, isSwitching } = useDemo();
  const isAdmin = user?.role === 'ADMIN';

  // ── Flagsmith Integration State ──────────────────────────────────────────
  const [fsStatus, setFsStatus] = useState<FlagsmithIntegrationStatus | null>(null);
  const [latestSnapshot, setLatestSnapshot] = useState<FlagsmithSnapshotSummary | null>(null);
  const [isLoadingStatus, setIsLoadingStatus] = useState(true);

  // Form Inputs
  const [apiUrl, setApiUrl] = useState('https://api.flagsmith.com/api/v1');
  const [masterApiKey, setMasterApiKey] = useState('');

  // Project & Environment lists
  const [projects, setProjects] = useState<FlagsmithProject[]>([]);
  const [environments, setEnvironments] = useState<FlagsmithEnvironment[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<number | ''>('');
  const [selectedEnvId, setSelectedEnvId] = useState<number | ''>('');

  // Loading states
  const [isTestingConnection, setIsTestingConnection] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [isLoadingProjects, setIsLoadingProjects] = useState(false);
  const [isLoadingEnvs, setIsLoadingEnvs] = useState(false);
  const [isSavingSelection, setIsSavingSelection] = useState(false);
  const [isRefreshingSnapshot, setIsRefreshingSnapshot] = useState(false);
  const [isDisconnecting, setIsDisconnecting] = useState(false);

  // Feedback states
  const [connectionFeedback, setConnectionFeedback] = useState<{
    success: boolean;
    stage?: string;
    errorType?: string | null;
    message: string;
  } | null>(null);
  const [selectionFeedback, setSelectionFeedback] = useState<{ success: boolean; message: string } | null>(null);
  const [snapshotFeedback, setSnapshotFeedback] = useState<{ success: boolean; message: string } | null>(null);
  const [copiedFingerprint, setCopiedFingerprint] = useState(false);
  const [confirmDisconnect, setConfirmDisconnect] = useState(false);

  // ── Prometheus Form State ─────────────────────────────────────────────────
  const [promStatus, setPromStatus] = useState<PrometheusIntegrationStatus | null>(null);
  const [promUrl, setPromUrl] = useState('http://prometheus:9090');
  const [promAuthType, setPromAuthType] = useState<PrometheusAuthType>('NONE');
  const [promUsername, setPromUsername] = useState('');
  const [promPassword, setPromPassword] = useState('');
  const [promBearerToken, setPromBearerToken] = useState('');
  const [promVerifyTls, setPromVerifyTls] = useState(true);
  const [isSavingProm, setIsSavingProm] = useState(false);
  const [isTestingProm, setIsTestingProm] = useState(false);
  const [isDisconnectingProm, setIsDisconnectingProm] = useState(false);
  const [confirmPromDisconnect, setConfirmPromDisconnect] = useState(false);
  const [promFeedback, setPromFeedback] = useState<{
    success: boolean;
    message: string;
  } | null>(null);
  const [showPromMappings, setShowPromMappings] = useState(false);
  const [isSavingMappings, setIsSavingMappings] = useState(false);
  const [promMappings, setPromMappings] = useState<PrometheusMetricMappings>(
    DEFAULT_PROMETHEUS_MAPPINGS
  );

  // ── Password Change State ─────────────────────────────────────────────────
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [isUpdatingPassword, setIsUpdatingPassword] = useState(false);
  const [passwordSuccess, setPasswordSuccess] = useState(false);
  const [passwordError, setPasswordError] = useState<string | null>(null);

  // ── Data Fetching ─────────────────────────────────────────────────────────

  const loadStatusAndSnapshot = useCallback(async () => {
    try {
      setIsLoadingStatus(true);
      const statusData = await flagsmithApi.getFlagsmithStatus();
      setFsStatus(statusData);

      if (statusData.api_url) {
        setApiUrl(statusData.api_url);
      }
      if (statusData.selected_project_id) {
        setSelectedProjectId(statusData.selected_project_id);
      }
      if (statusData.selected_environment_id) {
        setSelectedEnvId(statusData.selected_environment_id);
      }

      // Fetch snapshot summary if configured
      if (statusData.is_configured) {
        try {
          const snap = await flagsmithApi.getLatestFlagsmithSnapshot();
          setLatestSnapshot(snap);
        } catch {
          // 404 is expected if no snapshot has been retrieved yet
          setLatestSnapshot(null);
        }

        // If admin and connected, populate projects
        if (isAdmin && statusData.status === 'CONNECTED') {
          try {
            setIsLoadingProjects(true);
            const pList = await flagsmithApi.listFlagsmithProjects();
            setProjects(pList);

            // If a project is selected, populate environments
            if (statusData.selected_project_id) {
              setIsLoadingEnvs(true);
              const eList = await flagsmithApi.listFlagsmithEnvironments(statusData.selected_project_id);
              setEnvironments(eList);
            }
          } catch {
            // Keep current lists
          } finally {
            setIsLoadingProjects(false);
            setIsLoadingEnvs(false);
          }
        }
      }
    } catch {
      setFsStatus({
        is_configured: false,
        status: 'UNCONFIGURED',
      });
    } finally {
      setIsLoadingStatus(false);
    }
  }, [isAdmin]);

  useEffect(() => {
    loadStatusAndSnapshot();
  }, [loadStatusAndSnapshot]);

  // ── Prometheus Status Loading ─────────────────────────────────────────────

  const loadPrometheusStatus = useCallback(async (): Promise<PrometheusIntegrationStatus | null> => {
    try {
      const status = await prometheusApi.getPrometheusStatus();
      setPromStatus(status);
      if (status.api_url) setPromUrl(status.api_url);
      if (status.auth_type === 'NONE' || status.auth_type === 'BASIC' || status.auth_type === 'BEARER') {
        setPromAuthType(status.auth_type);
      }
      if (typeof status.verify_tls === 'boolean') setPromVerifyTls(status.verify_tls);
      if (status.metric_mappings) {
        setPromMappings((prev) => ({
          ...prev,
          ...(status.metric_mappings as PrometheusMetricMappings),
        }));
      }
      return status;
    } catch (err) {
      setPromStatus(null);
      setPromFeedback({
        success: false,
        message: classifyApiError(err).message,
      });
      return null;
    }
  }, []);

  useEffect(() => {
    loadPrometheusStatus();
  }, [loadPrometheusStatus]);

  // ── Connection Actions ───────────────────────────────────────────────────

  const handleConnect = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isAdmin) return;

    if (!apiUrl.trim()) {
      setConnectionFeedback({
        success: false,
        message: 'Management API URL is required.',
      });
      return;
    }

    if (!masterApiKey.trim() && !fsStatus?.is_configured) {
      setConnectionFeedback({
        success: false,
        message: 'Master API Key is required to establish connection.',
      });
      return;
    }

    setIsConnecting(true);
    setConnectionFeedback(null);

    try {
      const updatedStatus = await flagsmithApi.connectFlagsmith({
        api_url: apiUrl.trim(),
        master_api_key: masterApiKey.trim(),
      });
      setFsStatus(updatedStatus);
      setMasterApiKey(''); // Never keep raw credentials in memory
      setConnectionFeedback({
        success: true,
        message: 'Successfully connected and saved encrypted credentials.',
      });

      // Populate projects immediately
      setIsLoadingProjects(true);
      try {
        const pList = await flagsmithApi.listFlagsmithProjects();
        setProjects(pList);
      } catch (pErr) {
        setConnectionFeedback({
          success: true,
          message: 'Connected, but failed to load projects. Check organization permissions.',
        });
      } finally {
        setIsLoadingProjects(false);
      }
    } catch (err: any) {
      const detail = err?.details?.detail || err?.message || 'Connection failed.';
      const errorMsg = typeof detail === 'object' ? detail.error_message || detail.message : String(detail);
      const stage = typeof detail === 'object' ? detail.stage : undefined;
      const errorType = typeof detail === 'object' ? detail.error_type : undefined;

      setConnectionFeedback({
        success: false,
        stage,
        errorType,
        message: errorMsg,
      });
    } finally {
      setIsConnecting(false);
    }
  };

  const handleTestConnection = async () => {
    if (!isAdmin || !fsStatus?.is_configured) return;
    setIsTestingConnection(true);
    setConnectionFeedback(null);

    try {
      const testResult = await flagsmithApi.testFlagsmithConnection();
      if (testResult.success) {
        setConnectionFeedback({
          success: true,
          message: `Connection test passed: ${testResult.error_message || 'Connectivity, authentication, and read permissions verified.'}`,
        });
        setFsStatus((prev) => (prev ? { ...prev, status: 'CONNECTED', last_connection_test_success: true } : prev));
      } else {
        setConnectionFeedback({
          success: false,
          stage: testResult.stage,
          errorType: testResult.error_type,
          message: testResult.error_message || 'Connection test failed.',
        });
        setFsStatus((prev) => (prev ? { ...prev, status: testResult.error_type === 'AUTHENTICATION_FAILED' ? 'AUTH_FAILED' : 'CONNECTION_FAILED', last_connection_test_success: false } : prev));
      }
    } catch (err: any) {
      setConnectionFeedback({
        success: false,
        message: err instanceof Error ? err.message : 'Connection test request failed.',
      });
    } finally {
      setIsTestingConnection(false);
    }
  };

  const handleDisconnect = async () => {
    if (!isAdmin) return;
    setIsDisconnecting(true);
    try {
      await flagsmithApi.disconnectFlagsmith(true);
      setFsStatus({
        is_configured: false,
        status: 'UNCONFIGURED',
      });
      setProjects([]);
      setEnvironments([]);
      setSelectedProjectId('');
      setSelectedEnvId('');
      setLatestSnapshot(null);
      setConnectionFeedback({
        success: true,
        message: 'Flagsmith integration disconnected. Historical snapshots and Chronicle audit records remain preserved.',
      });
      setConfirmDisconnect(false);
    } catch (err: any) {
      setConnectionFeedback({
        success: false,
        message: err instanceof Error ? err.message : 'Failed to disconnect integration.',
      });
    } finally {
      setIsDisconnecting(false);
    }
  };

  // ── Project & Environment Selection ──────────────────────────────────────

  const handleProjectChange = async (projectIdStr: string) => {
    if (!isAdmin) return;
    if (!projectIdStr) {
      setSelectedProjectId('');
      setSelectedEnvId('');
      setEnvironments([]);
      return;
    }

    const pId = Number(projectIdStr);
    setSelectedProjectId(pId);
    // Explicit requirement: Changing projects must invalidate previously selected environment
    setSelectedEnvId('');
    setEnvironments([]);
    setSelectionFeedback(null);

    setIsLoadingEnvs(true);
    try {
      const eList = await flagsmithApi.listFlagsmithEnvironments(pId);
      setEnvironments(eList);
    } catch (err: any) {
      setSelectionFeedback({
        success: false,
        message: `Failed to load environments for Project ${pId}: ${err.message}`,
      });
    } finally {
      setIsLoadingEnvs(false);
    }
  };

  const handleSaveSelection = async () => {
    if (!isAdmin || !selectedProjectId || !selectedEnvId) return;
    setIsSavingSelection(true);
    setSelectionFeedback(null);

    try {
      const updatedStatus = await flagsmithApi.saveFlagsmithSelection({
        project_id: Number(selectedProjectId),
        environment_id: Number(selectedEnvId),
      });
      setFsStatus(updatedStatus);
      setSelectionFeedback({
        success: true,
        message: `Saved target context: ${updatedStatus.selected_project_name} (${updatedStatus.selected_environment_name}).`,
      });
    } catch (err: any) {
      setSelectionFeedback({
        success: false,
        message: err instanceof Error ? err.message : 'Failed to save project & environment selection.',
      });
    } finally {
      setIsSavingSelection(false);
    }
  };

  // ── Snapshot Actions ─────────────────────────────────────────────────────

  const handleRefreshSnapshot = async () => {
    if (!isAdmin) return;
    setIsRefreshingSnapshot(true);
    setSnapshotFeedback(null);

    try {
      const snap = await flagsmithApi.refreshFlagsmithSnapshot();
      setLatestSnapshot(snap);
      setSnapshotFeedback({
        success: true,
        message: `Retrieved fresh snapshot (Fingerprint: ${snap.fingerprint.slice(0, 12)}..., ${snap.features_count} features).`,
      });
      // Refresh status timestamps
      const statusData = await flagsmithApi.getFlagsmithStatus();
      setFsStatus(statusData);
    } catch (err: any) {
      setSnapshotFeedback({
        success: false,
        message: err instanceof Error ? err.message : 'Failed to retrieve configuration snapshot.',
      });
    } finally {
      setIsRefreshingSnapshot(false);
    }
  };

  const handleCopyFingerprint = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedFingerprint(true);
      setTimeout(() => setCopiedFingerprint(false), 2000);
    } catch {
      setSnapshotFeedback({
        success: false,
        message: 'Clipboard access was denied by the browser. Copy the fingerprint manually.',
      });
    }
  };

  // ── Prometheus Actions ────────────────────────────────────────────────────

  const handleSavePrometheus = async () => {
    if (!isAdmin) return;

    if (!promUrl.trim()) {
      setPromFeedback({ success: false, message: 'Prometheus Server URL is required.' });
      return;
    }
    if (promAuthType === 'BASIC' && (!promUsername.trim() || !promPassword)) {
      setPromFeedback({
        success: false,
        message: 'Basic authentication requires both a username and password.',
      });
      return;
    }
    if (promAuthType === 'BEARER' && !promBearerToken.trim()) {
      setPromFeedback({ success: false, message: 'Bearer authentication requires a token.' });
      return;
    }

    setIsSavingProm(true);
    setPromFeedback(null);
    try {
      const status = await prometheusApi.connectPrometheus({
        api_url: promUrl.trim(),
        auth_type: promAuthType,
        verify_tls: promVerifyTls,
        username: promAuthType === 'BASIC' ? promUsername.trim() : null,
        password: promAuthType === 'BASIC' ? promPassword : null,
        bearer_token: promAuthType === 'BEARER' ? promBearerToken.trim() : null,
      });
      setPromStatus(status);
      setPromPassword('');
      setPromBearerToken('');
      setPromFeedback({
        success: true,
        message: 'Prometheus connection validated and saved.',
      });
    } catch (err) {
      setPromFeedback({ success: false, message: classifyApiError(err).message });
    } finally {
      setIsSavingProm(false);
    }
  };

  const handleTestPrometheus = async () => {
    if (!isAdmin) return;

    setIsTestingProm(true);
    setPromFeedback(null);
    try {
      const result = await prometheusApi.testPrometheusConnection();
      const refreshed = await prometheusApi.getPrometheusStatus().catch(() => null);
      if (refreshed) setPromStatus(refreshed);

      if (result.success) {
        setPromFeedback({ success: true, message: 'Prometheus connection test succeeded.' });
      } else {
        setPromFeedback({
          success: false,
          message: result.error_message || 'Prometheus connection test failed.',
        });
      }
    } catch (err) {
      setPromFeedback({ success: false, message: classifyApiError(err).message });
    } finally {
      setIsTestingProm(false);
    }
  };

  const handleSavePrometheusMappings = async () => {
    if (!isAdmin) return;

    setIsSavingMappings(true);
    setPromFeedback(null);
    try {
      const status = await prometheusApi.updatePrometheusMappings(promMappings);
      setPromStatus(status);
      if (status.metric_mappings) {
        setPromMappings((prev) => ({
          ...prev,
          ...(status.metric_mappings as PrometheusMetricMappings),
        }));
      }
      setPromFeedback({ success: true, message: 'Metric mappings saved.' });
    } catch (err) {
      setPromFeedback({ success: false, message: classifyApiError(err).message });
    } finally {
      setIsSavingMappings(false);
    }
  };

  const handleDisconnectPrometheus = async () => {
    if (!isAdmin) return;

    setIsDisconnectingProm(true);
    try {
      await prometheusApi.disconnectPrometheus();
      setPromStatus({ is_configured: false, status: 'UNCONFIGURED' });
      setPromFeedback({
        success: true,
        message:
          'Prometheus integration disconnected. Historical Chronicle evidence remains preserved.',
      });
      setConfirmPromDisconnect(false);
    } catch (err) {
      setPromFeedback({ success: false, message: classifyApiError(err).message });
    } finally {
      setIsDisconnectingProm(false);
    }
  };

  // ── Password Update (Real API) ───────────────────────────────────────────

  const handleUpdatePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPasswordError(null);
    setPasswordSuccess(false);

    if (!currentPassword || !newPassword) {
      setPasswordError('Please provide both current and new passwords.');
      return;
    }
    if (newPassword.length < 8) {
      setPasswordError('New password must be at least 8 characters long.');
      return;
    }

    setIsUpdatingPassword(true);
    try {
      await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setPasswordSuccess(true);
      setCurrentPassword('');
      setNewPassword('');
    } catch (err: any) {
      setPasswordError(err instanceof Error ? err.message : 'Password update failed.');
    } finally {
      setIsUpdatingPassword(false);
    }
  };

  // ── Helpers ──────────────────────────────────────────────────────────────

  const isConnected = fsStatus?.status === 'CONNECTED';
  const hasSelection = Boolean(fsStatus?.selected_project_id && fsStatus?.selected_environment_id);
  const snapStatus = getSnapshotStatus(fsStatus, latestSnapshot);

  // Status mapping for badge
  const displayStatus = fsStatus?.status || 'UNCONFIGURED';

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings & Integrations"
        description="Configure backend service connections, telemetry pipelines, and administrator credentials."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Settings' }]}
      />

      {/* Demo Scenario Manager Card */}
      <Card className="border-[#E8DAB2] dark:border-[#463923] bg-[#FDF9ED]/50 dark:bg-[#241E14]/40">
        <CardContent className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
                Demo Scenario Manager
              </span>
              <Badge className="text-3xs font-mono bg-[#FDF9ED] text-[#7B5B28] border border-[#E8DAB2] dark:bg-[#282216] dark:text-[#E6B45C] dark:border-[#463923]">
                {demoStatus?.active
                  ? `ACTIVE: ${demoStatus.active_scenario?.short_label || demoStatus.scenario_id}`
                  : 'OPERATIONAL MODE'}
              </Badge>
            </div>
            <p className="text-xs text-[#666666] dark:text-[#A1A5B5]">
              {demoStatus?.active
                ? 'Demo Mode is active using isolated rampart_demo.db. Live Flagsmith & Prometheus mutations are blocked.'
                : 'Switch into an isolated, deterministic demonstration scenario without touching operational data or live integrations.'}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <Button
              size="sm"
              variant={demoStatus?.active ? 'outline' : 'primary'}
              onClick={openManager}
              disabled={isSwitching}
              data-testid="settings-open-demo-manager-btn"
            >
              {demoStatus?.active ? 'Switch Scenario' : 'Open Demo Scenarios'}
            </Button>
            {demoStatus?.active && (
              <>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => resetScenario()}
                  disabled={isSwitching}
                >
                  Reset
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => exitDemo()}
                  disabled={isSwitching}
                  className="border-[#E36B72]/50 text-[#8B2127] dark:text-[#EF727C]"
                >
                  Exit Demo Mode
                </Button>
              </>
            )}
          </div>
        </CardContent>
      </Card>

      {/* RBAC Read-Only Notice for Non-Admins */}
      {!isAdmin && (
        <div className="p-3.5 rounded-lg bg-[#F4F4F4] dark:bg-[#191E29] border border-[#E5E5E5] dark:border-[#2B3241] flex items-center gap-2.5 text-xs text-[#777777] dark:text-[#A1A5B5]">
          <Shield className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4] flex-shrink-0" />
          <span>
            Viewing integration settings in <strong>read-only mode</strong>. An <strong>ADMIN</strong> role is required to modify credentials, change projects, or trigger snapshot synchronizations.
          </span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* ================================================================= */}
        {/* FLAGSMITH INTEGRATION CARD */}
        {/* ================================================================= */}
        <Card className="border-[#E1E5EB] dark:border-[#2B3241] flex flex-col justify-between">
          <CardHeader className="border-b border-[#E1E5EB] dark:border-[#2B3241]">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="h-8 w-8 rounded-lg bg-[#F6F7ED] dark:bg-[#202635] text-[#1F1F1F] dark:text-[#ECECF4] flex items-center justify-center border border-[#E5E5E5] dark:border-[#2B3241]">
                  <Cpu className="h-4 w-4" />
                </div>
                <div>
                  <CardTitle className="text-base">Flagsmith Management API</CardTitle>
                  <CardDescription className="text-2xs font-mono text-[#8992A0] dark:text-[#777F90]">
                    Read-Only Architecture · No Remote Mutations
                  </CardDescription>
                </div>
              </div>
              <div className="flex items-center gap-1.5">
                <StatusBadge
                  status={
                    isTestingConnection || isConnecting
                      ? 'TESTING'
                      : displayStatus
                  }
                  size="sm"
                />
              </div>
            </div>
            <CardDescription className="mt-2 text-xs text-[#626C7A] dark:text-[#A1A5B5]">
              Discovers feature configurations, segments, and multivariate weights. RAMPART performs only GET operations and never alters remote feature states.
            </CardDescription>
          </CardHeader>

          <CardContent className="p-5 space-y-6 flex-1">
            {isLoadingStatus ? (
              <div className="py-12 text-center text-xs text-[#8992A0] dark:text-[#777F90] flex flex-col items-center justify-center gap-2">
                <RefreshCw className="h-5 w-5 animate-spin text-[#1F1F1F] dark:text-white" />
                <span>Loading Flagsmith integration status...</span>
              </div>
            ) : (
              <>
                {/* Feedback Alerts */}
            {connectionFeedback && (
              <div
                className={`p-3.5 rounded-lg border text-xs flex items-start gap-2.5 ${
                  connectionFeedback.success
                    ? 'bg-[#EBF6F1] border-[#B6DEC9] text-[#245942] dark:bg-[#1B2B23] dark:border-[#2D4A3B] dark:text-[#7BCBB0]'
                    : 'bg-[#FDF1F2] border-[#F4B6BA] text-[#8B2127] dark:bg-[#2D1B1E] dark:border-[#4F2B30] dark:text-[#F09B9F]'
                }`}
              >
                {connectionFeedback.success ? (
                  <CheckCircle2 className="h-4 w-4 mt-0.5 flex-shrink-0 text-[#59B99A]" />
                ) : (
                  <AlertOctagon className="h-4 w-4 mt-0.5 flex-shrink-0 text-[#EF727C]" />
                )}
                <div className="space-y-1">
                  <div className="font-semibold">
                    {connectionFeedback.stage ? `[${connectionFeedback.stage}] ` : ''}
                    {connectionFeedback.errorType || (connectionFeedback.success ? 'Success' : 'Error')}
                  </div>
                  <div className="text-2xs opacity-90">{connectionFeedback.message}</div>
                </div>
              </div>
            )}

            {/* Step 1: Connection & Credentials */}
            <div className="space-y-4">
              <div className="flex items-center justify-between border-b border-[#E1E5EB] dark:border-[#2B3241] pb-1.5">
                <span className="text-xs font-bold uppercase tracking-wider text-[#202630] dark:text-[#ECECF4] flex items-center gap-1.5">
                  <span className="h-4 w-4 rounded-full bg-[#1F1F1F] dark:bg-[#202635] text-white dark:text-[#ECECF4] text-2xs flex items-center justify-center font-mono">1</span>
                  Connection & Credentials
                </span>
                {fsStatus?.is_configured && (
                  <span className="text-3xs font-mono text-[#59B99A] flex items-center gap-1">
                    <CheckCircle2 className="h-3 w-3" /> Credentials Stored
                  </span>
                )}
              </div>

              <div className="space-y-3">
                <Input
                  label="Flagsmith Management API URL"
                  value={apiUrl}
                  onChange={(e) => setApiUrl(e.target.value)}
                  disabled={!isAdmin || isConnecting || isTestingConnection}
                  placeholder="https://api.flagsmith.com/api/v1"
                  helperText="Default SaaS endpoint or your self-hosted Flagsmith API root (/api/v1)"
                />

                <div>
                  <Input
                    label="Organization Master API Key"
                    type="password"
                    value={masterApiKey}
                    onChange={(e) => setMasterApiKey(e.target.value)}
                    disabled={!isAdmin || isConnecting || isTestingConnection}
                    placeholder={
                      fsStatus?.master_api_key_last_four
                        ? `••••••••••••${fsStatus.master_api_key_last_four}`
                        : 'Enter Master API Key'
                    }
                    helperText={
                      fsStatus?.is_configured
                        ? `Key ending in ${fsStatus.master_api_key_last_four} is encrypted in database. Enter a new key only to update.`
                        : 'Generated from Flagsmith Organisation Settings. Encrypted via AES-128-CBC.'
                    }
                  />
                </div>
              </div>

              {/* Action buttons for Step 1 */}
              {isAdmin && (
                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={handleConnect}
                    isLoading={isConnecting}
                    disabled={isTestingConnection || (!masterApiKey && !fsStatus?.is_configured)}
                  >
                    {fsStatus?.is_configured ? 'Update & Reconnect' : 'Save & Connect'}
                  </Button>

                  {fsStatus?.is_configured && (
                    <>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={handleTestConnection}
                        isLoading={isTestingConnection}
                        disabled={isConnecting}
                      >
                        Test Connection
                      </Button>

                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setConfirmDisconnect(true)}
                        disabled={isConnecting || isTestingConnection}
                        className="text-[#EF727C] hover:bg-[#FDF1F2] dark:hover:bg-[#2D1B1E] ml-auto"
                      >
                        <Trash2 className="h-3.5 w-3.5 mr-1" /> Disconnect
                      </Button>
                    </>
                  )}
                </div>
              )}
            </div>

            {/* Step 2: Target Project & Environment Selection */}
            <div className={`space-y-4 pt-2 ${!isConnected ? 'opacity-50 pointer-events-none' : ''}`}>
              <div className="flex items-center justify-between border-b border-[#E1E5EB] dark:border-[#2B3241] pb-1.5">
                <span className="text-xs font-bold uppercase tracking-wider text-[#202630] dark:text-[#ECECF4] flex items-center gap-1.5">
                  <span className="h-4 w-4 rounded-full bg-[#1F1F1F] dark:bg-[#202635] text-white dark:text-[#ECECF4] text-2xs flex items-center justify-center font-mono">2</span>
                  Target Project & Environment
                </span>
                {hasSelection && (
                  <span className="text-3xs font-mono text-[#59B99A] flex items-center gap-1">
                    <CheckCircle2 className="h-3 w-3" /> Target Configured
                  </span>
                )}
              </div>

              {selectionFeedback && (
                <div
                  className={`p-2.5 rounded-lg border text-xs flex items-center gap-2 ${
                    selectionFeedback.success
                      ? 'bg-[#EBF6F1] border-[#B6DEC9] text-[#245942] dark:bg-[#1B2B23] dark:border-[#2D4A3B] dark:text-[#7BCBB0]'
                      : 'bg-[#FDF1F2] border-[#F4B6BA] text-[#8B2127] dark:bg-[#2D1B1E] dark:border-[#4F2B30] dark:text-[#F09B9F]'
                  }`}
                >
                  {selectionFeedback.success ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-[#59B99A]" />
                  ) : (
                    <AlertTriangle className="h-3.5 w-3.5 text-[#EF727C]" />
                  )}
                  <span>{selectionFeedback.message}</span>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {/* Project Selector */}
                <div className="space-y-1">
                  <label className="block text-2xs font-semibold uppercase tracking-wider text-[#626C7A] dark:text-[#A1A5B5]">
                    Project
                  </label>
                  <select
                    className="w-full rounded-md border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] py-2 px-3 text-xs focus:ring-2 focus:ring-[#1F1F1F] dark:focus:ring-white focus:outline-none disabled:opacity-50 disabled:cursor-not-allowed"
                    value={selectedProjectId}
                    onChange={(e) => handleProjectChange(e.target.value)}
                    disabled={!isAdmin || isLoadingProjects || !isConnected}
                  >
                    <option value="">-- Select Project --</option>
                    {projects.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} (ID: {p.id})
                      </option>
                    ))}
                  </select>
                  {isLoadingProjects && (
                    <span className="text-3xs text-[#8992A0] dark:text-[#777F90] italic">
                      Loading projects from Flagsmith...
                    </span>
                  )}
                </div>

                {/* Environment Selector */}
                <div className="space-y-1">
                  <label className="block text-2xs font-semibold uppercase tracking-wider text-[#626C7A] dark:text-[#A1A5B5]">
                    Environment
                  </label>
                  <select
                    className="w-full rounded-md border border-[#E5E5E5] dark:border-[#2B3241] bg-white dark:bg-[#191E29] text-[#1F1F1F] dark:text-[#ECECF4] py-2 px-3 text-xs focus:ring-2 focus:ring-[#1F1F1F] dark:focus:ring-white focus:outline-none disabled:opacity-50 disabled:cursor-not-allowed"
                    value={selectedEnvId}
                    onChange={(e) => setSelectedEnvId(e.target.value ? Number(e.target.value) : '')}
                    disabled={!isAdmin || isLoadingEnvs || !selectedProjectId}
                  >
                    <option value="">-- Select Environment --</option>
                    {environments.map((env) => (
                      <option key={env.id} value={env.id}>
                        {env.name} (ID: {env.id})
                      </option>
                    ))}
                  </select>
                  {isLoadingEnvs && (
                    <span className="text-3xs text-[#8992A0] dark:text-[#777F90] italic">
                      Loading environments...
                    </span>
                  )}
                </div>
              </div>

              {isAdmin && (
                <div className="flex justify-end pt-1">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleSaveSelection}
                    isLoading={isSavingSelection}
                    disabled={!selectedProjectId || !selectedEnvId || !isConnected}
                  >
                    Save Target Selection
                  </Button>
                </div>
              )}
            </div>

            {/* Step 3: Configuration Snapshot & Baseline */}
            <div className={`space-y-4 pt-2 ${!hasSelection ? 'opacity-50 pointer-events-none' : ''}`}>
              <div className="flex items-center justify-between border-b border-[#E1E5EB] dark:border-[#2B3241] pb-1.5">
                <span className="text-xs font-bold uppercase tracking-wider text-[#202630] dark:text-[#ECECF4] flex items-center gap-1.5">
                  <span className="h-4 w-4 rounded-full bg-[#1F1F1F] dark:bg-[#202635] text-white dark:text-[#ECECF4] text-2xs flex items-center justify-center font-mono">3</span>
                  Configuration Snapshot & Baseline
                </span>
                <StatusBadge status={snapStatus.badgeStatus} label={snapStatus.label} size="sm" />
              </div>

              {snapshotFeedback && (
                <div
                  className={`p-2.5 rounded-lg border text-xs flex items-center gap-2 ${
                    snapshotFeedback.success
                      ? 'bg-[#EBF6F1] border-[#B6DEC9] text-[#245942] dark:bg-[#1B2B23] dark:border-[#2D4A3B] dark:text-[#7BCBB0]'
                      : 'bg-[#FDF1F2] border-[#F4B6BA] text-[#8B2127] dark:bg-[#2D1B1E] dark:border-[#4F2B30] dark:text-[#F09B9F]'
                  }`}
                >
                  {snapshotFeedback.success ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-[#59B99A]" />
                  ) : (
                    <AlertTriangle className="h-3.5 w-3.5 text-[#EF727C]" />
                  )}
                  <span>{snapshotFeedback.message}</span>
                </div>
              )}

              {latestSnapshot ? (
                <div
                  className={`p-3.5 rounded-lg bg-[#F9FAFB] dark:bg-[#202635] border space-y-3 ${
                    snapStatus.isTargetMismatch
                      ? 'border-[#F2D79E] dark:border-[#4D3E25]'
                      : 'border-[#E1E5EB] dark:border-[#2B3241]'
                  }`}
                >
                  {snapStatus.isTargetMismatch && (
                    <div
                      role="alert"
                      className="p-2.5 rounded-lg border border-[#F2D79E] dark:border-[#4D3E25] bg-[#FCF7ED] dark:bg-[#2C2417] text-[#7D5715] dark:text-[#E6C078] space-y-1"
                    >
                      <div className="text-xs font-semibold flex items-center gap-1.5">
                        <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-[#B45309] dark:text-[#FBBF24]" />
                        <span>Snapshot belongs to a different target</span>
                      </div>
                      <p className="text-2xs">{snapStatus.mismatchDescription}</p>
                      <p className="text-2xs">
                        Refresh the snapshot to capture <strong>{fsStatus?.selected_project_name} / {fsStatus?.selected_environment_name}</strong> before creating a rollout.
                      </p>
                    </div>
                  )}
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-[#202630] dark:text-[#ECECF4]">
                      {latestSnapshot.project_name} / {latestSnapshot.environment_name}
                    </span>
                    <div className="flex items-center gap-1.5 font-mono text-3xs">
                      <span
                        className={`px-2 py-0.5 rounded-full border font-bold ${
                          latestSnapshot.provenance === 'FLAGSMITH_LIVE'
                            ? 'bg-[#EBF6F1] text-[#245942] border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437]'
                            : 'bg-[#FFF8E6] text-[#8C6D1F] border-[#FFE699] dark:bg-[#282216] dark:text-[#E6B45C] dark:border-[#463923]'
                        }`}
                        title={
                          latestSnapshot.provenance === 'FLAGSMITH_LIVE'
                            ? 'Verified live provenance captured from Flagsmith Management API'
                            : 'Synthetic fixture for offline development and testing. Not verified against live Flagsmith.'
                        }
                      >
                        {latestSnapshot.provenance === 'FLAGSMITH_LIVE' ? 'LIVE INTEGRATION' : 'SYNTHETIC FIXTURE'}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded-full border font-bold ${
                          latestSnapshot.is_trusted && latestSnapshot.completeness === 'COMPLETE'
                            ? 'bg-[#F4F5F7] dark:bg-[#191E29] text-[#202630] dark:text-[#ECECF4] border-[#E1E5EB] dark:border-[#2B3241]'
                            : 'bg-[#FDF1F2] text-[#8B2127] border-[#F4B6BA] dark:bg-[#2B171A] dark:text-[#EF727C] dark:border-[#4E2228]'
                        }`}
                      >
                        {latestSnapshot.completeness}
                      </span>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-2xs font-mono text-[#626C7A] dark:text-[#A1A5B5] pt-2 border-t border-[#E1E5EB] dark:border-[#2B3241]">
                    <div>
                      <span className="text-[#8992A0] dark:text-[#777F90] block text-3xs">Features:</span>
                      <span className="text-[#202630] dark:text-[#ECECF4] font-semibold">{latestSnapshot.features_count}</span>
                    </div>
                    <div>
                      <span className="text-[#8992A0] dark:text-[#777F90] block text-3xs">States:</span>
                      <span className="text-[#202630] dark:text-[#ECECF4] font-semibold">{latestSnapshot.feature_states_count}</span>
                    </div>
                    <div>
                      <span className="text-[#8992A0] dark:text-[#777F90] block text-3xs">Segments:</span>
                      <span className="text-[#202630] dark:text-[#ECECF4] font-semibold">{latestSnapshot.segments_count}</span>
                    </div>
                    <div>
                      <span className="text-[#8992A0] dark:text-[#777F90] block text-3xs">Synced:</span>
                      <span className="text-[#202630] dark:text-[#ECECF4] font-semibold">
                        {formatTimeAgo(latestSnapshot.retrieved_at)}
                      </span>
                    </div>
                  </div>

                  {/* Fingerprint Bar */}
                  <div className="flex items-center justify-between bg-white dark:bg-[#191E29] p-2 rounded border border-[#E1E5EB] dark:border-[#2B3241] text-3xs font-mono text-[#626C7A] dark:text-[#A1A5B5]">
                    <span className="truncate pr-2">
                      Fingerprint: <strong className="text-[#202630] dark:text-[#ECECF4]">{latestSnapshot.fingerprint}</strong>
                    </span>
                    <button
                      type="button"
                      onClick={() => handleCopyFingerprint(latestSnapshot.fingerprint)}
                      className="text-[#1F1F1F] dark:text-white hover:underline flex items-center gap-1 flex-shrink-0"
                    >
                      {copiedFingerprint ? (
                        <>
                          <Check className="h-3 w-3 text-[#59B99A]" /> Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3 w-3" /> Copy
                        </>
                      )}
                    </button>
                  </div>

                  {/* Issue Warning if any */}
                  {latestSnapshot.issues && latestSnapshot.issues.length > 0 && (
                    <div className="p-2.5 rounded bg-[#FCF7ED] dark:bg-[#2C2417] border border-[#F2D79E] dark:border-[#4D3E25] text-3xs text-[#7D5715] dark:text-[#E6C078] space-y-1">
                      <div className="font-semibold flex items-center gap-1">
                        <AlertTriangle className="h-3 w-3 text-[#E6B45C]" />
                        <span>Snapshot Diagnostics ({latestSnapshot.issues.length} issues)</span>
                      </div>
                      <ul className="list-disc list-inside space-y-0.5">
                        {latestSnapshot.issues.map((iss, i) => (
                          <li key={i} className="truncate">{iss}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              ) : (
                <div className="p-4 rounded-lg bg-[#F9FAFB] dark:bg-[#202635] border border-dashed border-[#E1E5EB] dark:border-[#2B3241] text-center text-xs text-[#8992A0] dark:text-[#777F90]">
                  No snapshot baseline retrieved yet. Click below to fetch the initial configuration.
                </div>
              )}

              {isAdmin && (
                <div className="flex justify-end pt-1">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleRefreshSnapshot}
                    isLoading={isRefreshingSnapshot}
                    disabled={!hasSelection || !isConnected}
                  >
                    <RefreshCw className="h-3.5 w-3.5 mr-1" />
                    {latestSnapshot ? 'Refresh Snapshot' : 'Fetch Snapshot Baseline'}
                  </Button>
                </div>
              )}
            </div>
          </>
        )}
      </CardContent>

          <CardFooter className="bg-[#F9FAFB] dark:bg-[#12151D] border-t border-[#E1E5EB] dark:border-[#2B3241] text-3xs text-[#8992A0] dark:text-[#777F90] flex items-center justify-between">
            <span>
              Last connection test:{' '}
              <strong className="text-[#626C7A] dark:text-[#A1A5B5]">
                {formatTimeAgo(fsStatus?.last_connection_test_at)}
              </strong>
            </span>
            <span>
              Last sync:{' '}
              <strong className="text-[#626C7A] dark:text-[#A1A5B5]">
                {formatTimeAgo(fsStatus?.last_snapshot_retrieval_at)}
              </strong>
            </span>
          </CardFooter>
        </Card>

        {/* ================================================================= */}
        {/* PROMETHEUS OBSERVABILITY CARD (Existing) */}
        {/* ================================================================= */}
        <Card className="border-[#E1E5EB] dark:border-[#2B3241] flex flex-col justify-between">
          <CardHeader className="border-b border-[#E1E5EB] dark:border-[#2B3241]">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="h-8 w-8 rounded-lg bg-blue-50 dark:bg-blue-950/60 text-brand-blue dark:text-blue-400 flex items-center justify-center border border-brand-blue/20">
                  <Activity className="h-4 w-4" />
                </div>
                <div>
                  <CardTitle className="text-base">Prometheus Observability</CardTitle>
                  <CardDescription className="text-2xs font-mono text-[#8992A0] dark:text-[#777F90]">
                    Telemetry Scraper & Metric Mapping
                  </CardDescription>
                </div>
              </div>
              <StatusBadge status={promStatus?.status ?? 'UNCONFIGURED'} size="sm" />
            </div>
            <CardDescription className="mt-2 text-xs text-[#626C7A] dark:text-[#A1A5B5]">
              Telemetry metrics server used by Guard to continuously evaluate rollout health, degradation risks, and metric anomalies.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 p-5 flex-1">
            {promFeedback && (
              <div
                className={`p-2.5 rounded-lg border text-xs flex items-center gap-2 ${
                  promFeedback.success
                    ? 'bg-[#EBF6F1] border-[#B6DEC9] text-[#245942] dark:bg-[#1B2B23] dark:border-[#2D4A3B] dark:text-[#7BCBB0]'
                    : 'bg-[#FDF1F2] border-[#F4B6BA] text-[#8B2127] dark:bg-[#2D1B1E] dark:border-[#4F2B30] dark:text-[#F09B9F]'
                }`}
                role="status"
              >
                {promFeedback.success ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-[#59B99A]" />
                ) : (
                  <AlertTriangle className="h-3.5 w-3.5 text-[#EF727C]" />
                )}
                <span>{promFeedback.message}</span>
              </div>
            )}

            <Input
              label="Prometheus Server URL"
              value={promUrl}
              onChange={(e) => setPromUrl(e.target.value)}
              disabled={!isAdmin}
              placeholder="http://prometheus:9090"
              helperText="URL of the Prometheus HTTP API instance"
            />

            <Select
              label="Authentication Method"
              value={promAuthType}
              onChange={(e) => setPromAuthType(e.target.value as PrometheusAuthType)}
              disabled={!isAdmin}
            >
              <option value="NONE">None</option>
              <option value="BASIC">Basic (username & password)</option>
              <option value="BEARER">Bearer token</option>
            </Select>

            {promAuthType === 'BASIC' && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <Input
                  label="Username"
                  value={promUsername}
                  onChange={(e) => setPromUsername(e.target.value)}
                  disabled={!isAdmin}
                  autoComplete="off"
                />
                <Input
                  label="Password"
                  type="password"
                  value={promPassword}
                  onChange={(e) => setPromPassword(e.target.value)}
                  disabled={!isAdmin}
                  autoComplete="new-password"
                  helperText={
                    promStatus?.is_configured
                      ? 'Leave blank to keep the stored password.'
                      : undefined
                  }
                />
              </div>
            )}

            {promAuthType === 'BEARER' && (
              <Input
                label="Bearer Token"
                type="password"
                value={promBearerToken}
                onChange={(e) => setPromBearerToken(e.target.value)}
                disabled={!isAdmin}
                autoComplete="new-password"
                helperText={
                  promStatus?.is_configured
                    ? 'Leave blank to keep the stored token.'
                    : undefined
                }
              />
            )}

            <label className="flex items-center gap-2 text-xs text-[#626C7A] dark:text-[#A1A5B5]">
              <input
                type="checkbox"
                checked={promVerifyTls}
                onChange={(e) => setPromVerifyTls(e.target.checked)}
                disabled={!isAdmin}
                className="h-3.5 w-3.5 rounded border-[#E5E5E5] dark:border-[#2B3241] text-[#1F1F1F] focus:ring-[#1F1F1F]"
              />
              Verify TLS certificates
            </label>

            {promStatus?.is_configured && (
              <div className="text-2xs text-[#626C7A] dark:text-[#A1A5B5] font-mono space-y-0.5">
                <div>
                  Last test: {formatTimeAgo(promStatus.last_connection_test_at)} —{' '}
                  {promStatus.last_connection_test_success ? 'succeeded' : 'failed'}
                </div>
                {promStatus.last_connection_test_error && (
                  <div className="text-[#8B2127] dark:text-[#F09B9F]">
                    {promStatus.last_connection_test_error}
                  </div>
                )}
              </div>
            )}

            <div className="p-3.5 rounded-lg bg-[#F9FAFB] dark:bg-[#202635] border border-[#E5E5E5] dark:border-[#2B3241] text-xs text-[#626C7A] dark:text-[#A1A5B5] space-y-1.5">
              <div className="flex items-center gap-1.5 font-semibold text-[#202630] dark:text-[#ECECF4]">
                <Shield className="h-3.5 w-3.5 text-[#1F1F1F] dark:text-[#ECECF4]" />
                SSRF Protection Active
              </div>
              <p className="text-2xs leading-relaxed">
                RAMPART strictly validates outbound HTTP queries against internal private network restrictions and loopback blocks.
              </p>
            </div>

            <div className="pt-1 border-t border-[#E1E5EB] dark:border-[#2B3241]">
              <button
                type="button"
                onClick={() => setShowPromMappings((prev) => !prev)}
                className="text-2xs font-semibold text-[#1F1F1F] dark:text-white hover:underline"
              >
                {showPromMappings ? 'Hide metric mappings' : 'Show metric mappings'}
              </button>

              {showPromMappings && (
                <div className="mt-3 space-y-3">
                  <p className="text-2xs text-[#8992A0] dark:text-[#777F90]">
                    Defaults match the metrics emitted by RAMPART. Change these only if your Prometheus uses different metric or label names.
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <Input
                      label="Evaluations Metric"
                      value={promMappings.evaluations_metric ?? ''}
                      onChange={(e) =>
                        setPromMappings((prev) => ({ ...prev, evaluations_metric: e.target.value }))
                      }
                      disabled={!isAdmin || !promStatus?.is_configured}
                    />
                    <Input
                      label="HTTP Requests Metric"
                      value={promMappings.http_requests_metric ?? ''}
                      onChange={(e) =>
                        setPromMappings((prev) => ({ ...prev, http_requests_metric: e.target.value }))
                      }
                      disabled={!isAdmin || !promStatus?.is_configured}
                    />
                    <Input
                      label="Latency Bucket Metric"
                      value={promMappings.latency_bucket_metric ?? ''}
                      onChange={(e) =>
                        setPromMappings((prev) => ({ ...prev, latency_bucket_metric: e.target.value }))
                      }
                      disabled={!isAdmin || !promStatus?.is_configured}
                    />
                    <Input
                      label="Feature Label"
                      value={promMappings.feature_label ?? ''}
                      onChange={(e) =>
                        setPromMappings((prev) => ({ ...prev, feature_label: e.target.value }))
                      }
                      disabled={!isAdmin || !promStatus?.is_configured}
                    />
                    <Input
                      label="Variant Label"
                      value={promMappings.variant_label ?? ''}
                      onChange={(e) =>
                        setPromMappings((prev) => ({ ...prev, variant_label: e.target.value }))
                      }
                      disabled={!isAdmin || !promStatus?.is_configured}
                    />
                    <Input
                      label="Outcome Label"
                      value={promMappings.outcome_label ?? ''}
                      onChange={(e) =>
                        setPromMappings((prev) => ({ ...prev, outcome_label: e.target.value }))
                      }
                      disabled={!isAdmin || !promStatus?.is_configured}
                    />
                    <Input
                      label="Error Outcome Value"
                      value={promMappings.error_outcome_value ?? ''}
                      onChange={(e) =>
                        setPromMappings((prev) => ({ ...prev, error_outcome_value: e.target.value }))
                      }
                      disabled={!isAdmin || !promStatus?.is_configured}
                    />
                    <Input
                      label="Success Outcome Value"
                      value={promMappings.success_outcome_value ?? ''}
                      onChange={(e) =>
                        setPromMappings((prev) => ({ ...prev, success_outcome_value: e.target.value }))
                      }
                      disabled={!isAdmin || !promStatus?.is_configured}
                    />
                  </div>
                  <div className="flex justify-end">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleSavePrometheusMappings}
                      isLoading={isSavingMappings}
                      disabled={!isAdmin || !promStatus?.is_configured}
                    >
                      Save Metric Mappings
                    </Button>
                  </div>
                </div>
              )}
            </div>
          </CardContent>
          <CardFooter className="bg-[#F9FAFB] dark:bg-[#12151D] border-t border-[#E1E5EB] dark:border-[#2B3241] justify-between gap-2">
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={handleTestPrometheus}
                isLoading={isTestingProm}
                disabled={!isAdmin || !promStatus?.is_configured}
              >
                Test Connection
              </Button>
              {promStatus?.is_configured && (
                <Button
                  variant="destructive"
                  size="sm"
                  onClick={() => setConfirmPromDisconnect(true)}
                  disabled={!isAdmin || isDisconnectingProm}
                >
                  Disconnect
                </Button>
              )}
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleSavePrometheus}
              isLoading={isSavingProm}
              disabled={!isAdmin}
            >
              Save Configuration
            </Button>
          </CardFooter>
        </Card>
      </div>

      {/* ================================================================= */}
      {/* SECURITY & OPERATOR PROFILE */}
      {/* ================================================================= */}
      <Card className="border-[#E1E5EB] dark:border-[#2B3241]">
        <CardHeader className="border-b border-[#E5E5E5] dark:border-[#2B3241]">
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4]" />
            <CardTitle className="text-base">User Credentials & Security</CardTitle>
          </div>
          <CardDescription>
            Signed in as: <strong className="text-[#202630] dark:text-[#ECECF4] font-mono">{user?.username || 'user'}</strong> ({user?.role || 'DEVELOPER'}).
            Updating your password invalidates all other active sessions across browsers.
          </CardDescription>
        </CardHeader>
        <CardContent className="p-5">
          {passwordError && (
            <ErrorBanner
              message={passwordError}
              onDismiss={() => setPasswordError(null)}
              className="mb-4"
            />
          )}

          {passwordSuccess && (
            <div className="mb-4 p-3 rounded-lg bg-[#EBF6F1] dark:bg-[#1B2B23] border border-[#B6DEC9] dark:border-[#2D4A3B] text-xs text-[#245942] dark:text-[#7BCBB0] flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-[#59B99A]" />
              Password updated successfully.
            </div>
          )}

          <form onSubmit={handleUpdatePassword} className="space-y-4 max-w-md">
            <Input
              label="Current Password"
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="••••••••••••"
            />

            <Input
              label="New Password"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="••••••••••••"
              helperText="Minimum 8 characters"
            />

            <Button
              type="submit"
              variant="outline"
              size="sm"
              isLoading={isUpdatingPassword}
            >
              Update Password
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Disconnect Confirmation Modal */}
      {confirmDisconnect && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4">
          <div className="bg-white dark:bg-[#191E29] border border-[#E1E5EB] dark:border-[#2B3241] rounded-xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center gap-2.5 text-[#EF727C]">
              <AlertTriangle className="h-5 w-5" />
              <h3 className="font-bold text-base text-[#202630] dark:text-[#ECECF4]">
                Disconnect Flagsmith Integration?
              </h3>
            </div>
            <p className="text-xs text-[#626C7A] dark:text-[#A1A5B5] leading-relaxed">
              This will remove the stored API credentials and target environment selection.
              <strong> All historical configuration snapshots, Gate assessments, and Chronicle audit events will be preserved.</strong>
            </p>
            <div className="flex items-center justify-end gap-2 pt-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setConfirmDisconnect(false)}
                disabled={isDisconnecting}
              >
                Cancel
              </Button>
              <Button
                variant="destructive"
                size="sm"
                onClick={handleDisconnect}
                isLoading={isDisconnecting}
              >
                Confirm Disconnect
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Prometheus Disconnect Confirmation Modal */}
      {confirmPromDisconnect && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4">
          <div className="bg-white dark:bg-[#191E29] border border-[#E1E5EB] dark:border-[#2B3241] rounded-xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center gap-2.5 text-[#EF727C]">
              <AlertTriangle className="h-5 w-5" />
              <h3 className="font-bold text-base text-[#202630] dark:text-[#ECECF4]">
                Disconnect Prometheus Integration?
              </h3>
            </div>
            <p className="text-xs text-[#626C7A] dark:text-[#A1A5B5] leading-relaxed">
              This will remove the stored Prometheus URL and credentials.
              <strong> All historical Chronicle audit events will be preserved.</strong>
            </p>
            <div className="flex items-center justify-end gap-2 pt-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setConfirmPromDisconnect(false)}
                disabled={isDisconnectingProm}
              >
                Cancel
              </Button>
              <Button
                variant="destructive"
                size="sm"
                onClick={handleDisconnectPrometheus}
                isLoading={isDisconnectingProm}
              >
                Confirm Disconnect
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
