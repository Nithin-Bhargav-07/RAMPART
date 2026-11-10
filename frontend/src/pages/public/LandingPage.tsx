import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Shield,
  ShieldCheck,
  Activity,
  ScrollText,
  ArrowRight,
  Lock,
  Database,
  Cpu,
  CheckCircle2,
  Terminal,
} from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import { Sun, Moon } from 'lucide-react';

export const LandingPage: React.FC = () => {
  const { isAuthenticated, setupRequired } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const handleLaunch = () => {
    if (setupRequired) {
      navigate('/setup');
    } else if (isAuthenticated) {
      navigate('/app');
    } else {
      navigate('/login');
    }
  };

  return (
    <div className="min-h-screen bg-brand-ivory dark:bg-brand-slate-shell text-stone-900 dark:text-stone-100 flex flex-col selection:bg-brand-teal/20 selection:text-brand-teal">
      {/* Top Navigation */}
      <header className="w-full border-b border-stone-200/80 dark:border-brand-slate-border bg-white/70 dark:bg-brand-slate-shell/80 backdrop-blur-md sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-lg bg-brand-teal flex items-center justify-center text-white shadow-md shadow-brand-teal/20">
              <Shield className="h-5 w-5" />
            </div>
            <div className="flex flex-col">
              <span className="font-mono font-bold tracking-wider text-base text-stone-900 dark:text-stone-100 flex items-center gap-1.5">
                RAMPART
                <span className="text-2xs font-mono font-medium px-1.5 py-0.2 rounded bg-brand-teal-soft text-brand-teal dark:bg-teal-950/60 dark:text-teal-300 border border-brand-teal/30">
                  SYSTEM CORE
                </span>
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 rounded-lg border border-stone-200 dark:border-brand-slate-border text-stone-600 dark:text-stone-300 hover:bg-stone-100 dark:hover:bg-slate-800 transition-colors"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
            </button>

            {isAuthenticated ? (
              <Button onClick={() => navigate('/app')} rightIcon={<ArrowRight className="h-4 w-4" />}>
                Go to Console
              </Button>
            ) : setupRequired ? (
              <Button onClick={() => navigate('/setup')} rightIcon={<ArrowRight className="h-4 w-4" />}>
                Initial Setup
              </Button>
            ) : (
              <Button onClick={() => navigate('/login')} rightIcon={<ArrowRight className="h-4 w-4" />}>
                Sign In
              </Button>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="flex-1 max-w-7xl mx-auto px-6 py-16 md:py-24 flex flex-col items-center text-center">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-mono font-medium bg-brand-teal-soft dark:bg-teal-950/50 text-brand-teal dark:text-teal-300 border border-brand-teal/30 mb-8 shadow-2xs">
          <span className="h-2 w-2 rounded-full bg-brand-teal animate-pulse" />
          Autonomous Progressive Rollout Safety Infrastructure
        </div>

        <h1 className="text-4xl sm:text-5xl md:text-6xl font-extrabold tracking-tight text-stone-900 dark:text-stone-100 max-w-4xl font-sans leading-[1.15]">
          Deterministic Validation & Safe Rollout Telemetry
        </h1>

        <p className="mt-6 text-base sm:text-lg text-stone-600 dark:text-stone-400 max-w-2xl leading-relaxed">
          RAMPART integrates Flagsmith feature flags and Prometheus observability through
          three deterministic layers: <strong className="text-stone-900 dark:text-stone-100">Gate</strong> pre-rollout
          verification, <strong className="text-stone-900 dark:text-stone-100">Guard</strong> telemetry risk evaluation,
          and <strong className="text-stone-900 dark:text-stone-100">Chronicle</strong> cryptographic evidence logging.
        </p>

        <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
          <Button size="lg" onClick={handleLaunch} rightIcon={<ArrowRight className="h-5 w-5" />}>
            Launch Operator Console
          </Button>
          <a
            href="https://github.com/Nithin-Bhargav-07/Rampart-demo"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md border border-stone-300 dark:border-brand-slate-border text-sm font-medium text-stone-700 dark:text-stone-200 hover:bg-stone-100 dark:hover:bg-slate-800 transition-colors shadow-2xs"
          >
            <Terminal className="h-4 w-4" />
            GitHub Repository
          </a>
        </div>

        {/* 3 Pillars: Gate -> Guard -> Chronicle */}
        <div className="mt-20 grid grid-cols-1 md:grid-cols-3 gap-6 w-full text-left">
          {/* Gate Card */}
          <div className="p-6 rounded-xl border border-stone-200/90 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card shadow-xs hover:border-brand-teal/50 transition-colors">
            <div className="h-10 w-10 rounded-lg bg-teal-50 dark:bg-teal-950/60 text-brand-teal dark:text-teal-400 flex items-center justify-center mb-4 border border-brand-teal/20">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div className="flex items-center justify-between mb-1">
              <h3 className="text-lg font-bold text-stone-900 dark:text-stone-100 font-sans">
                1. Gate
              </h3>
              <span className="text-2xs font-mono font-semibold uppercase px-2 py-0.5 rounded bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
                Pre-Rollout
              </span>
            </div>
            <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed">
              Deterministic validation of feature flag snapshots before release. Executes
              6 automated safety checks including allocation integrity, traffic sufficiency,
              and fallback safety.
            </p>
          </div>

          {/* Guard Card */}
          <div className="p-6 rounded-xl border border-stone-200/90 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card shadow-xs hover:border-brand-blue/50 transition-colors">
            <div className="h-10 w-10 rounded-lg bg-blue-50 dark:bg-blue-950/60 text-brand-blue dark:text-blue-400 flex items-center justify-center mb-4 border border-brand-blue/20">
              <Activity className="h-5 w-5" />
            </div>
            <div className="flex items-center justify-between mb-1">
              <h3 className="text-lg font-bold text-stone-900 dark:text-stone-100 font-sans">
                2. Guard
              </h3>
              <span className="text-2xs font-mono font-semibold uppercase px-2 py-0.5 rounded bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
                Operational Telemetry
              </span>
            </div>
            <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed">
              Continuous live evaluation against Prometheus metrics. Implements hysteresis
              dampening, cooldown timers, and conservative health checks to prevent alert flapping.
            </p>
          </div>

          {/* Chronicle Card */}
          <div className="p-6 rounded-xl border border-stone-200/90 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card shadow-xs hover:border-brand-teal/50 transition-colors">
            <div className="h-10 w-10 rounded-lg bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 flex items-center justify-center mb-4 border border-stone-200 dark:border-slate-700">
              <ScrollText className="h-5 w-5" />
            </div>
            <div className="flex items-center justify-between mb-1">
              <h3 className="text-lg font-bold text-stone-900 dark:text-stone-100 font-sans">
                3. Chronicle
              </h3>
              <span className="text-2xs font-mono font-semibold uppercase px-2 py-0.5 rounded bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 border border-stone-200 dark:border-slate-700">
                Cryptographic Audit
              </span>
            </div>
            <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed">
              Append-only tamper-evident event journal. Every decision, configuration snapshot,
              and telemetry evaluation is linked via SHA-256 cryptographic hashes for full traceability.
            </p>
          </div>
        </div>

        {/* Security & Architecture Highlights */}
        <div className="mt-16 w-full p-8 rounded-2xl border border-stone-200/80 dark:border-brand-slate-border bg-stone-50/60 dark:bg-brand-slate-card/40 text-left">
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-6">
            <div className="flex items-start gap-3">
              <Lock className="h-5 w-5 text-brand-teal shrink-0 mt-0.5" />
              <div>
                <h4 className="text-sm font-semibold text-stone-900 dark:text-stone-100">
                  Read-Only Flagsmith
                </h4>
                <p className="text-2xs text-stone-500 dark:text-stone-400 mt-0.5">
                  Never modifies remote flags; protects production state.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <Cpu className="h-5 w-5 text-brand-blue shrink-0 mt-0.5" />
              <div>
                <h4 className="text-sm font-semibold text-stone-900 dark:text-stone-100">
                  SSRF Protection
                </h4>
                <p className="text-2xs text-stone-500 dark:text-stone-400 mt-0.5">
                  Validates all outgoing connections against private network ranges.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <Database className="h-5 w-5 text-brand-teal shrink-0 mt-0.5" />
              <div>
                <h4 className="text-sm font-semibold text-stone-900 dark:text-stone-100">
                  PostgreSQL Persistence
                </h4>
                <p className="text-2xs text-stone-500 dark:text-stone-400 mt-0.5">
                  ACID transactional integrity with Alembic schema migrations.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <CheckCircle2 className="h-5 w-5 text-emerald-500 shrink-0 mt-0.5" />
              <div>
                <h4 className="text-sm font-semibold text-stone-900 dark:text-stone-100">
                  Session Hardening
                </h4>
                <p className="text-2xs text-stone-500 dark:text-stone-400 mt-0.5">
                  HttpOnly cookies, CSRF tokens, and zero token storage in localStorage.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="w-full border-t border-stone-200/80 dark:border-brand-slate-border py-6 text-center text-xs text-stone-500 dark:text-stone-400 font-mono">
        <p>RAMPART Command Center — Engineered for high-assurance progressive rollouts.</p>
      </footer>
    </div>
  );
};
