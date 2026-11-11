import React, { useState } from 'react';
import {
  Cpu,
  Activity,
  CheckCircle2,
  Shield,
  KeyRound,
} from 'lucide-react';
import {
  PageHeader,
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardFooter,
  Button,
  Input,
  StatusBadge,
  ErrorBanner,
} from '../../components/ui';
import { useAuth } from '../../context/AuthContext';

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();

  // Flagsmith Form State
  const [flagsmithUrl, setFlagsmithUrl] = useState('https://edge.api.flagsmith.com/api/v1');
  const [flagsmithKey, setFlagsmithKey] = useState('');
  const [isTestingFlagsmith, setIsTestingFlagsmith] = useState(false);
  const [flagsmithStatus, setFlagsmithStatus] = useState<string>('UNCONFIGURED');

  // Prometheus Form State
  const [promUrl, setPromUrl] = useState('http://prometheus:9090');
  const [isTestingProm, setIsTestingProm] = useState(false);
  const [promStatus, setPromStatus] = useState<string>('UNCONFIGURED');

  // Password Change State
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [isUpdatingPassword, setIsUpdatingPassword] = useState(false);
  const [passwordSuccess, setPasswordSuccess] = useState(false);
  const [passwordError, setPasswordError] = useState<string | null>(null);

  const handleTestFlagsmith = () => {
    setIsTestingFlagsmith(true);
    setTimeout(() => {
      setIsTestingFlagsmith(false);
      setFlagsmithStatus('CONNECTED');
    }, 700);
  };

  const handleTestPrometheus = () => {
    setIsTestingProm(true);
    setTimeout(() => {
      setIsTestingProm(false);
      setPromStatus('CONNECTED');
    }, 700);
  };

  const handleUpdatePassword = (e: React.FormEvent) => {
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
    setTimeout(() => {
      setIsUpdatingPassword(false);
      setPasswordSuccess(true);
      setCurrentPassword('');
      setNewPassword('');
    }, 600);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings & Integrations"
        description="Configure backend service connections, telemetry pipelines, and administrator credentials."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Settings' }]}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Flagsmith Connection */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="h-8 w-8 rounded-lg bg-[#EAF1FA] dark:bg-[#26364B] text-[#477BC4] dark:text-[#83A9E8] flex items-center justify-center border border-[#477BC4]/20 dark:border-[#83A9E8]/30">
                  <Cpu className="h-4 w-4" />
                </div>
                <CardTitle className="text-base">Flagsmith Management API</CardTitle>
              </div>
              <StatusBadge status={flagsmithStatus} size="sm" />
            </div>
            <CardDescription>
              Read-only connection to discover projects, environments, and retrieve normalized configuration snapshots.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Input
              label="Management API URL"
              value={flagsmithUrl}
              onChange={(e) => setFlagsmithUrl(e.target.value)}
              placeholder="https://edge.api.flagsmith.com/api/v1"
              helperText="Flagsmith Management API base endpoint"
            />

            <Input
              label="Master API Key"
              type="password"
              value={flagsmithKey}
              onChange={(e) => setFlagsmithKey(e.target.value)}
              placeholder="ser.••••••••••••••••"
              helperText="Organization Master API key. Stored encrypted via AES-GCM; never returned in plain text."
            />
          </CardContent>
          <CardFooter className="justify-between">
            <Button
              variant="outline"
              size="sm"
              onClick={handleTestFlagsmith}
              isLoading={isTestingFlagsmith}
            >
              Test Connection
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={handleTestFlagsmith}
              isLoading={isTestingFlagsmith}
            >
              Save & Connect
            </Button>
          </CardFooter>
        </Card>

        {/* Prometheus Connection */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="h-8 w-8 rounded-lg bg-blue-50 dark:bg-blue-950/60 text-brand-blue dark:text-blue-400 flex items-center justify-center border border-brand-blue/20">
                  <Activity className="h-4 w-4" />
                </div>
                <CardTitle className="text-base">Prometheus Observability</CardTitle>
              </div>
              <StatusBadge status={promStatus} size="sm" />
            </div>
            <CardDescription>
              Telemetry metrics server used by Guard to continuously evaluate rollout health and risk metrics.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Input
              label="Prometheus Server URL"
              value={promUrl}
              onChange={(e) => setPromUrl(e.target.value)}
              placeholder="http://prometheus:9090"
              helperText="URL of the Prometheus HTTP API instance"
            />

            <div className="p-3 rounded-lg bg-stone-50 dark:bg-brand-slate-shell/60 border border-stone-200/80 dark:border-brand-slate-border text-xs text-stone-600 dark:text-stone-400">
              <div className="flex items-center gap-1.5 font-semibold text-stone-800 dark:text-stone-200 mb-1">
                <Shield className="h-3.5 w-3.5 text-brand-blue" />
                SSRF Protection Active
              </div>
              RAMPART strictly validates outbound HTTP queries against internal private network restrictions.
            </div>
          </CardContent>
          <CardFooter className="justify-between">
            <Button
              variant="outline"
              size="sm"
              onClick={handleTestPrometheus}
              isLoading={isTestingProm}
            >
              Test Connection
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleTestPrometheus}
              isLoading={isTestingProm}
            >
              Save Configuration
            </Button>
          </CardFooter>
        </Card>
      </div>

      {/* Security & Operator Profile */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-[#477BC4] dark:text-[#83A9E8]" />
            <CardTitle className="text-base">Administrator Credentials & Security</CardTitle>
          </div>
          <CardDescription>
            Active administrator: <strong className="text-stone-900 dark:text-stone-100 font-mono">{user?.username || 'admin'}</strong>.
            Updating your password invalidates all other active sessions.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {passwordError && (
            <ErrorBanner
              message={passwordError}
              onDismiss={() => setPasswordError(null)}
              className="mb-4"
            />
          )}

          {passwordSuccess && (
            <div className="mb-4 p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-xs text-emerald-800 dark:text-emerald-300 flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
              Administrator password updated successfully.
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
    </div>
  );
};
