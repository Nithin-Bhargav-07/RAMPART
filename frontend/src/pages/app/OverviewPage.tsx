import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ShieldCheck,
  Activity,
  ScrollText,
  ArrowRight,
  GitBranch,
  Sliders,
  CheckCircle2,
  Server,
  Database,
  Cpu,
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
  StatusBadge,
  Badge,
  EmptyState,
} from '../../components/ui';
import { getHealth, getReadiness } from '../../api/health';

export const OverviewPage: React.FC = () => {
  const navigate = useNavigate();
  const [dbConnected, setDbConnected] = useState<boolean | null>(null);
  const [systemVersion, setSystemVersion] = useState<string>('0.1.0');

  useEffect(() => {
    const fetchHealth = async () => {
      try {
        const [health, readiness] = await Promise.all([getHealth(), getReadiness()]);
        setDbConnected(readiness.database === 'connected');
        if (health.version) setSystemVersion(health.version);
      } catch {
        setDbConnected(false);
      }
    };
    fetchHealth();
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Command Center Overview"
        description="Autonomous progressive rollout management, deterministic pre-validation, and telemetry risk containment."
        badge={
          <StatusBadge
            status={dbConnected ? 'HEALTHY' : 'WARNING'}
            label={dbConnected ? 'SYSTEM OPERATIONAL' : 'CONNECTING'}
          />
        }
        actions={
          <>
            <Button
              variant="outline"
              size="sm"
              leftIcon={<Sliders className="h-4 w-4" />}
              onClick={() => navigate('/app/settings')}
            >
              Configure Integrations
            </Button>
            <Button
              variant="primary"
              size="sm"
              leftIcon={<GitBranch className="h-4 w-4" />}
              onClick={() => navigate('/app/rollouts')}
            >
              Manage Rollouts
            </Button>
          </>
        }
      />

      {/* Core Safety Engines Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {/* Gate Engine Card */}
        <Card hoverable onClick={() => navigate('/app/gate')}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="h-9 w-9 rounded-lg bg-teal-50 dark:bg-teal-950/60 text-brand-teal dark:text-teal-400 flex items-center justify-center border border-brand-teal/20">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <StatusBadge status="READY" size="sm" />
            </div>
            <CardTitle className="mt-3">1. Gate Validation</CardTitle>
            <CardDescription>
              Pre-rollout mathematical validation and safety checks before configuration is activated.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-xs text-stone-500 dark:text-stone-400 space-y-1.5 font-mono">
              <div className="flex justify-between">
                <span>Checks:</span>
                <span className="font-semibold text-stone-800 dark:text-stone-200">6 Deterministic Scenarios</span>
              </div>
              <div className="flex justify-between">
                <span>Verification:</span>
                <span className="font-semibold text-stone-800 dark:text-stone-200">Pre-traffic</span>
              </div>
            </div>
          </CardContent>
          <CardFooter>
            <span className="text-xs text-brand-teal font-medium inline-flex items-center gap-1 group">
              Inspect Gate engine <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
            </span>
          </CardFooter>
        </Card>

        {/* Guard Engine Card */}
        <Card hoverable onClick={() => navigate('/app/guard')}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="h-9 w-9 rounded-lg bg-blue-50 dark:bg-blue-950/60 text-brand-blue dark:text-blue-400 flex items-center justify-center border border-brand-blue/20">
                <Activity className="h-5 w-5" />
              </div>
              <StatusBadge status="HEALTHY" size="sm" />
            </div>
            <CardTitle className="mt-3">2. Guard Telemetry</CardTitle>
            <CardDescription>
              Continuous operational risk assessment with hysteresis dampening against Prometheus telemetry.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-xs text-stone-500 dark:text-stone-400 space-y-1.5 font-mono">
              <div className="flex justify-between">
                <span>Hysteresis:</span>
                <span className="font-semibold text-stone-800 dark:text-stone-200">Configurable Dampening</span>
              </div>
              <div className="flex justify-between">
                <span>Evaluation:</span>
                <span className="font-semibold text-stone-800 dark:text-stone-200">Sliding Windows</span>
              </div>
            </div>
          </CardContent>
          <CardFooter>
            <span className="text-xs text-brand-blue font-medium inline-flex items-center gap-1 group">
              Inspect Guard policies <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
            </span>
          </CardFooter>
        </Card>

        {/* Chronicle Engine Card */}
        <Card hoverable onClick={() => navigate('/app/chronicle')}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="h-9 w-9 rounded-lg bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 flex items-center justify-center border border-stone-200 dark:border-slate-700">
                <ScrollText className="h-5 w-5" />
              </div>
              <Badge variant="teal" size="sm">APPEND-ONLY</Badge>
            </div>
            <CardTitle className="mt-3">3. Chronicle Audit</CardTitle>
            <CardDescription>
              Cryptographically verified audit timeline linking all decisions via SHA-256 hash chains.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-xs text-stone-500 dark:text-stone-400 space-y-1.5 font-mono">
              <div className="flex justify-between">
                <span>Integrity:</span>
                <span className="font-semibold text-stone-800 dark:text-stone-200">SHA-256 Chained</span>
              </div>
              <div className="flex justify-between">
                <span>Evidence Kinds:</span>
                <span className="font-semibold text-stone-800 dark:text-stone-200">Snapshots & Telemetry</span>
              </div>
            </div>
          </CardContent>
          <CardFooter>
            <span className="text-xs text-stone-700 dark:text-stone-300 font-medium inline-flex items-center gap-1 group">
              View Chronicle timeline <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
            </span>
          </CardFooter>
        </Card>
      </div>

      {/* System Infrastructure Status Banner */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Server className="h-4 w-4 text-brand-teal" />
            Infrastructure & Integration Readiness
          </CardTitle>
          <CardDescription>
            Core backing services and external integrations configured for this instance.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-3.5 rounded-lg border border-stone-200/80 dark:border-brand-slate-border bg-stone-50/50 dark:bg-brand-slate-shell/60">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-semibold text-stone-700 dark:text-stone-300 flex items-center gap-1.5">
                  <Database className="h-3.5 w-3.5 text-brand-teal" />
                  PostgreSQL
                </span>
                <StatusBadge status={dbConnected ? 'CONNECTED' : 'DISCONNECTED'} size="sm" showIcon={false} />
              </div>
              <p className="text-2xs text-stone-500 dark:text-stone-400 font-mono">
                {dbConnected ? 'ACID Transactional Store' : 'Disconnected'}
              </p>
            </div>

            <div className="p-3.5 rounded-lg border border-stone-200/80 dark:border-brand-slate-border bg-stone-50/50 dark:bg-brand-slate-shell/60">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-semibold text-stone-700 dark:text-stone-300 flex items-center gap-1.5">
                  <Cpu className="h-3.5 w-3.5 text-brand-blue" />
                  Flagsmith Adapter
                </span>
                <Badge variant="outline" size="sm">READ-ONLY</Badge>
              </div>
              <p className="text-2xs text-stone-500 dark:text-stone-400 font-mono">
                Management API Client
              </p>
            </div>

            <div className="p-3.5 rounded-lg border border-stone-200/80 dark:border-brand-slate-border bg-stone-50/50 dark:bg-brand-slate-shell/60">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-semibold text-stone-700 dark:text-stone-300 flex items-center gap-1.5">
                  <Activity className="h-3.5 w-3.5 text-emerald-500" />
                  Prometheus
                </span>
                <Badge variant="outline" size="sm">TELEMETRY</Badge>
              </div>
              <p className="text-2xs text-stone-500 dark:text-stone-400 font-mono">
                PromQL Query Engine
              </p>
            </div>

            <div className="p-3.5 rounded-lg border border-stone-200/80 dark:border-brand-slate-border bg-stone-50/50 dark:bg-brand-slate-shell/60">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-semibold text-stone-700 dark:text-stone-300 flex items-center gap-1.5">
                  <CheckCircle2 className="h-3.5 w-3.5 text-brand-teal" />
                  RAMPART Core
                </span>
                <Badge variant="teal" size="sm">v{systemVersion}</Badge>
              </div>
              <p className="text-2xs text-stone-500 dark:text-stone-400 font-mono">
                ASGI Middleware & Engines
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Active Rollouts Overview */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-base">Operational Rollouts</CardTitle>
              <CardDescription>
                Progressive canary deployments monitored by Guard and verified by Gate.
              </CardDescription>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigate('/app/rollouts')}
            >
              View All Rollouts
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <EmptyState
            icon={<GitBranch className="h-6 w-6 text-brand-teal" />}
            title="No Active Rollouts"
            description="Create an operational rollout from a validated Flagsmith configuration snapshot to begin progressive canary rollout monitoring."
            action={
              <Button
                variant="primary"
                size="sm"
                onClick={() => navigate('/app/rollouts')}
                leftIcon={<GitBranch className="h-4 w-4" />}
              >
                Go to Rollout Manager
              </Button>
            }
          />
        </CardContent>
      </Card>
    </div>
  );
};
