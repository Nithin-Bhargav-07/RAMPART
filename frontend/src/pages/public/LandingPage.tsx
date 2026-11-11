import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Shield,
  ShieldCheck,
  Activity,
  ArrowRight,
  ArrowUpRight,
  CheckCircle2,
  AlertTriangle,
  Clock,
  Database,
  Cpu,
  Terminal,
  Lock,
  Scale,
  ExternalLink,
  ChevronRight,
  Menu,
  X,
  Sun,
  Moon,
  Server,
  Hash,
  Check,
} from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Badge } from '../../components/ui/Badge';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import { getHealth, getReadiness } from '../../api/health';

export const LandingPage: React.FC = () => {
  const { isAuthenticated, setupRequired } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  // Navigation state
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [systemOnline, setSystemOnline] = useState<boolean | null>(null);

  // Interactive Product in Action tab (0: Gate, 1: Guard, 2: Chronicle)
  const [activeWorkflowStep, setActiveWorkflowStep] = useState<number>(0);

  // Interactive Operational Visibility facet
  const [activeVisibilityFacet, setActiveVisibilityFacet] = useState<'rollout' | 'telemetry' | 'recommendation' | 'chronicle'>('rollout');

  useEffect(() => {
    let isMounted = true;
    const checkSystem = async () => {
      try {
        const [health, readiness] = await Promise.all([getHealth(), getReadiness()]);
        if (isMounted) {
          setSystemOnline(health.status === 'ok' && readiness.database === 'connected');
        }
      } catch {
        if (isMounted) setSystemOnline(false);
      }
    };
    checkSystem();
    return () => {
      isMounted = false;
    };
  }, []);

  const scrollToSection = (id: string) => {
    setMobileMenuOpen(false);
    const element = document.getElementById(id);
    if (element) {
      element.scrollIntoView({ behavior: 'smooth' });
    }
  };

  const handlePrimaryCta = () => {
    if (setupRequired) {
      navigate('/setup');
    } else if (isAuthenticated) {
      navigate('/app');
    } else {
      navigate('/login');
    }
  };

  return (
    <div className="min-h-screen bg-brand-slate-shell text-stone-100 flex flex-col font-sans selection:bg-brand-teal/30 selection:text-teal-200">
      {/* =========================================================================
          SECTION A: NAVIGATION
          Dark frosted-glass header with anchor links, theme toggle, and auth actions
      ========================================================================= */}
      <header className="sticky top-0 z-50 w-full border-b border-brand-slate-border bg-brand-slate-shell/90 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-6 h-18 flex items-center justify-between">
          {/* Logo & Product Identity */}
          <div className="flex items-center gap-3.5">
            <a href="#" className="flex items-center gap-2.5 group">
              <div className="h-9 w-9 rounded-lg bg-brand-teal flex items-center justify-center text-white shadow-md shadow-brand-teal/25 group-hover:bg-brand-teal-light transition-colors">
                <Shield className="h-5 w-5" />
              </div>
              <div className="flex flex-col leading-tight">
                <span className="font-mono font-bold tracking-widest text-base text-white flex items-center gap-1.5">
                  RAMPART
                  <span className="text-3xs font-mono font-normal uppercase px-1.5 py-0.5 rounded bg-brand-teal/20 text-teal-300 border border-brand-teal/40">
                    CORE
                  </span>
                </span>
                <span className="text-3xs text-stone-400 font-mono tracking-wider uppercase">
                  Progressive Rollout Safety
                </span>
              </div>
            </a>
          </div>

          {/* Desktop Navigation Links */}
          <nav className="hidden md:flex items-center gap-7 text-xs font-medium text-stone-300">
            <button
              type="button"
              onClick={() => scrollToSection('workflow')}
              className="hover:text-white transition-colors"
            >
              Workflow
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('visibility')}
              className="hover:text-white transition-colors"
            >
              Visibility
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('capabilities')}
              className="hover:text-white transition-colors"
            >
              Capabilities
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('architecture')}
              className="hover:text-white transition-colors"
            >
              Architecture & Trust
            </button>
          </nav>

          {/* Right Action Group */}
          <div className="hidden md:flex items-center gap-3">
            {/* System Status Pill */}
            {systemOnline !== null && (
              <div
                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-3xs font-mono border ${
                  systemOnline
                    ? 'bg-emerald-950/40 text-emerald-300 border-emerald-800'
                    : 'bg-rose-950/40 text-rose-300 border-rose-800'
                }`}
                title={systemOnline ? 'Backend & PostgreSQL Connected' : 'Backend Disconnected'}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    systemOnline ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'
                  }`}
                />
                {systemOnline ? 'ONLINE' : 'DEGRADED'}
              </div>
            )}

            {/* Theme Toggle */}
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 rounded-lg border border-brand-slate-border text-stone-400 hover:text-white hover:bg-brand-slate-card transition-colors"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4 text-stone-300" />}
            </button>

            {/* Authentication Entry Actions */}
            {setupRequired ? (
              <>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => navigate('/login')}
                  className="text-stone-300 hover:text-white"
                >
                  Sign In
                </Button>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => navigate('/setup')}
                  rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
                  className="shadow-sm shadow-brand-teal/20"
                >
                  Create Admin Account
                </Button>
              </>
            ) : isAuthenticated ? (
              <Button
                variant="primary"
                size="sm"
                onClick={() => navigate('/app')}
                rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
              >
                Go to Console
              </Button>
            ) : (
              <Button
                variant="primary"
                size="sm"
                onClick={() => navigate('/login')}
                rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
              >
                Sign In
              </Button>
            )}
          </div>

          {/* Mobile Menu Hamburger */}
          <div className="flex md:hidden items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 rounded-lg border border-brand-slate-border text-stone-400"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
            </button>
            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              className="p-2 rounded-lg border border-brand-slate-border text-stone-300 hover:text-white"
              aria-label="Toggle menu"
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="md:hidden border-t border-brand-slate-border bg-brand-slate p-6 space-y-4 animate-in slide-in-from-top-4">
            <nav className="flex flex-col space-y-3 text-sm font-medium text-stone-300">
              <button
                type="button"
                onClick={() => scrollToSection('workflow')}
                className="text-left py-1 hover:text-white"
              >
                Workflow
              </button>
              <button
                type="button"
                onClick={() => scrollToSection('visibility')}
                className="text-left py-1 hover:text-white"
              >
                Visibility
              </button>
              <button
                type="button"
                onClick={() => scrollToSection('capabilities')}
                className="text-left py-1 hover:text-white"
              >
                Capabilities
              </button>
              <button
                type="button"
                onClick={() => scrollToSection('architecture')}
                className="text-left py-1 hover:text-white"
              >
                Architecture & Trust
              </button>
            </nav>

            <div className="pt-4 border-t border-brand-slate-border flex flex-col gap-2.5">
              {setupRequired ? (
                <>
                  <Button
                    variant="primary"
                    size="md"
                    onClick={() => {
                      setMobileMenuOpen(false);
                      navigate('/setup');
                    }}
                    rightIcon={<ArrowRight className="h-4 w-4" />}
                  >
                    Create Admin Account
                  </Button>
                  <Button
                    variant="outline"
                    size="md"
                    onClick={() => {
                      setMobileMenuOpen(false);
                      navigate('/login');
                    }}
                  >
                    Sign In
                  </Button>
                </>
              ) : (
                <Button
                  variant="primary"
                  size="md"
                  onClick={() => {
                    setMobileMenuOpen(false);
                    navigate(isAuthenticated ? '/app' : '/login');
                  }}
                  rightIcon={<ArrowRight className="h-4 w-4" />}
                >
                  {isAuthenticated ? 'Go to Console' : 'Sign In'}
                </Button>
              )}
            </div>
          </div>
        )}
      </header>

      {/* =========================================================================
          SECTION B: HERO SECTION (Dark Section)
          Positioning: "Make every rollout accountable. Before, during and after release."
      ========================================================================= */}
      <section className="relative w-full pt-16 pb-20 md:pt-24 md:pb-28 border-b border-brand-slate-border bg-gradient-to-b from-brand-slate-shell via-brand-slate to-brand-slate-shell overflow-hidden">
        {/* Subtle grid background pattern */}
        <div
          className="absolute inset-0 opacity-15 pointer-events-none"
          style={{
            backgroundImage: `radial-gradient(#243344 1px, transparent 1px)`,
            backgroundSize: '24px 24px',
          }}
        />

        <div className="max-w-7xl mx-auto px-6 relative z-10">
          <div className="flex flex-col items-center text-center max-w-4xl mx-auto">
            {/* Eyebrow Pill */}
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-mono font-medium bg-brand-teal/15 text-teal-300 border border-brand-teal/40 mb-8 shadow-xs">
              <span className="h-2 w-2 rounded-full bg-brand-teal animate-pulse" />
              <span>DETERMINISTIC ROLLOUT SAFETY INFRASTRUCTURE</span>
            </div>

            {/* Bold Editorial Headline */}
            <h1 className="text-4xl sm:text-6xl md:text-7xl font-extrabold tracking-tight text-white leading-[1.1] font-sans">
              Make every rollout accountable.{' '}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-teal-300 via-teal-100 to-blue-300">
                Before, during and after release.
              </span>
            </h1>

            {/* Supporting Subtitle */}
            <p className="mt-7 text-base sm:text-xl text-stone-300 max-w-3xl leading-relaxed font-sans font-light">
              RAMPART adds an evidence-driven safety layer around feature rollouts. Validate configurations before
              release, monitor live behaviour without alert flapping, and preserve the cryptographic evidence behind
              every operational decision.
            </p>

            {/* Call to Action Row */}
            <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
              <Button
                size="lg"
                onClick={handlePrimaryCta}
                rightIcon={<ArrowRight className="h-4 w-4" />}
                className="bg-brand-teal hover:bg-brand-teal-hover shadow-lg shadow-brand-teal/25 text-sm font-semibold"
              >
                {setupRequired ? 'Configure Root Administrator' : isAuthenticated ? 'Launch Operator Console' : 'Sign In to Console'}
              </Button>

              <button
                type="button"
                onClick={() => scrollToSection('workflow')}
                className="inline-flex items-center gap-2 px-6 py-3 rounded-md border border-brand-slate-border text-sm font-medium text-stone-200 hover:text-white hover:bg-brand-slate-card transition-colors shadow-xs"
              >
                Explore Safety Lifecycle
                <ChevronRight className="h-4 w-4 text-stone-400" />
              </button>
            </div>

            {/* Setup Callout Notice when unconfigured */}
            {setupRequired && (
              <div className="mt-5 inline-flex items-center gap-2 px-3 py-1 rounded-md bg-amber-950/40 border border-amber-800 text-amber-300 text-xs font-mono">
                <AlertTriangle className="h-3.5 w-3.5 text-amber-400" />
                Fresh Instance Detected — One-Time Administrator Setup Required
              </div>
            )}
          </div>

          {/* Product Interface Preview: Real Rollout & Decision Terminal */}
          <div className="mt-16 sm:mt-20 max-w-5xl mx-auto rounded-xl border border-brand-slate-border bg-brand-slate-card shadow-2xl overflow-hidden">
            {/* Terminal Window Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-brand-slate-border bg-brand-slate text-xs font-mono">
              <div className="flex items-center gap-2">
                <div className="h-3 w-3 rounded-full bg-rose-500/80" />
                <div className="h-3 w-3 rounded-full bg-amber-500/80" />
                <div className="h-3 w-3 rounded-full bg-emerald-500/80" />
                <span className="ml-2 text-stone-400 text-2xs truncate">
                  rampart-console // production-us-east // rollout-8f4a
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="px-2 py-0.5 rounded bg-emerald-950/60 text-emerald-300 border border-emerald-800 text-3xs font-semibold">
                  GATE: READY (6/6 INVARIANTS)
                </span>
                <span className="px-2 py-0.5 rounded bg-blue-950/60 text-blue-300 border border-blue-800 text-3xs font-semibold">
                  GUARD: PROCEED
                </span>
              </div>
            </div>

            {/* Terminal Body with Live Operational State Representation */}
            <div className="p-6 grid grid-cols-1 lg:grid-cols-12 gap-6 font-mono text-xs">
              {/* Left Column: Rollout Target & Variant Allocation (7 cols) */}
              <div className="lg:col-span-7 space-y-4">
                <div className="flex items-start justify-between">
                  <div>
                    <span className="text-3xs uppercase tracking-wider text-stone-400 font-semibold">
                      Target Feature Flag
                    </span>
                    <h3 className="text-sm font-bold text-white mt-0.5 flex items-center gap-2">
                      checkout_v2_express_payment
                      <Badge variant="teal" size="sm">CANARY (25%)</Badge>
                    </h3>
                  </div>
                  <span className="text-3xs text-stone-400">
                    Snap: <code className="text-teal-300">snap-9a4f21b7</code>
                  </span>
                </div>

                {/* Variant Allocation Visual Bar */}
                <div className="space-y-1.5 pt-1">
                  <div className="flex justify-between text-2xs text-stone-300">
                    <span>Control (Baseline): 75.0%</span>
                    <span>Treatment (Canary): 25.0%</span>
                  </div>
                  <div className="h-3 w-full rounded bg-brand-slate overflow-hidden flex border border-brand-slate-border">
                    <div style={{ width: '75%' }} className="bg-stone-600 transition-all" />
                    <div style={{ width: '25%' }} className="bg-brand-teal transition-all" />
                  </div>
                </div>

                {/* Gate Pre-Validation Checklist */}
                <div className="p-3.5 rounded-lg bg-brand-slate/80 border border-brand-slate-border space-y-2 text-2xs">
                  <div className="flex items-center justify-between text-stone-300 font-semibold border-b border-brand-slate-border pb-1.5">
                    <span className="flex items-center gap-1.5">
                      <ShieldCheck className="h-3.5 w-3.5 text-brand-teal" />
                      Gate Pre-Flight Invariant Validation
                    </span>
                    <span className="text-emerald-400 font-bold">ALL PASS</span>
                  </div>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-stone-400">
                    <div className="flex items-center gap-1.5">
                      <Check className="h-3 w-3 text-emerald-400" />
                      <span>Allocation Sum: 100.0%</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Check className="h-3 w-3 text-emerald-400" />
                      <span>Traffic Dwell: 1,420 req/m</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Check className="h-3 w-3 text-emerald-400" />
                      <span>Metric Sensitivity: Registered</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Check className="h-3 w-3 text-emerald-400" />
                      <span>Fallback Safety: Configured</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Right Column: Live Guard Telemetry & Prescriptive Action (5 cols) */}
              <div className="lg:col-span-5 p-4 rounded-lg bg-brand-slate border border-brand-slate-border flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between text-2xs mb-2">
                    <span className="text-stone-400 font-semibold uppercase tracking-wider">
                      Guard Telemetry Window
                    </span>
                    <span className="text-stone-500">5m sliding</span>
                  </div>

                  {/* Telemetry Metric Comparison */}
                  <div className="space-y-2 text-2xs mb-4">
                    <div className="flex justify-between items-center p-2 rounded bg-brand-slate-shell/80 border border-brand-slate-border">
                      <span className="text-stone-300">P99 Latency</span>
                      <span className="text-white font-bold">42ms <span className="text-stone-500 font-normal">(&lt; 120ms)</span></span>
                    </div>
                    <div className="flex justify-between items-center p-2 rounded bg-brand-slate-shell/80 border border-brand-slate-border">
                      <span className="text-stone-300">Error Rate</span>
                      <span className="text-emerald-400 font-bold">0.018% <span className="text-stone-500 font-normal">(&lt; 0.50%)</span></span>
                    </div>
                  </div>

                  {/* Prescriptive Recommendation Card */}
                  <div className="p-3 rounded-lg bg-emerald-950/40 border border-emerald-800 text-emerald-300 text-2xs space-y-1">
                    <div className="font-bold flex items-center justify-between">
                      <span className="flex items-center gap-1">
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                        DECISION: PROCEED
                      </span>
                      <span className="text-3xs text-emerald-400 font-mono">CONF: 99.4%</span>
                    </div>
                    <p className="text-stone-300 text-3xs font-sans leading-tight">
                      Metrics stable across 3 consecutive evaluation windows. Safe to promote canary to 50%.
                    </p>
                  </div>
                </div>

                {/* Chronicle SHA-256 Stamp */}
                <div className="mt-3 pt-2 border-t border-brand-slate-border flex items-center justify-between text-3xs text-stone-500 font-mono">
                  <span>SHA-256 Chain</span>
                  <span className="text-teal-400/80">8f4a10c...3d9e</span>
                </div>
              </div>
            </div>

            {/* Interface Banner Caption */}
            <div className="px-4 py-2 border-t border-brand-slate-border bg-brand-slate-shell/60 text-center text-3xs font-mono text-stone-400">
              Interactive Rollout Verification Preview • Demonstrative Data
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION C: METRICS & INTEGRATION STRIP (Light Section)
          Alternating contrast section inspired by bem's "Running in production today."
      ========================================================================= */}
      <section className="w-full py-16 bg-brand-ivory text-stone-900 border-b border-stone-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-brand-teal">
              Deterministic Invariants
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-stone-900 mt-1 font-sans">
              Rigorous safety numbers built into the engine.
            </h2>
          </div>

          {/* Big Editorial Metric Numbers */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 text-center pb-12 border-b border-stone-200">
            <div>
              <div className="text-4xl sm:text-5xl font-extrabold text-stone-900 font-sans tracking-tight">
                6
              </div>
              <div className="text-xs font-bold uppercase tracking-wider text-brand-teal mt-1 font-mono">
                Pre-Flight Invariants
              </div>
              <p className="text-xs text-stone-600 mt-1 max-w-xs mx-auto leading-relaxed">
                Mathematical checks executed before any traffic configuration can change.
              </p>
            </div>

            <div>
              <div className="text-4xl sm:text-5xl font-extrabold text-stone-900 font-sans tracking-tight">
                100%
              </div>
              <div className="text-xs font-bold uppercase tracking-wider text-brand-teal mt-1 font-mono">
                Read-Only Adapter
              </div>
              <p className="text-xs text-stone-600 mt-1 max-w-xs mx-auto leading-relaxed">
                Zero remote flag mutations. RAMPART never alters live Flagsmith state.
              </p>
            </div>

            <div>
              <div className="text-4xl sm:text-5xl font-extrabold text-stone-900 font-sans tracking-tight">
                SHA-256
              </div>
              <div className="text-xs font-bold uppercase tracking-wider text-brand-teal mt-1 font-mono">
                Hash Chaining
              </div>
              <p className="text-xs text-stone-600 mt-1 max-w-xs mx-auto leading-relaxed">
                Every snapshot, gate verification, and telemetry event is cryptographically linked.
              </p>
            </div>

            <div>
              <div className="text-4xl sm:text-5xl font-extrabold text-stone-900 font-sans tracking-tight">
                0ms
              </div>
              <div className="text-xs font-bold uppercase tracking-wider text-brand-teal mt-1 font-mono">
                User Path Overhead
              </div>
              <p className="text-xs text-stone-600 mt-1 max-w-xs mx-auto leading-relaxed">
                Out-of-band evaluation prevents any latency penalty on end-user traffic.
              </p>
            </div>
          </div>

          {/* Integration Ecosystem Badges */}
          <div className="pt-10 flex flex-wrap items-center justify-center gap-8 text-stone-500 font-mono text-xs">
            <span className="text-stone-400 font-semibold uppercase tracking-wider text-2xs">
              Directly Integrates With:
            </span>
            <div className="flex items-center gap-2 text-stone-800 font-semibold">
              <Cpu className="h-4 w-4 text-brand-teal" />
              <span>Flagsmith Management API</span>
            </div>
            <div className="flex items-center gap-2 text-stone-800 font-semibold">
              <Activity className="h-4 w-4 text-brand-blue" />
              <span>Prometheus Observability</span>
            </div>
            <div className="flex items-center gap-2 text-stone-800 font-semibold">
              <Database className="h-4 w-4 text-stone-700" />
              <span>PostgreSQL ACID Store</span>
            </div>
            <div className="flex items-center gap-2 text-stone-800 font-semibold">
              <Server className="h-4 w-4 text-emerald-700" />
              <span>FastAPI ASGI Core</span>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION D: ARCHITECTURAL PILLARS (Dark Section)
          "Composable. Predictable. Trustworthy."
      ========================================================================= */}
      <section className="w-full py-20 bg-brand-slate text-stone-100 border-b border-brand-slate-border">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-3xl mb-14">
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-white font-sans">
              Composable. Predictable. Trustworthy.
            </h2>
            <p className="mt-4 text-stone-300 text-base leading-relaxed font-light">
              Designed as independent, testable Unix-philosophy components that combine into an autonomous rollout control loop.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {/* Pillar 1: Gate */}
            <div className="p-7 rounded-xl border border-brand-slate-border bg-brand-slate-card hover:border-brand-teal/50 transition-colors flex flex-col justify-between">
              <div>
                <div className="h-10 w-10 rounded-lg bg-teal-950/60 border border-brand-teal/30 text-teal-400 flex items-center justify-center mb-5">
                  <Scale className="h-5 w-5" />
                </div>
                <h3 className="text-xl font-bold text-white mb-2 font-sans">
                  Gate: Pre-Flight Proof
                </h3>
                <p className="text-xs text-stone-300 leading-relaxed font-light">
                  A pure deterministic evaluation engine. Validates configuration snapshots before traffic exposure,
                  ensuring allocation percentages sum to 100%, traffic volume is statistically sufficient, and fallback
                  variants are fully registered.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-brand-slate-border flex items-center justify-between text-2xs font-mono text-teal-300">
                <span>Deterministic Verdict</span>
                <span className="font-bold">READY / BLOCKED</span>
              </div>
            </div>

            {/* Pillar 2: Guard */}
            <div className="p-7 rounded-xl border border-brand-slate-border bg-brand-slate-card hover:border-brand-blue/50 transition-colors flex flex-col justify-between">
              <div>
                <div className="h-10 w-10 rounded-lg bg-blue-950/60 border border-brand-blue/30 text-blue-400 flex items-center justify-center mb-5">
                  <Activity className="h-5 w-5" />
                </div>
                <h3 className="text-xl font-bold text-white mb-2 font-sans">
                  Guard: Telemetry Risk
                </h3>
                <p className="text-xs text-stone-300 leading-relaxed font-light">
                  Continuous operational telemetry monitoring. Evaluates live Prometheus PromQL metrics with
                  hysteresis dampening, cooldown timers, and consecutive-window requirements to eliminate alert
                  oscillation and premature rollbacks.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-brand-slate-border flex items-center justify-between text-2xs font-mono text-blue-300">
                <span>Hysteresis Decision</span>
                <span className="font-bold">PROCEED / HOLD / ROLLBACK</span>
              </div>
            </div>

            {/* Pillar 3: Chronicle */}
            <div className="p-7 rounded-xl border border-brand-slate-border bg-brand-slate-card hover:border-stone-500/50 transition-colors flex flex-col justify-between">
              <div>
                <div className="h-10 w-10 rounded-lg bg-stone-800 border border-stone-700 text-stone-300 flex items-center justify-center mb-5">
                  <Hash className="h-5 w-5" />
                </div>
                <h3 className="text-xl font-bold text-white mb-2 font-sans">
                  Chronicle: Audit Non-Repudiation
                </h3>
                <p className="text-xs text-stone-300 leading-relaxed font-light">
                  An append-only cryptographic event journal. Every configuration snapshot, invariant evaluation, and
                  telemetry recommendation is cryptographically chained via SHA-256 for provable governance and post-mortems.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-brand-slate-border flex items-center justify-between text-2xs font-mono text-stone-300">
                <span>Cryptographic Proof</span>
                <span className="font-bold">SHA-256 CHAINED</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION E: PRODUCT IN ACTION (Light Section)
          Horizontal connected workflow: Gate -> Guard -> Chronicle
      ========================================================================= */}
      <section id="workflow" className="w-full py-20 bg-brand-ivory text-stone-900 border-b border-stone-200 scroll-mt-16">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-3xl mb-12">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-brand-teal">
              Product in Action
            </span>
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-stone-900 mt-1 font-sans">
              How RAMPART secures your rollout lifecycle.
            </h2>
            <p className="mt-3 text-stone-600 text-base leading-relaxed">
              A single, connected feedback loop spanning pre-flight configuration, real-time telemetry observation,
              and cryptographic evidence storage.
            </p>
          </div>

          {/* Interactive Step Selector */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
            {[
              {
                step: '01',
                title: 'Gate Pre-Validation',
                tag: 'PRE-TRAFFIC',
                desc: 'Verify 6 deterministic invariants before enabling user traffic.',
              },
              {
                step: '02',
                title: 'Guard Live Telemetry',
                tag: 'DURING CANARY',
                desc: 'Evaluate live Prometheus metrics with stateful cooldown timers.',
              },
              {
                step: '03',
                title: 'Chronicle Audit Ledger',
                tag: 'AFTER DECISION',
                desc: 'Commit snapshot, metrics, and decisions to a cryptographic hash chain.',
              },
            ].map((item, idx) => (
              <button
                key={item.step}
                type="button"
                onClick={() => setActiveWorkflowStep(idx)}
                className={`p-5 rounded-xl border text-left transition-all ${
                  activeWorkflowStep === idx
                    ? 'bg-white border-brand-teal shadow-md ring-1 ring-brand-teal'
                    : 'bg-stone-50/70 border-stone-200/90 hover:bg-white text-stone-600'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-mono font-bold text-brand-teal">
                    STEP {item.step}
                  </span>
                  <span className="text-3xs font-mono px-2 py-0.5 rounded bg-stone-200/80 text-stone-700 font-semibold">
                    {item.tag}
                  </span>
                </div>
                <h4 className="text-sm font-bold text-stone-900 font-sans">{item.title}</h4>
                <p className="text-xs text-stone-600 mt-1 leading-relaxed">{item.desc}</p>
              </button>
            ))}
          </div>

          {/* Active Step Deep-Dive Showcase Box */}
          <div className="rounded-xl border border-stone-200 bg-white p-6 sm:p-8 shadow-sm">
            {activeWorkflowStep === 0 && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
                <div className="lg:col-span-6 space-y-4">
                  <Badge variant="teal">STAGE 1: GATE EVALUATION</Badge>
                  <h3 className="text-2xl font-bold text-stone-900 font-sans">
                    Never release an unverified flag configuration.
                  </h3>
                  <p className="text-xs sm:text-sm text-stone-600 leading-relaxed">
                    Gate retrieves the normalized Flagsmith configuration snapshot and executes 6 mathematical invariant checks.
                    If variant weights fail to equal 100%, if traffic volume is insufficient, or if the baseline shows active degradation,
                    Gate flags the rollout as <strong className="text-rose-700">BLOCKED</strong> before a single user encounters it.
                  </p>
                  <ul className="space-y-2 text-xs text-stone-700 font-mono">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-teal shrink-0" />
                      Strict percentage summation (no negative or &gt;100% allocations)
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-teal shrink-0" />
                      Fallback safety verification for client trait evaluation failures
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-teal shrink-0" />
                      Baseline error rate verification prior to treatment exposure
                    </li>
                  </ul>
                </div>
                <div className="lg:col-span-6 p-5 rounded-lg bg-stone-900 text-stone-200 font-mono text-2xs space-y-2 border border-stone-800">
                  <div className="text-stone-400">// Gate Pre-Flight Invariant Output</div>
                  <div className="text-emerald-400 font-bold">&gt; EVALUATING SNAPSHOT: snap-7c3a09</div>
                  <div className="text-stone-300">✓ Invariant 1 (Allocation Integrity): Sum = 100.0% [PASSED]</div>
                  <div className="text-stone-300">✓ Invariant 2 (Traffic Volume): 1,420 req/m &gt; 100 min [PASSED]</div>
                  <div className="text-stone-300">✓ Invariant 3 (Metric Sensitivity): 3 queries registered [PASSED]</div>
                  <div className="text-stone-300">✓ Invariant 4 (Variant Distribution): Control + Treatment [PASSED]</div>
                  <div className="text-stone-300">✓ Invariant 5 (Fallback Readiness): Default variant set [PASSED]</div>
                  <div className="text-stone-300">✓ Invariant 6 (Baseline Stability): Error rate 0.02% nominal [PASSED]</div>
                  <div className="mt-2 pt-2 border-t border-stone-800 text-emerald-300 font-bold">
                    GATE RESULT: READY FOR CANARY ALLOCATION (PROCEED)
                  </div>
                </div>
              </div>
            )}

            {activeWorkflowStep === 1 && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
                <div className="lg:col-span-6 space-y-4">
                  <Badge variant="blue">STAGE 2: GUARD MONITORING</Badge>
                  <h3 className="text-2xl font-bold text-stone-900 font-sans">
                    Continuous telemetry evaluation with hysteresis dampening.
                  </h3>
                  <p className="text-xs sm:text-sm text-stone-600 leading-relaxed">
                    Once a canary is live (e.g. 10%), Guard queries Prometheus for actual system response across a configurable sliding window.
                    Unlike simple alerts that flip-flop between warning and ok, Guard enforces minimum cooldown dwell times and requires
                    consecutive clean windows before approving promotion.
                  </p>
                  <ul className="space-y-2 text-xs text-stone-700 font-mono">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-blue shrink-0" />
                      PromQL latency percentiles (P50, P90, P99) and error rate tracking
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-blue shrink-0" />
                      Dual-threshold gating: warning holds vs critical rollbacks
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-blue shrink-0" />
                      Stateful cooldown timers prevent premature step progression
                    </li>
                  </ul>
                </div>
                <div className="lg:col-span-6 p-5 rounded-lg bg-stone-900 text-stone-200 font-mono text-2xs space-y-2 border border-stone-800">
                  <div className="text-stone-400">// Guard Observation Window (5 Minutes)</div>
                  <div className="text-blue-400 font-bold">&gt; OBSERVATION: CANARY ALLOCATION 25%</div>
                  <div className="text-stone-300">Target Metric: http_requests_duration_seconds:p99</div>
                  <div className="text-stone-300">Baseline: 38ms | Treatment: 42ms | Margin: +4ms (Nominal)</div>
                  <div className="text-stone-300">Error Budget Consumption: 1.2% / 100.0%</div>
                  <div className="text-stone-300">Cooldown Dwell: 00:04:45 / 00:05:00 (Active)</div>
                  <div className="text-stone-300">Consecutive Clean Windows: 2 / 2 required</div>
                  <div className="mt-2 pt-2 border-t border-stone-800 text-emerald-300 font-bold">
                    RECOMMENDATION: PROCEED (PROMOTE TO 50%)
                  </div>
                </div>
              </div>
            )}

            {activeWorkflowStep === 2 && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
                <div className="lg:col-span-6 space-y-4">
                  <Badge variant="teal">STAGE 3: CHRONICLE AUDIT LEDGER</Badge>
                  <h3 className="text-2xl font-bold text-stone-900 font-sans">
                    Tamper-evident proof for every rollout decision.
                  </h3>
                  <p className="text-xs sm:text-sm text-stone-600 leading-relaxed">
                    Chronicle packages the snapshot fingerprint, the 6 Gate test outcomes, the Prometheus telemetry window, and the operator's
                    decision into an append-only PostgreSQL record linked via SHA-256 hash chaining. If an incident occurs hours or weeks later,
                    you have verifiable cryptographic proof of why the rollout was approved.
                  </p>
                  <ul className="space-y-2 text-xs text-stone-700 font-mono">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-teal shrink-0" />
                      SHA-256 cryptographic linkage: prev_hash + payload = event_hash
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-teal shrink-0" />
                      Zero telemetry loss during database rebuilds or migrations
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-teal shrink-0" />
                      Provides indisputable root-cause data during post-incident reviews
                    </li>
                  </ul>
                </div>
                <div className="lg:col-span-6 p-5 rounded-lg bg-stone-900 text-stone-200 font-mono text-2xs space-y-2 border border-stone-800">
                  <div className="text-stone-400">// Chronicle Cryptographic Event Record</div>
                  <div className="text-teal-400 font-bold">&gt; EVENT ID: evt-018f4a10c9d7</div>
                  <div className="text-stone-300">event_type: ROLLOUT_CANARY_PROMOTED</div>
                  <div className="text-stone-300">prev_hash:  e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855</div>
                  <div className="text-stone-300">event_hash: 8f4a10c9d7a2283bf3589b21a814de3910c2830a84b01e9124a9193d9e80211a</div>
                  <div className="text-stone-300">evidence_kind: EVIDENCE_GUARD_TELEMETRY</div>
                  <div className="text-stone-300">signature_verified: true (Ledger intact)</div>
                  <div className="mt-2 pt-2 border-t border-stone-800 text-teal-300 font-bold">
                    STATUS: APPENDED TO IMMUTABLE AUDIT LEDGER
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION F: OPERATIONAL VISIBILITY (Dark Section)
          Realistic Product Interface Preview demonstrating:
          Rollout status, Risk indicators, Monitoring evidence, Operator recommendations
      ========================================================================= */}
      <section id="visibility" className="w-full py-20 bg-brand-slate-shell text-stone-100 border-b border-brand-slate-border scroll-mt-16">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-3xl mb-12">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-teal-400">
              Operational Visibility
            </span>
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-white mt-1 font-sans">
              Total transparency at every rollout milestone.
            </h2>
            <p className="mt-3 text-stone-400 text-base leading-relaxed font-light">
              No black boxes or hidden heuristics. Every decision recommendation is presented with the underlying telemetry,
              safety thresholds, and audit evidence.
            </p>
          </div>

          {/* Facet Navigation Tabs */}
          <div className="flex flex-wrap gap-2 mb-6 border-b border-brand-slate-border pb-3">
            {[
              { id: 'rollout', label: '1. Rollout State & Allocations' },
              { id: 'telemetry', label: '2. Live Risk Indicators' },
              { id: 'recommendation', label: '3. Operator Recommendations' },
              { id: 'chronicle', label: '4. Chronicle Audit Chain' },
            ].map((facet) => (
              <button
                key={facet.id}
                type="button"
                onClick={() => setActiveVisibilityFacet(facet.id as typeof activeVisibilityFacet)}
                className={`px-4 py-2 rounded-lg text-xs font-mono font-medium transition-all ${
                  activeVisibilityFacet === facet.id
                    ? 'bg-brand-teal text-white shadow-sm'
                    : 'bg-brand-slate-card text-stone-400 hover:text-white hover:bg-brand-slate border border-brand-slate-border'
                }`}
              >
                {facet.label}
              </button>
            ))}
          </div>

          {/* Interactive Interface Facet Display */}
          <div className="rounded-xl border border-brand-slate-border bg-brand-slate-card p-6 shadow-xl">
            {activeVisibilityFacet === 'rollout' && (
              <div className="space-y-6">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-brand-slate-border">
                  <div>
                    <span className="text-3xs uppercase tracking-wider text-stone-400 font-mono">
                      Feature Flag
                    </span>
                    <h3 className="text-base font-bold text-white font-mono flex items-center gap-2">
                      payment_orchestrator_v3
                      <span className="text-3xs px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800">
                        ACTIVE CANARY
                      </span>
                    </h3>
                  </div>
                  <div className="flex items-center gap-3 text-xs font-mono">
                    <span className="text-stone-400">Environment: <strong className="text-white">production</strong></span>
                    <span className="text-stone-400">Snapshot: <strong className="text-teal-300">snap-48a192b</strong></span>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 font-mono text-xs">
                  <div className="p-4 rounded-lg bg-brand-slate border border-brand-slate-border">
                    <span className="text-stone-400 text-3xs uppercase">Control Allocation</span>
                    <div className="text-lg font-bold text-white mt-1">70.0%</div>
                    <span className="text-stone-500 text-2xs">Variant: legacy_checkout</span>
                  </div>
                  <div className="p-4 rounded-lg bg-brand-slate border border-brand-teal/40">
                    <span className="text-teal-400 text-3xs uppercase">Treatment Canary</span>
                    <div className="text-lg font-bold text-teal-300 mt-1">30.0%</div>
                    <span className="text-stone-400 text-2xs">Variant: express_checkout_v3</span>
                  </div>
                  <div className="p-4 rounded-lg bg-brand-slate border border-brand-slate-border">
                    <span className="text-stone-400 text-3xs uppercase">Fallback Behavior</span>
                    <div className="text-lg font-bold text-emerald-400 mt-1">SAFE</div>
                    <span className="text-stone-500 text-2xs">Default: legacy_checkout</span>
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-brand-slate/60 border border-brand-slate-border text-2xs text-stone-400 flex items-center justify-between">
                  <span>Allocation Invariant: Sum equals 100.0% (Verified by Gate Engine)</span>
                  <span className="text-emerald-400 font-bold font-mono">100.00%</span>
                </div>
              </div>
            )}

            {activeVisibilityFacet === 'telemetry' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between pb-4 border-b border-brand-slate-border">
                  <h3 className="text-base font-bold text-white font-mono">
                    Prometheus Query Observations
                  </h3>
                  <span className="text-2xs font-mono text-stone-400">
                    Resolution: 15s • Sliding Window: 5m
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 font-mono text-xs">
                  <div className="p-4 rounded-lg bg-brand-slate border border-brand-slate-border space-y-2">
                    <div className="flex justify-between text-2xs">
                      <span className="text-stone-400">P99 LATENCY VS BUDGET</span>
                      <span className="text-emerald-400 font-bold">NOMINAL</span>
                    </div>
                    <div className="text-2xl font-bold text-white">41.8ms</div>
                    <div className="h-1.5 w-full bg-brand-slate-shell rounded overflow-hidden">
                      <div className="h-full bg-brand-teal" style={{ width: '35%' }} />
                    </div>
                    <span className="text-3xs text-stone-500">
                      Budget: 120ms • Delta from baseline: +3.2ms (+8%)
                    </span>
                  </div>

                  <div className="p-4 rounded-lg bg-brand-slate border border-brand-slate-border space-y-2">
                    <div className="flex justify-between text-2xs">
                      <span className="text-stone-400">HTTP 5XX ERROR RATE</span>
                      <span className="text-emerald-400 font-bold">STABLE</span>
                    </div>
                    <div className="text-2xl font-bold text-white">0.016%</div>
                    <div className="h-1.5 w-full bg-brand-slate-shell rounded overflow-hidden">
                      <div className="h-full bg-emerald-500" style={{ width: '12%' }} />
                    </div>
                    <span className="text-3xs text-stone-500">
                      Warning threshold: 0.50% • Critical threshold: 2.00%
                    </span>
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-brand-slate/60 border border-brand-slate-border text-2xs text-stone-400 flex items-center justify-between font-mono">
                  <span>SSRF Policy Check: Endpoint strictly validated against private IP blocks</span>
                  <span className="text-teal-400">PROTECTED</span>
                </div>
              </div>
            )}

            {activeVisibilityFacet === 'recommendation' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between pb-4 border-b border-brand-slate-border">
                  <h3 className="text-base font-bold text-white font-mono">
                    Guard Risk Assessment & Actionable Guidance
                  </h3>
                  <Badge variant="teal" size="sm">CONFIDENCE: HIGH (99.4%)</Badge>
                </div>

                <div className="p-5 rounded-lg bg-emerald-950/40 border border-emerald-800 text-emerald-200 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                      <span className="text-sm font-bold font-mono">RECOMMENDED ACTION: PROCEED</span>
                    </div>
                    <span className="text-xs font-mono px-2 py-0.5 rounded bg-emerald-900/60 border border-emerald-700">
                      Cooldown Expired (05:00 elapsed)
                    </span>
                  </div>
                  <p className="text-xs text-stone-300 font-sans leading-relaxed">
                    Telemetry evaluation indicates that all service performance invariants are comfortably within nominal bounds.
                    Zero threshold breaches have occurred across 3 consecutive 5-minute sampling windows. It is mathematically safe
                    to advance the canary allocation from 30% to 50%.
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 font-mono text-2xs">
                  <div className="p-3 rounded bg-brand-slate border border-brand-slate-border">
                    <span className="text-stone-400">Consecutive Windows</span>
                    <div className="text-white font-bold mt-0.5">3 / 2 Required</div>
                  </div>
                  <div className="p-3 rounded bg-brand-slate border border-brand-slate-border">
                    <span className="text-stone-400">Risk Score</span>
                    <div className="text-emerald-400 font-bold mt-0.5">0.04 (Low Risk)</div>
                  </div>
                  <div className="p-3 rounded bg-brand-slate border border-brand-slate-border">
                    <span className="text-stone-400">Rollback Trigger</span>
                    <div className="text-stone-300 font-bold mt-0.5">Disarmed</div>
                  </div>
                </div>
              </div>
            )}

            {activeVisibilityFacet === 'chronicle' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between pb-4 border-b border-brand-slate-border">
                  <h3 className="text-base font-bold text-white font-mono">
                    Recent Tamper-Evident Evidence Chain
                  </h3>
                  <span className="text-2xs font-mono text-emerald-400 flex items-center gap-1">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Chain Verified (SHA-256)
                  </span>
                </div>

                <div className="space-y-2.5 font-mono text-2xs">
                  {[
                    {
                      id: 'evt-018f4a10',
                      type: 'ROLLOUT_DECISION_PROCEED',
                      source: 'GuardOrchestrator',
                      time: '2 minutes ago',
                      hash: '8f4a10c9d7a2283bf3589b21a814de3910c2830a',
                    },
                    {
                      id: 'evt-018f49f2',
                      type: 'TELEMETRY_WINDOW_EVALUATED',
                      source: 'GuardEngine',
                      time: '7 minutes ago',
                      hash: '49f21b7e802a94f1082c91830192841029410941',
                    },
                    {
                      id: 'evt-018f49a1',
                      type: 'GATE_EVALUATION_PASSED',
                      source: 'GateEngine',
                      time: '12 minutes ago',
                      hash: '9a102c48192a8301928491823019284910294812',
                    },
                    {
                      id: 'evt-018f4970',
                      type: 'SNAPSHOT_RETRIEVED',
                      source: 'FlagsmithAdapter',
                      time: '15 minutes ago',
                      hash: '970a192840192849182301928491029481293810',
                    },
                  ].map((evt) => (
                    <div
                      key={evt.id}
                      className="p-3 rounded-lg bg-brand-slate border border-brand-slate-border flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                    >
                      <div className="flex items-center gap-2">
                        <Hash className="h-3.5 w-3.5 text-brand-teal shrink-0" />
                        <span className="text-white font-bold">{evt.type}</span>
                        <span className="text-stone-500 font-sans text-3xs">by {evt.source}</span>
                      </div>
                      <div className="flex items-center gap-4 text-stone-400">
                        <span className="text-teal-400/80 truncate max-w-xs">{evt.hash}...</span>
                        <span className="text-stone-500 shrink-0">{evt.time}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="mt-6 pt-3 border-t border-brand-slate-border text-center text-3xs font-mono text-stone-400">
              Interactive Product Interface Demonstration • Demonstrative Data
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION G: STRUCTURED CAPABILITIES (Light Section)
          What users accomplish with RAMPART
      ========================================================================= */}
      <section id="capabilities" className="w-full py-20 bg-brand-ivory text-stone-900 border-b border-stone-200 scroll-mt-16">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-3xl mb-14">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-brand-teal">
              System Capabilities
            </span>
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-stone-900 mt-1 font-sans">
              Engineered for progressive rollout safety.
            </h2>
            <p className="mt-3 text-stone-600 text-base leading-relaxed">
              Purpose-built capabilities designed to bridge feature flagging and observability into a reliable safety harness.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="p-6 rounded-xl border border-stone-200 bg-white shadow-xs">
              <div className="h-9 w-9 rounded-lg bg-teal-50 text-brand-teal flex items-center justify-center mb-4 border border-brand-teal/20">
                <Cpu className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 mb-2 font-sans">
                Flagsmith Management Adapter
              </h3>
              <p className="text-xs text-stone-600 leading-relaxed font-sans">
                Discovers projects, environments, and feature versioning (v1 & v2) via read-only endpoints.
                Computes deterministic configuration fingerprints with zero remote mutation risk.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 bg-white shadow-xs">
              <div className="h-9 w-9 rounded-lg bg-blue-50 text-brand-blue flex items-center justify-center mb-4 border border-brand-blue/20">
                <Activity className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 mb-2 font-sans">
                Prometheus Observability Engine
              </h3>
              <p className="text-xs text-stone-600 leading-relaxed font-sans">
                Executes native PromQL queries for latency percentiles, error rates, and traffic throughput.
                Parses Prometheus histogram formats and applies SSRF validation to every outbound call.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 bg-white shadow-xs">
              <div className="h-9 w-9 rounded-lg bg-emerald-50 text-emerald-700 flex items-center justify-center mb-4 border border-emerald-200">
                <Scale className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 mb-2 font-sans">
                Deterministic Gate Invariants
              </h3>
              <p className="text-xs text-stone-600 leading-relaxed font-sans">
                Evaluates 6 automated pre-flight mathematical checks. Verifies allocation sum integrity, traffic
                sufficiency, fallback readiness, and baseline stability before enabling user traffic.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 bg-white shadow-xs">
              <div className="h-9 w-9 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center mb-4 border border-amber-200">
                <Clock className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 mb-2 font-sans">
                Hysteresis & Cooldown Dampening
              </h3>
              <p className="text-xs text-stone-600 leading-relaxed font-sans">
                Prevents alert flapping through dual threshold gates and minimum stabilization dwell times.
                Requires multiple consecutive clean windows before recovering from a warning state.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 bg-white shadow-xs">
              <div className="h-9 w-9 rounded-lg bg-teal-50 text-brand-teal flex items-center justify-center mb-4 border border-brand-teal/20">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 mb-2 font-sans">
                Evidence-Backed Recommendations
              </h3>
              <p className="text-xs text-stone-600 leading-relaxed font-sans">
                Computes clear prescriptive operator guidance (PROCEED, HOLD, ROLLBACK) backed by real mathematical
                evidence, observed error budget consumption, and confidence scores.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 bg-white shadow-xs">
              <div className="h-9 w-9 rounded-lg bg-stone-100 text-stone-700 flex items-center justify-center mb-4 border border-stone-300">
                <Hash className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 mb-2 font-sans">
                Tamper-Evident Incident History
              </h3>
              <p className="text-xs text-stone-600 leading-relaxed font-sans">
                Preserves every snapshot, check result, and decision in an append-only PostgreSQL ledger chained
                with SHA-256 hashes, providing indisputable non-repudiation for compliance and post-mortems.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION H: ARCHITECTURE & TRUST (Dark Section)
          Real engineering guarantees without hype
      ========================================================================= */}
      <section id="architecture" className="w-full py-20 bg-brand-slate text-stone-100 border-b border-brand-slate-border scroll-mt-16">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-3xl mb-14">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-teal-400">
              Architecture & Security
            </span>
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-white mt-1 font-sans">
              Built for high-assurance infrastructure.
            </h2>
            <p className="mt-3 text-stone-300 text-base leading-relaxed font-light">
              RAMPART is self-hosted, deterministic, and built strictly within zero-trust architectural boundaries.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="p-6 rounded-xl border border-brand-slate-border bg-brand-slate-card">
              <div className="flex items-center gap-2 text-teal-400 font-mono text-xs font-bold mb-2">
                <Server className="h-4 w-4" />
                <span>SELF-HOSTED DEPLOYMENT</span>
              </div>
              <h4 className="text-base font-bold text-white mb-1.5 font-sans">Zero External Telemetry Leakage</h4>
              <p className="text-xs text-stone-400 leading-relaxed font-light">
                Deploys completely within your private cloud or VPC via Docker Compose or Kubernetes. No customer data or flag configs ever leave your network.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-brand-slate-border bg-brand-slate-card">
              <div className="flex items-center gap-2 text-teal-400 font-mono text-xs font-bold mb-2">
                <Database className="h-4 w-4" />
                <span>POSTGRESQL PERSISTENCE</span>
              </div>
              <h4 className="text-base font-bold text-white mb-1.5 font-sans">ACID Relational Storage</h4>
              <p className="text-xs text-stone-400 leading-relaxed font-light">
                Backed by robust PostgreSQL tables with Alembic schema migrations. Snapshots and Chronicle events are transactionally committed with strict schema constraints.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-brand-slate-border bg-brand-slate-card">
              <div className="flex items-center gap-2 text-teal-400 font-mono text-xs font-bold mb-2">
                <Lock className="h-4 w-4" />
                <span>READ-ONLY FLAGSMITH ADAPTER</span>
              </div>
              <h4 className="text-base font-bold text-white mb-1.5 font-sans">Immutable Remote Flags</h4>
              <p className="text-xs text-stone-400 leading-relaxed font-light">
                The Flagsmith adapter possesses zero mutating endpoints. It cannot create, update, or delete production flags, safeguarding against unauthorized changes.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-brand-slate-border bg-brand-slate-card">
              <div className="flex items-center gap-2 text-blue-400 font-mono text-xs font-bold mb-2">
                <Scale className="h-4 w-4" />
                <span>DETERMINISTIC EVALUATION</span>
              </div>
              <h4 className="text-base font-bold text-white mb-1.5 font-sans">Pure Mathematical Verification</h4>
              <p className="text-xs text-stone-400 leading-relaxed font-light">
                Policy decisions are computed using explicit, reproducible rules and hysteresis windows. No opaque AI models or unpredictable heuristic judgements.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-brand-slate-border bg-brand-slate-card">
              <div className="flex items-center gap-2 text-blue-400 font-mono text-xs font-bold mb-2">
                <ShieldCheck className="h-4 w-4" />
                <span>SSRF NETWORK PROTECTION</span>
              </div>
              <h4 className="text-base font-bold text-white mb-1.5 font-sans">Validated Outbound Routing</h4>
              <p className="text-xs text-stone-400 leading-relaxed font-light">
                All outbound HTTP requests to Flagsmith and Prometheus validate destination IPs against private/internal IP filters to prevent Server-Side Request Forgery.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-brand-slate-border bg-brand-slate-card">
              <div className="flex items-center gap-2 text-stone-300 font-mono text-xs font-bold mb-2">
                <Lock className="h-4 w-4" />
                <span>SESSION HARDENING</span>
              </div>
              <h4 className="text-base font-bold text-white mb-1.5 font-sans">Single-Admin Security Boundary</h4>
              <p className="text-xs text-stone-400 leading-relaxed font-light">
                Root operator authentication is secured via Argon2id password hashing, server-side HttpOnly cookies, in-memory CSRF tokens, and zero tokens stored in localStorage.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION I: FINAL CALL TO ACTION (High-Contrast Closing Section)
          Massive editorial typography inspired by bem's "Start free."
      ========================================================================= */}
      <section className="w-full py-24 md:py-32 bg-black text-white border-b border-brand-slate-border">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-4xl">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-teal-400">
              Deploy with Confidence
            </span>
            <h2 className="text-4xl sm:text-6xl md:text-7xl font-extrabold tracking-tight text-white mt-2 mb-6 font-sans leading-none">
              Zero blind rollouts.{' '}
              <span className="text-stone-500">
                Total operational accountability.
              </span>
            </h2>
            <p className="text-base sm:text-lg text-stone-300 max-w-2xl mb-10 font-light leading-relaxed font-sans">
              Connect your Flagsmith feature flags and Prometheus observability to RAMPART's deterministic safety layer today.
            </p>

            <div className="flex flex-wrap items-center gap-4">
              <Button
                size="lg"
                onClick={handlePrimaryCta}
                rightIcon={<ArrowRight className="h-4 w-4" />}
                className="bg-brand-teal hover:bg-brand-teal-hover shadow-xl shadow-brand-teal/20 text-sm font-semibold"
              >
                {setupRequired ? 'Create Administrator Account' : isAuthenticated ? 'Go to Operator Console' : 'Sign In to Console'}
              </Button>
              <a
                href="https://github.com/Nithin-Bhargav-07/Rampart-demo"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-md border border-stone-800 text-sm font-medium text-stone-300 hover:text-white hover:bg-stone-900 transition-colors"
              >
                <Terminal className="h-4 w-4" />
                View on GitHub
                <ArrowUpRight className="h-3.5 w-3.5 text-stone-500" />
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          FOOTER (Dark Multi-Column Footer)
      ========================================================================= */}
      <footer className="w-full py-14 bg-brand-slate-shell text-stone-400 font-sans text-xs border-t border-brand-slate-border">
        <div className="max-w-7xl mx-auto px-6">
          <div className="grid grid-cols-1 md:grid-cols-5 gap-10 pb-12 border-b border-brand-slate-border">
            {/* Brand Column */}
            <div className="md:col-span-2 space-y-4">
              <div className="flex items-center gap-2.5">
                <div className="h-8 w-8 rounded-lg bg-brand-teal flex items-center justify-center text-white">
                  <Shield className="h-4 w-4" />
                </div>
                <span className="font-mono font-bold tracking-widest text-base text-white">
                  RAMPART
                </span>
              </div>
              <p className="text-xs text-stone-400 max-w-sm leading-relaxed font-light">
                Risk-Aware Monitoring and Protection for Adaptive Rollouts and Treatments.
                A self-hosted safety engine bridging feature flags and observability.
              </p>
              {systemOnline !== null && (
                <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded bg-brand-slate border border-brand-slate-border text-3xs font-mono text-stone-300">
                  <span className={`h-1.5 w-1.5 rounded-full ${systemOnline ? 'bg-emerald-400' : 'bg-rose-400'}`} />
                  {systemOnline ? 'System Core: Online (PostgreSQL Ready)' : 'System Core: Degraded'}
                </div>
              )}
            </div>

            {/* Column 1: Engines */}
            <div className="space-y-3">
              <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-white">
                Safety Engines
              </h4>
              <ul className="space-y-2 text-stone-400">
                <li><button type="button" onClick={() => scrollToSection('workflow')} className="hover:text-white transition-colors">Gate Pre-Rollout</button></li>
                <li><button type="button" onClick={() => scrollToSection('workflow')} className="hover:text-white transition-colors">Guard Telemetry</button></li>
                <li><button type="button" onClick={() => scrollToSection('workflow')} className="hover:text-white transition-colors">Chronicle Journal</button></li>
                <li><button type="button" onClick={() => scrollToSection('visibility')} className="hover:text-white transition-colors">Operational Visibility</button></li>
              </ul>
            </div>

            {/* Column 2: Architecture */}
            <div className="space-y-3">
              <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-white">
                Architecture
              </h4>
              <ul className="space-y-2 text-stone-400">
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="hover:text-white transition-colors">Read-Only Adapter</button></li>
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="hover:text-white transition-colors">Prometheus PromQL</button></li>
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="hover:text-white transition-colors">PostgreSQL Persistence</button></li>
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="hover:text-white transition-colors">SHA-256 Ledger</button></li>
              </ul>
            </div>

            {/* Column 3: Resources */}
            <div className="space-y-3">
              <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-white">
                Repository
              </h4>
              <ul className="space-y-2 text-stone-400">
                <li>
                  <a
                    href="https://github.com/Nithin-Bhargav-07/Rampart-demo"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-white transition-colors inline-flex items-center gap-1"
                  >
                    GitHub Source <ExternalLink className="h-3 w-3" />
                  </a>
                </li>
                <li><span className="text-stone-500">MIT Open Source</span></li>
                <li><span className="text-stone-500">FastAPI + React 18</span></li>
              </ul>
            </div>
          </div>

          <div className="pt-8 flex flex-col sm:flex-row items-center justify-between text-3xs font-mono text-stone-500 gap-4">
            <p>© 2026 RAMPART Project. Autonomous Progressive Rollout Safety Infrastructure.</p>
            <p>Single-Administrator Session Hardening • Zero Token Storage in localStorage</p>
          </div>
        </div>
      </footer>
    </div>
  );
};
