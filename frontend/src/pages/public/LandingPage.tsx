import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ShieldCheck,
  Activity,
  ArrowRight,
  ArrowUpRight,
  CheckCircle2,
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
import { RampartLogo } from '../../components/ui/RampartLogo';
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
      navigate('/register');
    }
  };

  // Keyboard navigation for workflow tabs
  const handleWorkflowKeyDown = (e: React.KeyboardEvent, index: number) => {
    if (e.key === 'ArrowRight') {
      e.preventDefault();
      setActiveWorkflowStep((index + 1) % 3);
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault();
      setActiveWorkflowStep((index - 1 + 3) % 3);
    }
  };

  // Keyboard navigation for visibility facets
  const facets: ('rollout' | 'telemetry' | 'recommendation' | 'chronicle')[] = [
    'rollout',
    'telemetry',
    'recommendation',
    'chronicle',
  ];
  const handleFacetKeyDown = (e: React.KeyboardEvent, currentId: string) => {
    const currentIndex = facets.indexOf(currentId as (typeof facets)[number]);
    if (e.key === 'ArrowRight') {
      e.preventDefault();
      const nextIndex = (currentIndex + 1) % facets.length;
      setActiveVisibilityFacet(facets[nextIndex]);
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault();
      const prevIndex = (currentIndex - 1 + facets.length) % facets.length;
      setActiveVisibilityFacet(facets[prevIndex]);
    }
  };

  return (
    <div className="min-h-screen bg-brand-ivory text-stone-900 dark:bg-brand-slate-shell dark:text-stone-100 flex flex-col font-sans selection:bg-[#477BC4]/30 selection:text-[#202630] dark:selection:text-[#F1F3F6] transition-colors duration-200">
      {/* =========================================================================
          SECTION A: NAVIGATION
          Frosted-glass header with anchor links, theme toggle, and auth actions
      ========================================================================= */}
      <header className="sticky top-0 z-50 w-full border-b border-stone-200/90 bg-white/95 dark:border-brand-slate-border dark:bg-brand-slate-shell/95 backdrop-blur-md transition-colors duration-200">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          {/* Logo & Product Identity */}
          <div className="flex items-center">
            <a
              href="#"
              className="focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] rounded-lg"
              aria-label="RAMPART Home"
            >
              <RampartLogo iconSize="md" showWordmark={true} />
            </a>
          </div>

          {/* Desktop Navigation Links */}
          <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-stone-600 dark:text-stone-300" aria-label="Main Navigation">
            <button
              type="button"
              onClick={() => scrollToSection('workflow')}
              className="group relative py-1 text-sm font-medium text-stone-600 hover:text-stone-900 dark:text-stone-300 dark:hover:text-white transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] focus-visible:ring-offset-2 focus-visible:ring-offset-white dark:focus-visible:ring-offset-brand-slate-shell rounded"
            >
              Workflow
              <span className="absolute bottom-0 left-0 w-0 h-0.5 bg-[#477BC4] dark:bg-[#83A9E8] rounded-full transition-all duration-200 group-hover:w-full" />
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('visibility')}
              className="group relative py-1 text-sm font-medium text-stone-600 hover:text-stone-900 dark:text-stone-300 dark:hover:text-white transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] focus-visible:ring-offset-2 focus-visible:ring-offset-white dark:focus-visible:ring-offset-brand-slate-shell rounded"
            >
              Visibility
              <span className="absolute bottom-0 left-0 w-0 h-0.5 bg-[#477BC4] dark:bg-[#83A9E8] rounded-full transition-all duration-200 group-hover:w-full" />
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('capabilities')}
              className="group relative py-1 text-sm font-medium text-stone-600 hover:text-stone-900 dark:text-stone-300 dark:hover:text-white transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] focus-visible:ring-offset-2 focus-visible:ring-offset-white dark:focus-visible:ring-offset-brand-slate-shell rounded"
            >
              Capabilities
              <span className="absolute bottom-0 left-0 w-0 h-0.5 bg-[#477BC4] dark:bg-[#83A9E8] rounded-full transition-all duration-200 group-hover:w-full" />
            </button>
            <button
              type="button"
              onClick={() => scrollToSection('architecture')}
              className="group relative py-1 text-sm font-medium text-stone-600 hover:text-stone-900 dark:text-stone-300 dark:hover:text-white transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] focus-visible:ring-offset-2 focus-visible:ring-offset-white dark:focus-visible:ring-offset-brand-slate-shell rounded"
            >
              Architecture & Trust
              <span className="absolute bottom-0 left-0 w-0 h-0.5 bg-[#477BC4] dark:bg-[#83A9E8] rounded-full transition-all duration-200 group-hover:w-full" />
            </button>
          </nav>

          {/* Right Action Group */}
          <div className="hidden md:flex items-center gap-3">
            {/* Theme Toggle */}
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 rounded-lg border border-stone-300 dark:border-brand-slate-border text-stone-600 dark:text-stone-400 hover:text-stone-900 dark:hover:text-white hover:bg-stone-100 dark:hover:bg-brand-slate-card transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8]"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4 text-stone-600" />}
            </button>

            {/* Authentication Entry Actions */}
            {setupRequired ? (
              <>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => navigate('/login')}
                  className="text-stone-700 hover:text-stone-900 dark:text-stone-300 dark:hover:text-white"
                >
                  Sign In
                </Button>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => navigate('/setup')}
                  rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
                  className="shadow-sm shadow-xs"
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
              <div className="flex items-center gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => navigate('/login')}
                  className="text-stone-700 hover:text-stone-900 dark:text-stone-300 dark:hover:text-white"
                >
                  Sign In
                </Button>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => navigate('/register')}
                  rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
                  className="shadow-sm shadow-xs"
                >
                  Get Started
                </Button>
              </div>
            )}
          </div>

          {/* Mobile Menu Hamburger */}
          <div className="flex md:hidden items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 rounded-lg border border-stone-300 dark:border-brand-slate-border text-stone-600 dark:text-stone-400"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4 text-stone-600" />}
            </button>
            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              className="p-2 rounded-lg border border-stone-300 dark:border-brand-slate-border text-stone-700 hover:text-stone-900 dark:text-stone-300 dark:hover:text-white"
              aria-label="Toggle menu"
              aria-expanded={mobileMenuOpen}
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="md:hidden border-t border-stone-200 bg-stone-50 dark:border-brand-slate-border dark:bg-brand-slate p-6 space-y-4 animate-in slide-in-from-top-4">
            <nav className="flex flex-col space-y-2 text-sm font-medium text-stone-700 dark:text-stone-300">
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  scrollToSection('workflow');
                }}
                className="text-left py-2 px-1 hover:text-[#477BC4] dark:hover:text-[#83A9E8] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] rounded transition-colors"
              >
                Workflow
              </button>
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  scrollToSection('visibility');
                }}
                className="text-left py-2 px-1 hover:text-[#477BC4] dark:hover:text-[#83A9E8] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] rounded transition-colors"
              >
                Visibility
              </button>
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  scrollToSection('capabilities');
                }}
                className="text-left py-2 px-1 hover:text-[#477BC4] dark:hover:text-[#83A9E8] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] rounded transition-colors"
              >
                Capabilities
              </button>
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  scrollToSection('architecture');
                }}
                className="text-left py-2 px-1 hover:text-[#477BC4] dark:hover:text-[#83A9E8] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] rounded transition-colors"
              >
                Architecture & Trust
              </button>
            </nav>

            <div className="pt-4 border-t border-stone-200 dark:border-brand-slate-border flex flex-col gap-2.5">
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
              ) : isAuthenticated ? (
                <Button
                  variant="primary"
                  size="md"
                  onClick={() => {
                    setMobileMenuOpen(false);
                    navigate('/app');
                  }}
                  rightIcon={<ArrowRight className="h-4 w-4" />}
                >
                  Go to Console
                </Button>
              ) : (
                <div className="flex flex-col gap-2">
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
                  <Button
                    variant="primary"
                    size="md"
                    onClick={() => {
                      setMobileMenuOpen(false);
                      navigate('/register');
                    }}
                    rightIcon={<ArrowRight className="h-4 w-4" />}
                  >
                    Get Started
                  </Button>
                </div>
              )}
            </div>
          </div>
        )}
      </header>

      {/* =========================================================================
          SECTION B: HERO SECTION
          Positioning: "Deploy with confidence. Know what happens next."
      ========================================================================= */}
      <section className="relative w-full pt-14 pb-16 md:pt-20 md:pb-24 border-b border-stone-200/90 dark:border-brand-slate-border bg-brand-ivory dark:bg-brand-slate-shell overflow-hidden transition-colors duration-200">
        {/* Restrained architectural grid */}
        <div
          className="absolute inset-0 pointer-events-none opacity-40 dark:opacity-20 text-stone-400 dark:text-slate-700"
          style={{
            backgroundImage: `linear-gradient(to right, currentColor 1px, transparent 1px), linear-gradient(to bottom, currentColor 1px, transparent 1px)`,
            backgroundSize: '48px 48px',
            maskImage: 'radial-gradient(ellipse 75% 65% at 50% 30%, #000 60%, transparent 100%)',
            WebkitMaskImage: 'radial-gradient(ellipse 75% 65% at 50% 30%, #000 60%, transparent 100%)',
          }}
        />

        <div className="max-w-7xl mx-auto px-6 relative z-10">
          <div className="flex flex-col items-start text-left max-w-3xl">
            {/* Eyebrow Pill */}
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded text-2xs font-mono font-medium tracking-wider uppercase bg-[#EAF1FA] text-[#477BC4] border border-[#477BC4]/25 dark:bg-[#26364B] dark:text-[#83A9E8] dark:border-[#83A9E8]/35 mb-6 transition-colors">
              <span className="h-1.5 w-1.5 rounded-full bg-[#477BC4] dark:bg-[#83A9E8] animate-pulse" />
              <span>Deterministic Rollout Safety Infrastructure</span>
            </div>

            {/* Restrained Headline */}
            <h1 className="font-display tracking-tight text-3xl sm:text-5xl md:text-6xl font-medium sm:font-semibold text-stone-900 dark:text-brand-ivory leading-[1.08] max-w-2xl mb-5 transition-colors">
              Deploy with confidence.{' '}
              <span className="text-[#477BC4] dark:text-[#83A9E8]">Know what happens next.</span>
            </h1>

            {/* Supporting Subtitle */}
            <p className="text-base sm:text-lg text-stone-600 dark:text-stone-300 max-w-2xl leading-relaxed font-sans font-normal mb-8 transition-colors">
              A safety and evidence layer for feature rollouts. Validate configurations,
              monitor production behaviour and understand every operational decision.
            </p>

            {/* Call to Action Row */}
            <div className="flex flex-wrap items-center gap-4">
              <Button
                size="lg"
                onClick={handlePrimaryCta}
                rightIcon={<ArrowRight className="h-4 w-4" />}
                className="bg-[#477BC4] hover:bg-[#356BAF] dark:bg-[#83A9E8] dark:hover:bg-[#9AB9ED] text-white dark:text-[#111318] shadow-md text-sm font-semibold"
              >
                {setupRequired ? 'Configure Root Administrator' : isAuthenticated ? 'Launch Operator Console' : 'Sign In to Console'}
              </Button>

              <button
                type="button"
                onClick={() => scrollToSection('workflow')}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md border border-stone-300 dark:border-brand-slate-border text-sm font-medium text-stone-700 hover:text-stone-900 hover:bg-stone-100 dark:text-stone-300 dark:hover:text-white dark:hover:bg-brand-slate-card transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8]"
              >
                Explore Safety Lifecycle
                <ChevronRight className="h-4 w-4 text-stone-400 dark:text-stone-500" />
              </button>
            </div>
          </div>

          {/* Product Interface Preview: Real Rollout & Decision Terminal */}
          <div className="mt-10 sm:mt-12 max-w-5xl mx-auto rounded-xl border border-stone-200/90 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card shadow-xl dark:shadow-2xl overflow-hidden transition-colors">
            {/* Terminal Window Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-stone-200/90 dark:border-brand-slate-border bg-stone-100/90 dark:bg-brand-slate text-xs font-mono transition-colors">
              <div className="flex items-center gap-2">
                <div className="h-3 w-3 rounded-full bg-rose-500/80" />
                <div className="h-3 w-3 rounded-full bg-amber-500/80" />
                <div className="h-3 w-3 rounded-full bg-emerald-500/80" />
                <span className="ml-2 text-stone-500 dark:text-stone-400 text-2xs truncate">
                  rampart-console // production-us-east // rollout-8f4a
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800 text-3xs font-semibold">
                  GATE: READY (6/6 SCENARIOS PASS)
                </span>
                <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-800 border border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800 text-3xs font-semibold">
                  GUARD: CONTINUE
                </span>
              </div>
            </div>

            {/* Terminal Body with Live Operational State Representation */}
            <div className="p-6 grid grid-cols-1 lg:grid-cols-12 gap-6 font-mono text-xs">
              {/* Left Column: Rollout Target & Variant Allocation (7 cols) */}
              <div className="lg:col-span-7 space-y-4">
                <div className="flex items-start justify-between">
                  <div>
                    <span className="text-3xs uppercase tracking-wider text-stone-500 dark:text-stone-400 font-semibold">
                      Target Feature Flag
                    </span>
                    <h3 className="text-sm font-bold text-stone-900 dark:text-white mt-0.5 flex items-center gap-2">
                      checkout_v2_express_payment
                      <Badge variant="accent" size="sm">CANARY (25%)</Badge>
                    </h3>
                  </div>
                  <span className="text-3xs text-stone-500 dark:text-stone-400">
                    Snap: <code className="text-[#477BC4] dark:text-[#83A9E8] font-bold">snap-9a4f21b7</code>
                  </span>
                </div>

                {/* Variant Allocation Visual Bar */}
                <div className="space-y-1.5 pt-1">
                  <div className="flex justify-between text-2xs text-stone-600 dark:text-stone-300">
                    <span>Control (Baseline): 75.0%</span>
                    <span>Treatment (Canary): 25.0%</span>
                  </div>
                  <div className="h-3 w-full rounded bg-stone-200 dark:bg-brand-slate overflow-hidden flex border border-stone-300 dark:border-brand-slate-border">
                    <div style={{ width: '75%' }} className="bg-stone-400 dark:bg-stone-600" />
                    <div style={{ width: '25%' }} className="bg-[#477BC4] dark:bg-[#83A9E8]" />
                  </div>
                </div>

                {/* Gate Pre-Validation Failure Scenarios */}
                <div className="p-3.5 rounded-lg bg-stone-50 dark:bg-brand-slate/80 border border-stone-200 dark:border-brand-slate-border space-y-2 text-2xs transition-colors">
                  <div className="flex items-center justify-between text-stone-800 dark:text-stone-300 font-semibold border-b border-stone-200 dark:border-brand-slate-border pb-1.5">
                    <span className="flex items-center gap-1.5">
                      <ShieldCheck className="h-3.5 w-3.5 text-[#477BC4] dark:text-[#83A9E8]" />
                      Gate Pre-Rollout Failure Scenarios
                    </span>
                    <span className="text-emerald-600 dark:text-emerald-400 font-bold">ALL 6 PASS</span>
                  </div>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-stone-600 dark:text-stone-400">
                    <div className="flex items-center gap-1.5">
                      <Check className="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
                      <span>Normal Conditions: HEALTHY</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Check className="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
                      <span>Error Spike: AT_RISK Catch</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Check className="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
                      <span>Latency Spike: CRITICAL Catch</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Check className="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
                      <span>Low Traffic: Evidence Check</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Check className="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
                      <span>Stale Metrics: Lag Detected</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Check className="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
                      <span>Missing Telemetry: Gap Caught</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Right Column: Live Guard Telemetry & Prescriptive Action (5 cols) */}
              <div className="lg:col-span-5 p-4 rounded-lg bg-stone-50 dark:bg-brand-slate border border-stone-200 dark:border-brand-slate-border flex flex-col justify-between transition-colors">
                <div>
                  <div className="flex items-center justify-between text-2xs mb-2">
                    <span className="text-stone-500 dark:text-stone-400 font-semibold uppercase tracking-wider">
                      Guard Telemetry Window
                    </span>
                    <span className="text-stone-500 font-normal">5m sliding window</span>
                  </div>

                  {/* Telemetry Metric Comparison */}
                  <div className="space-y-2 text-2xs mb-4">
                    <div className="flex justify-between items-center p-2 rounded bg-white dark:bg-brand-slate-shell/80 border border-stone-200 dark:border-brand-slate-border">
                      <span className="text-stone-600 dark:text-stone-300">P95 Latency</span>
                      <span className="text-stone-900 dark:text-white font-bold">142ms <span className="text-stone-400 dark:text-stone-500 font-normal">(Threshold: 200ms)</span></span>
                    </div>
                    <div className="flex justify-between items-center p-2 rounded bg-white dark:bg-brand-slate-shell/80 border border-stone-200 dark:border-brand-slate-border">
                      <span className="text-stone-600 dark:text-stone-300">Error Rate</span>
                      <span className="text-emerald-600 dark:text-emerald-400 font-bold">0.012% <span className="text-stone-400 dark:text-stone-500 font-normal">(Threshold: 0.050%)</span></span>
                    </div>
                  </div>

                  {/* Prescriptive Recommendation Card */}
                  <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 text-2xs space-y-1 transition-colors">
                    <div className="font-bold flex items-center justify-between">
                      <span className="flex items-center gap-1 text-emerald-800 dark:text-emerald-300">
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                        RECOMMENDATION: CONTINUE
                      </span>
                      <span className="text-3xs text-emerald-700 dark:text-emerald-300 font-mono font-semibold">EVIDENCE: SUFFICIENT</span>
                    </div>
                    <p className="text-stone-600 dark:text-stone-300 text-3xs font-sans leading-tight">
                      Metrics stable across 2 consecutive 5-minute sampling windows. Ready for operator promotion.
                    </p>
                  </div>
                </div>

                {/* Chronicle SHA-256 Stamp */}
                <div className="mt-3 pt-2 border-t border-stone-200 dark:border-brand-slate-border flex items-center justify-between text-3xs text-stone-500 font-mono">
                  <span>Hash Chain Verified (SHA-256)</span>
                  <span className="text-[#477BC4] dark:text-[#83A9E8] font-semibold">8f4a10c...3d9e</span>
                </div>
              </div>
            </div>

            {/* Interface Banner Caption */}
            <div className="px-4 py-2 border-t border-stone-200/90 dark:border-brand-slate-border bg-stone-100/70 dark:bg-brand-slate-shell/60 text-center text-3xs font-mono text-stone-500 dark:text-stone-400">
              <span className="px-2 py-0.5 rounded bg-stone-200/80 dark:bg-brand-slate-border/50 text-stone-700 dark:text-stone-300">
                ILLUSTRATIVE PRODUCT PREVIEW • DEMONSTRATION DATA
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION C: METRICS & INTEGRATION STRIP
          Alternating contrast section
      ========================================================================= */}
      <section className="w-full py-16 bg-white dark:bg-brand-slate/60 text-stone-900 dark:text-stone-100 border-b border-stone-200/90 dark:border-brand-slate-border transition-colors duration-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-[#477BC4] dark:text-[#83A9E8]">
              Pre-Rollout & Operational Telemetry
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-stone-900 dark:text-white mt-1 font-sans">
              Rigorous safety checks built into the engine.
            </h2>
          </div>

          {/* Big Editorial Metric Numbers */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 text-center pb-12 border-b border-stone-200 dark:border-brand-slate-border">
            <div>
              <div className="text-4xl sm:text-5xl font-extrabold text-stone-900 dark:text-white font-sans tracking-tight">
                6
              </div>
              <div className="text-xs font-bold uppercase tracking-wider text-[#477BC4] dark:text-[#83A9E8] mt-1 font-mono">
                Pre-Rollout Scenarios
              </div>
              <p className="text-xs text-stone-600 dark:text-stone-400 mt-1 max-w-xs mx-auto leading-relaxed">
                Deterministic failure simulations evaluated through Guard before an operator proceeds.
              </p>
            </div>

            <div>
              <div className="text-4xl sm:text-5xl font-extrabold text-stone-900 dark:text-white font-sans tracking-tight">
                100%
              </div>
              <div className="text-xs font-bold uppercase tracking-wider text-[#477BC4] dark:text-[#83A9E8] mt-1 font-mono">
                Read-Only Adapter
              </div>
              <p className="text-xs text-stone-600 dark:text-stone-400 mt-1 max-w-xs mx-auto leading-relaxed">
                Zero remote flag mutations. RAMPART never alters live Flagsmith state.
              </p>
            </div>

            <div>
              <div className="text-4xl sm:text-5xl font-extrabold text-stone-900 dark:text-white font-sans tracking-tight">
                SHA-256
              </div>
              <div className="text-xs font-bold uppercase tracking-wider text-[#477BC4] dark:text-[#83A9E8] mt-1 font-mono">
                Hash Chaining
              </div>
              <p className="text-xs text-stone-600 dark:text-stone-400 mt-1 max-w-xs mx-auto leading-relaxed">
                Every snapshot, Gate assessment, and Guard recommendation is cryptographically chained.
              </p>
            </div>

            <div>
              <div className="text-4xl sm:text-5xl font-extrabold text-stone-900 dark:text-white font-sans tracking-tight">
                0ms
              </div>
              <div className="text-xs font-bold uppercase tracking-wider text-[#477BC4] dark:text-[#83A9E8] mt-1 font-mono">
                User Path Overhead
              </div>
              <p className="text-xs text-stone-600 dark:text-stone-400 mt-1 max-w-xs mx-auto leading-relaxed">
                Out-of-band evaluation prevents any latency penalty on end-user traffic.
              </p>
            </div>
          </div>

          {/* Integration Ecosystem Badges */}
          <div className="pt-10 flex flex-wrap items-center justify-center gap-8 text-stone-500 font-mono text-xs">
            <span className="text-stone-500 dark:text-stone-400 font-semibold uppercase tracking-wider text-2xs">
              Directly Integrates With:
            </span>
            <div className="flex items-center gap-2 text-stone-800 dark:text-stone-200 font-semibold">
              <Cpu className="h-4 w-4 text-[#477BC4] dark:text-[#83A9E8]" />
              <span>Flagsmith Management API</span>
            </div>
            <div className="flex items-center gap-2 text-stone-800 dark:text-stone-200 font-semibold">
              <Activity className="h-4 w-4 text-brand-blue dark:text-blue-400" />
              <span>Prometheus Observability</span>
            </div>
            <div className="flex items-center gap-2 text-stone-800 dark:text-stone-200 font-semibold">
              <Database className="h-4 w-4 text-stone-700 dark:text-stone-400" />
              <span>PostgreSQL ACID Store</span>
            </div>
            <div className="flex items-center gap-2 text-stone-800 dark:text-stone-200 font-semibold">
              <Server className="h-4 w-4 text-emerald-700 dark:text-emerald-400" />
              <span>FastAPI ASGI Core</span>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION D: ARCHITECTURAL PILLARS
          "Composable. Predictable. Trustworthy."
      ========================================================================= */}
      <section className="w-full py-20 bg-stone-100/70 dark:bg-brand-slate text-stone-900 dark:text-stone-100 border-b border-stone-200/90 dark:border-brand-slate-border transition-colors duration-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-3xl mb-14">
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-stone-900 dark:text-white font-sans">
              Composable. Predictable. Trustworthy.
            </h2>
            <p className="mt-4 text-stone-600 dark:text-stone-300 text-base leading-relaxed font-light">
              Designed as independent, testable Unix-philosophy components that combine into an autonomous rollout control loop.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {/* Pillar 1: Gate */}
            <div className="p-7 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card hover:border-[#477BC4]/50 dark:hover:border-[#83A9E8]/50 shadow-xs transition-colors flex flex-col justify-between">
              <div>
                <div className="h-10 w-10 rounded-lg bg-[#EAF1FA] dark:bg-[#26364B] border border-[#477BC4]/20 dark:border-[#83A9E8]/35 text-[#477BC4] dark:text-[#83A9E8] flex items-center justify-center mb-5">
                  <Scale className="h-5 w-5" />
                </div>
                <h3 className="text-xl font-bold text-stone-900 dark:text-white mb-2 font-sans">
                  Gate: Pre-Rollout Simulation
                </h3>
                <p className="text-xs text-stone-600 dark:text-stone-300 leading-relaxed font-light">
                  A deterministic scenario evaluation engine. Tests proposed rollout configurations against 6 simulated failure conditions
                  (error spikes, latency regressions, traffic dips, stale metrics, missing telemetry, and nominal baseline) to assess
                  operator readiness before release.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-stone-200 dark:border-brand-slate-border flex items-center justify-between text-2xs font-mono text-[#477BC4] dark:text-[#83A9E8]">
                <span>Readiness Assessment</span>
                <span className="font-bold">READY / WARNING / BLOCKED</span>
              </div>
            </div>

            {/* Pillar 2: Guard */}
            <div className="p-7 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card hover:border-brand-blue/50 shadow-xs transition-colors flex flex-col justify-between">
              <div>
                <div className="h-10 w-10 rounded-lg bg-blue-50 dark:bg-blue-950/60 border border-blue-200 dark:border-brand-blue/30 text-brand-blue dark:text-blue-400 flex items-center justify-center mb-5">
                  <Activity className="h-5 w-5" />
                </div>
                <h3 className="text-xl font-bold text-stone-900 dark:text-white mb-2 font-sans">
                  Guard: Telemetry Risk
                </h3>
                <p className="text-xs text-stone-600 dark:text-stone-300 leading-relaxed font-light">
                  Continuous operational telemetry monitoring. Evaluates live Prometheus PromQL metrics with
                  hysteresis dampening, cooldown timers, and consecutive-window requirements to eliminate alert
                  oscillation and premature rollbacks.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-stone-200 dark:border-brand-slate-border flex items-center justify-between text-2xs font-mono text-brand-blue dark:text-blue-300">
                <span>Operator Guidance</span>
                <span className="font-bold">CONTINUE / INVESTIGATE / PAUSE / ROLLBACK</span>
              </div>
            </div>

            {/* Pillar 3: Chronicle */}
            <div className="p-7 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card hover:border-stone-400 dark:hover:border-stone-500/50 shadow-xs transition-colors flex flex-col justify-between">
              <div>
                <div className="h-10 w-10 rounded-lg bg-stone-100 dark:bg-stone-800 border border-stone-200 dark:border-stone-700 text-stone-700 dark:text-stone-300 flex items-center justify-center mb-5">
                  <Hash className="h-5 w-5" />
                </div>
                <h3 className="text-xl font-bold text-stone-900 dark:text-white mb-2 font-sans">
                  Chronicle: Tamper-Evident History
                </h3>
                <p className="text-xs text-stone-600 dark:text-stone-300 leading-relaxed font-light">
                  An append-only event ledger. Every configuration snapshot, Gate assessment, and Guard recommendation is recorded in
                  sequence and linked via SHA-256 hash chaining, enabling post-incident verification of historical operational state.
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-stone-200 dark:border-brand-slate-border flex items-center justify-between text-2xs font-mono text-stone-700 dark:text-stone-300">
                <span>Tamper-Evident Chain</span>
                <span className="font-bold">SHA-256 CHAINED</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION E: PRODUCT IN ACTION (Workflow)
          Horizontal connected workflow: Gate -> Guard -> Chronicle
      ========================================================================= */}
      <section id="workflow" className="w-full py-20 bg-white dark:bg-brand-slate-shell text-stone-900 dark:text-stone-100 border-b border-stone-200/90 dark:border-brand-slate-border scroll-mt-16 transition-colors duration-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-3xl mb-12">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-[#477BC4] dark:text-[#83A9E8]">
              Product in Action
            </span>
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-stone-900 dark:text-white mt-1 font-sans">
              How RAMPART secures your rollout lifecycle.
            </h2>
            <p className="mt-3 text-stone-600 dark:text-stone-400 text-base leading-relaxed">
              A connected workflow spanning pre-flight failure simulation, real-time telemetry observation with hysteresis,
              and tamper-evident evidence recording.
            </p>
          </div>

          {/* Interactive Step Selector with ARIA Tabs */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8" role="tablist" aria-label="Product Workflow Stages">
            {[
              {
                step: '01',
                title: 'Gate Pre-Validation',
                tag: 'PRE-TRAFFIC',
                desc: 'Simulate 6 failure scenarios before adjusting traffic in Flagsmith.',
              },
              {
                step: '02',
                title: 'Guard Live Telemetry',
                tag: 'DURING CANARY',
                desc: 'Evaluate live Prometheus metrics with stateful cooldown timers.',
              },
              {
                step: '03',
                title: 'Chronicle Evidence History',
                tag: 'AFTER DECISION',
                desc: 'Record snapshot, metrics, and decisions in a SHA-256 hash chain.',
              },
            ].map((item, idx) => (
              <button
                key={item.step}
                type="button"
                role="tab"
                id={`workflow-tab-${idx}`}
                aria-selected={activeWorkflowStep === idx}
                aria-controls={`workflow-panel-${idx}`}
                tabIndex={activeWorkflowStep === idx ? 0 : -1}
                onClick={() => setActiveWorkflowStep(idx)}
                onKeyDown={(e) => handleWorkflowKeyDown(e, idx)}
                className={`p-5 rounded-xl border text-left transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] ${
                  activeWorkflowStep === idx
                    ? 'bg-[#EAF1FA]/60 dark:bg-[#26364B] border-[#477BC4] dark:border-[#83A9E8] shadow-sm ring-1 ring-[#477BC4] dark:ring-[#83A9E8]'
                    : 'bg-stone-50/80 dark:bg-brand-slate/40 border-stone-200/90 dark:border-brand-slate-border hover:bg-stone-100/70 dark:hover:bg-brand-slate-card/60 text-stone-600 dark:text-stone-400'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-mono font-bold text-[#477BC4] dark:text-[#83A9E8]">
                    STEP {item.step}
                  </span>
                  <span className="text-3xs font-mono px-2 py-0.5 rounded bg-stone-200/80 dark:bg-stone-800 text-stone-700 dark:text-stone-300 font-semibold">
                    {item.tag}
                  </span>
                </div>
                <h4 className="text-sm font-bold text-stone-900 dark:text-white font-sans">{item.title}</h4>
                <p className="text-xs text-stone-600 dark:text-stone-400 mt-1 leading-relaxed">{item.desc}</p>
              </button>
            ))}
          </div>

          {/* Active Step Deep-Dive Showcase Box with ARIA Tabpanel */}
          <div
            className="rounded-xl border border-stone-200 dark:border-brand-slate-border bg-stone-50/50 dark:bg-brand-slate-card/80 p-6 sm:p-8 shadow-xs dark:shadow-xl overflow-hidden transition-colors"
            role="tabpanel"
            id={`workflow-panel-${activeWorkflowStep}`}
            aria-labelledby={`workflow-tab-${activeWorkflowStep}`}
          >
            {activeWorkflowStep === 0 && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
                <div className="lg:col-span-6 space-y-4">
                  <Badge variant="accent">STAGE 1: GATE PRE-ROLLOUT VALIDATION</Badge>
                  <h3 className="text-2xl font-bold text-stone-900 dark:text-white font-sans">
                    Evaluate failure scenarios before advancing a rollout.
                  </h3>
                  <p className="text-xs sm:text-sm text-stone-600 dark:text-stone-300 leading-relaxed">
                    Gate inspects proposed rollout configurations (validating variant percentages and Prometheus label safety) and
                    runs 6 deterministic failure simulations through the Guard engine. It produces an evidence-backed assessment
                    (READY, WARNING, or BLOCKED) so operators can verify that alert thresholds and recovery logic behave as expected
                    before manual traffic changes are published in Flagsmith.
                  </p>
                  <ul className="space-y-2 text-xs text-stone-700 dark:text-stone-300 font-mono">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-[#55A985] shrink-0" />
                      Static configuration checks (non-negative weights, distinct variants)
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-[#55A985] shrink-0" />
                      6 simulated failure conditions tested through real Guard logic
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-[#55A985] shrink-0" />
                      Readiness assessment informs operator decisions without mutating Flagsmith
                    </li>
                  </ul>
                </div>
                <div className="lg:col-span-6 p-5 rounded-lg bg-stone-900 dark:bg-brand-slate-shell text-stone-200 font-mono text-2xs space-y-2 border border-stone-800 dark:border-brand-slate-border overflow-hidden">
                  <div className="text-stone-400">// Gate Pre-Rollout Scenario Output</div>
                  <div className="text-emerald-400 font-bold">&gt; EVALUATING SNAPSHOT: snap-7c3a09</div>
                  <div className="text-stone-300">✓ Scenario 1 (Normal Rollout): HEALTHY baseline confirmed [PASSED]</div>
                  <div className="text-stone-300">✓ Scenario 2 (Error Degradation): Correctly triggers AT_RISK [PASSED]</div>
                  <div className="text-stone-300">✓ Scenario 3 (Latency Degradation): Correctly triggers CRITICAL [PASSED]</div>
                  <div className="text-stone-300">✓ Scenario 4 (Insufficient Traffic): Catches INSUFFICIENT_EVIDENCE [PASSED]</div>
                  <div className="text-stone-300">✓ Scenario 5 (Stale Metrics): Telemetry lag detected [PASSED]</div>
                  <div className="text-stone-300">✓ Scenario 6 (Missing Monitoring): Telemetry omission caught [PASSED]</div>
                  <div className="mt-2 pt-2 border-t border-stone-800 dark:border-brand-slate-border text-emerald-300 font-bold">
                    GATE ASSESSMENT: READY (Pre-rollout scenarios validated)
                  </div>
                </div>
              </div>
            )}

            {activeWorkflowStep === 1 && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
                <div className="lg:col-span-6 space-y-4">
                  <Badge variant="blue">STAGE 2: GUARD MONITORING</Badge>
                  <h3 className="text-2xl font-bold text-stone-900 dark:text-white font-sans">
                    Continuous telemetry evaluation with hysteresis dampening.
                  </h3>
                  <p className="text-xs sm:text-sm text-stone-600 dark:text-stone-300 leading-relaxed">
                    Once a canary is active, Guard queries Prometheus for actual system response across a configurable sliding window.
                    Unlike simple alert rules that flap on transient spikes, Guard enforces minimum cooldown dwell times and requires
                    consecutive clean windows before recommending rollout continuation.
                  </p>
                  <ul className="space-y-2 text-xs text-stone-700 dark:text-stone-300 font-mono">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-blue dark:text-blue-400 shrink-0" />
                      PromQL latency percentiles (P50, P90, P95) and error rate tracking
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-blue dark:text-blue-400 shrink-0" />
                      Dual-threshold gating: warning investigation vs critical rollback advice
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-brand-blue dark:text-blue-400 shrink-0" />
                      Stateful cooldown timers prevent premature rollout step progression
                    </li>
                  </ul>
                </div>
                <div className="lg:col-span-6 p-5 rounded-lg bg-stone-900 dark:bg-brand-slate-shell text-stone-200 font-mono text-2xs space-y-2 border border-stone-800 dark:border-brand-slate-border overflow-hidden">
                  <div className="text-stone-400">// Guard Observation Window (5 Minutes)</div>
                  <div className="text-blue-400 font-bold">&gt; OBSERVATION: CANARY ALLOCATION 25%</div>
                  <div className="text-stone-300">Target Metric: http_requests_duration_seconds:p95</div>
                  <div className="text-stone-300">Observed: 142ms | Configured Threshold: 200ms (Nominal)</div>
                  <div className="text-stone-300">Observed Error Rate: 0.012% | Threshold: 0.050%</div>
                  <div className="text-stone-300">Cooldown Dwell: 00:04:45 / 00:05:00 (Elapsed)</div>
                  <div className="text-stone-300">Consecutive Clean Windows: 2 / 2 required</div>
                  <div className="mt-2 pt-2 border-t border-stone-800 dark:border-brand-slate-border text-emerald-300 font-bold">
                    RECOMMENDATION: CONTINUE (Safe for operator to advance)
                  </div>
                </div>
              </div>
            )}

            {activeWorkflowStep === 2 && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
                <div className="lg:col-span-6 space-y-4">
                  <Badge variant="accent">STAGE 3: CHRONICLE EVIDENCE RECORDING</Badge>
                  <h3 className="text-2xl font-bold text-stone-900 dark:text-white font-sans">
                    Preserve tamper-evident context behind every operational event.
                  </h3>
                  <p className="text-xs sm:text-sm text-stone-600 dark:text-stone-300 leading-relaxed">
                    Chronicle packages configuration snapshots, Gate simulation outcomes, telemetry observation summaries, and operator
                    decisions into an append-only PostgreSQL table linked via SHA-256 hash chaining. If an incident is reviewed later,
                    the sequential hash chain allows verification that historical records were not altered retroactively.
                  </p>
                  <ul className="space-y-2 text-xs text-stone-700 dark:text-stone-300 font-mono">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-[#55A985] shrink-0" />
                      SHA-256 hash chaining: envelope and payload cryptographically linked
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-[#55A985] shrink-0" />
                      Append-only event history stored directly in PostgreSQL
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="h-4 w-4 text-[#55A985] shrink-0" />
                      Provides verifiable evidence during post-incident investigations
                    </li>
                  </ul>
                </div>
                <div className="lg:col-span-6 p-5 rounded-lg bg-stone-900 dark:bg-brand-slate-shell text-stone-200 font-mono text-2xs space-y-2 border border-stone-800 dark:border-brand-slate-border overflow-hidden">
                  <div className="text-stone-400">// Chronicle Event Envelope (SHA-256 Chained)</div>
                  <div className="text-[#83A9E8] font-bold">&gt; EVENT ID: evt-018f4a10c9d7</div>
                  <div className="text-stone-300">event_type: ROLLOUT_CANARY_PROMOTED</div>
                  <div className="text-stone-300 break-all">
                    <span className="text-stone-500">prev_hash:  </span>e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
                  </div>
                  <div className="text-stone-300 break-all">
                    <span className="text-stone-500">event_hash: </span>8f4a10c9d7a2283bf3589b21a814de3910c2830a84b01e9124a9193d9e80211a
                  </div>
                  <div className="text-stone-300">evidence_kind: EVIDENCE_GUARD_TELEMETRY</div>
                  <div className="text-stone-300">chain_verified: true (Sequential hash linkage valid)</div>
                  <div className="mt-2 pt-2 border-t border-stone-800 dark:border-brand-slate-border text-[#83A9E8] font-bold">
                    STATUS: COMMITTED TO TAMPER-EVIDENT EVENT HISTORY
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION F: OPERATIONAL VISIBILITY
          Realistic Product Interface Preview demonstrating:
          Rollout status, Risk indicators, Monitoring evidence, Operator recommendations
      ========================================================================= */}
      <section id="visibility" className="w-full py-20 bg-stone-100/70 dark:bg-brand-slate-shell text-stone-900 dark:text-stone-100 border-b border-stone-200/90 dark:border-brand-slate-border scroll-mt-16 transition-colors duration-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-3xl mb-12">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-[#477BC4] dark:text-[#83A9E8]">
              Operational Visibility
            </span>
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-stone-900 dark:text-white mt-1 font-sans">
              Total transparency at every rollout milestone.
            </h2>
            <p className="mt-3 text-stone-600 dark:text-stone-400 text-base leading-relaxed font-light">
              No black boxes or hidden heuristics. Every decision recommendation is presented with observed telemetry,
              configured policy thresholds, and audit evidence.
            </p>
          </div>

          {/* Facet Navigation Tabs with ARIA */}
          <div className="flex flex-wrap gap-2 mb-6 border-b border-stone-200 dark:border-brand-slate-border pb-3" role="tablist" aria-label="Operational Facet Tabs">
            {[
              { id: 'rollout', label: '1. Rollout State & Allocations' },
              { id: 'telemetry', label: '2. Live Risk Indicators' },
              { id: 'recommendation', label: '3. Operator Recommendations' },
              { id: 'chronicle', label: '4. Chronicle Audit Chain' },
            ].map((facet) => (
              <button
                key={facet.id}
                type="button"
                role="tab"
                id={`facet-tab-${facet.id}`}
                aria-selected={activeVisibilityFacet === facet.id}
                aria-controls={`facet-panel-${facet.id}`}
                tabIndex={activeVisibilityFacet === facet.id ? 0 : -1}
                onClick={() => setActiveVisibilityFacet(facet.id as typeof activeVisibilityFacet)}
                onKeyDown={(e) => handleFacetKeyDown(e, facet.id)}
                className={`px-4 py-2 rounded-lg text-xs font-mono font-medium transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] ${
                  activeVisibilityFacet === facet.id
                    ? 'bg-[#477BC4] dark:bg-[#83A9E8] text-white dark:text-[#111318] shadow-sm'
                    : 'bg-white dark:bg-brand-slate-card text-stone-600 dark:text-stone-400 hover:text-stone-900 dark:hover:text-white hover:bg-stone-50 dark:hover:bg-brand-slate border border-stone-200 dark:border-brand-slate-border'
                }`}
              >
                {facet.label}
              </button>
            ))}
          </div>

          {/* Interactive Interface Facet Display with ARIA Tabpanel */}
          <div
            className="rounded-xl border border-stone-200 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card p-6 shadow-md dark:shadow-xl overflow-hidden transition-colors"
            role="tabpanel"
            id={`facet-panel-${activeVisibilityFacet}`}
            aria-labelledby={`facet-tab-${activeVisibilityFacet}`}
          >
            {activeVisibilityFacet === 'rollout' && (
              <div className="space-y-6">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-stone-200 dark:border-brand-slate-border">
                  <div>
                    <span className="text-3xs uppercase tracking-wider text-stone-500 dark:text-stone-400 font-mono">
                      Feature Flag
                    </span>
                    <h3 className="text-base font-bold text-stone-900 dark:text-white font-mono flex items-center gap-2">
                      payment_orchestrator_v3
                      <span className="text-3xs px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200 dark:bg-emerald-950 dark:text-emerald-300 dark:border-emerald-800">
                        ACTIVE CANARY
                      </span>
                    </h3>
                  </div>
                  <div className="flex items-center gap-3 text-xs font-mono">
                    <span className="text-stone-500 dark:text-stone-400">Environment: <strong className="text-stone-800 dark:text-white">production</strong></span>
                    <span className="text-stone-500 dark:text-stone-400">Snapshot: <strong className="text-[#477BC4] dark:text-[#83A9E8]">snap-48a192b</strong></span>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 font-mono text-xs">
                  <div className="p-4 rounded-lg bg-stone-50 dark:bg-brand-slate border border-stone-200 dark:border-brand-slate-border transition-colors">
                    <span className="text-stone-500 dark:text-stone-400 text-3xs uppercase">Control Allocation</span>
                    <div className="text-lg font-bold text-stone-900 dark:text-white mt-1">70.0%</div>
                    <span className="text-stone-500 text-2xs">Variant: legacy_checkout</span>
                  </div>
                  <div className="p-4 rounded-lg bg-stone-50 dark:bg-brand-slate border border-[#477BC4]/30 dark:border-[#83A9E8]/35 transition-colors">
                    <span className="text-[#477BC4] dark:text-[#83A9E8] text-3xs uppercase">Treatment Canary</span>
                    <div className="text-lg font-bold text-[#477BC4] dark:text-[#83A9E8] mt-1">30.0%</div>
                    <span className="text-stone-500 dark:text-stone-400 text-2xs">Variant: express_checkout_v3</span>
                  </div>
                  <div className="p-4 rounded-lg bg-stone-50 dark:bg-brand-slate border border-stone-200 dark:border-brand-slate-border transition-colors">
                    <span className="text-stone-500 dark:text-stone-400 text-3xs uppercase">Fallback Behavior</span>
                    <div className="text-lg font-bold text-emerald-600 dark:text-emerald-400 mt-1">DEFINED</div>
                    <span className="text-stone-500 text-2xs">Default: legacy_checkout</span>
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-stone-50 dark:bg-brand-slate/60 border border-stone-200 dark:border-brand-slate-border text-2xs text-stone-600 dark:text-stone-400 flex items-center justify-between">
                  <span>Configuration Validation: Allocations sum to 100.0% (Verified in Snapshot)</span>
                  <span className="text-emerald-600 dark:text-emerald-400 font-bold font-mono">100.00%</span>
                </div>
              </div>
            )}

            {activeVisibilityFacet === 'telemetry' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between pb-4 border-b border-stone-200 dark:border-brand-slate-border">
                  <h3 className="text-base font-bold text-stone-900 dark:text-white font-mono">
                    Prometheus Telemetry Observations
                  </h3>
                  <span className="text-2xs font-mono text-stone-500 dark:text-stone-400">
                    Resolution: 15s • Sliding Window: 5m
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 font-mono text-xs">
                  <div className="p-4 rounded-lg bg-stone-50 dark:bg-brand-slate border border-stone-200 dark:border-brand-slate-border space-y-2 transition-colors">
                    <div className="flex justify-between text-2xs">
                      <span className="text-stone-500 dark:text-stone-400">P95 LATENCY OBSERVATION</span>
                      <span className="text-emerald-600 dark:text-emerald-400 font-bold">NOMINAL</span>
                    </div>
                    <div className="text-2xl font-bold text-stone-900 dark:text-white">142ms</div>
                    <div className="h-1.5 w-full bg-stone-200 dark:bg-brand-slate-shell rounded overflow-hidden">
                      <div className="h-full bg-[#477BC4] dark:bg-[#83A9E8]" style={{ width: '71%' }} />
                    </div>
                    <span className="text-3xs text-stone-500">
                      Configured Policy Threshold: 200ms • Baseline: 135ms
                    </span>
                  </div>

                  <div className="p-4 rounded-lg bg-stone-50 dark:bg-brand-slate border border-stone-200 dark:border-brand-slate-border space-y-2 transition-colors">
                    <div className="flex justify-between text-2xs">
                      <span className="text-stone-500 dark:text-stone-400">HTTP ERROR RATE</span>
                      <span className="text-emerald-600 dark:text-emerald-400 font-bold">STABLE</span>
                    </div>
                    <div className="text-2xl font-bold text-stone-900 dark:text-white">0.012%</div>
                    <div className="h-1.5 w-full bg-stone-200 dark:bg-brand-slate-shell rounded overflow-hidden">
                      <div className="h-full bg-emerald-500" style={{ width: '24%' }} />
                    </div>
                    <span className="text-3xs text-stone-500">
                      Warning threshold: 0.050% • Critical threshold: 0.200%
                    </span>
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-stone-50 dark:bg-brand-slate/60 border border-stone-200 dark:border-brand-slate-border text-2xs text-stone-600 dark:text-stone-400 flex items-center justify-between font-mono">
                  <span>Outbound Prometheus Query: Host validated against private IP restrictions</span>
                  <span className="text-[#477BC4] dark:text-[#83A9E8] font-semibold">VALIDATED</span>
                </div>
              </div>
            )}

            {activeVisibilityFacet === 'recommendation' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between pb-4 border-b border-stone-200 dark:border-brand-slate-border">
                  <h3 className="text-base font-bold text-stone-900 dark:text-white font-mono">
                    Guard Telemetry Assessment & Guidance
                  </h3>
                  <Badge variant="accent" size="sm">EVIDENCE QUALITY: SUFFICIENT</Badge>
                </div>

                <div className="p-5 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-900 dark:text-emerald-200 space-y-3 transition-colors">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <CheckCircle2 className="h-5 w-5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                      <span className="text-sm font-bold font-mono">RECOMMENDED ACTION: CONTINUE</span>
                    </div>
                    <span className="text-xs font-mono px-2 py-0.5 rounded bg-emerald-100 dark:bg-emerald-900/60 border border-emerald-200 dark:border-emerald-700">
                      Cooldown Dwell Met (05:00 elapsed)
                    </span>
                  </div>
                  <p className="text-xs text-stone-700 dark:text-stone-300 font-sans leading-relaxed">
                    Telemetry evaluation indicates that all observed metrics are comfortably within configured policy thresholds.
                    Zero threshold breaches have occurred across 2 consecutive 5-minute sampling windows. The Guard engine recommends
                    that it is safe for an operator to continue advancing the canary allocation.
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 font-mono text-2xs">
                  <div className="p-3 rounded bg-stone-50 dark:bg-brand-slate border border-stone-200 dark:border-brand-slate-border transition-colors">
                    <span className="text-stone-500 dark:text-stone-400">Evaluation Window</span>
                    <div className="text-stone-900 dark:text-white font-bold mt-0.5">5 Minutes (Sliding)</div>
                  </div>
                  <div className="p-3 rounded bg-stone-50 dark:bg-brand-slate border border-stone-200 dark:border-brand-slate-border transition-colors">
                    <span className="text-stone-500 dark:text-stone-400">Consecutive Clean Windows</span>
                    <div className="text-emerald-600 dark:text-emerald-400 font-bold mt-0.5">2 / 2 Required</div>
                  </div>
                  <div className="p-3 rounded bg-stone-50 dark:bg-brand-slate border border-stone-200 dark:border-brand-slate-border transition-colors">
                    <span className="text-stone-500 dark:text-stone-400">Evidence Freshness</span>
                    <div className="text-stone-700 dark:text-stone-300 font-bold mt-0.5">10s Lag (Nominal)</div>
                  </div>
                </div>
              </div>
            )}

            {activeVisibilityFacet === 'chronicle' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between pb-4 border-b border-stone-200 dark:border-brand-slate-border">
                  <h3 className="text-base font-bold text-stone-900 dark:text-white font-mono">
                    Recent Tamper-Evident Evidence Chain
                  </h3>
                  <span className="text-2xs font-mono text-emerald-600 dark:text-emerald-400 flex items-center gap-1 font-semibold">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Chain Verified (SHA-256)
                  </span>
                </div>

                <div className="space-y-2.5 font-mono text-2xs">
                  {[
                    {
                      id: 'evt-018f4a10',
                      type: 'ROLLOUT_DECISION_RECORDED',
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
                      type: 'GATE_EVALUATION_COMPLETED',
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
                      className="p-3 rounded-lg bg-stone-50 dark:bg-brand-slate border border-stone-200 dark:border-brand-slate-border flex flex-col sm:flex-row sm:items-center justify-between gap-2 overflow-hidden transition-colors"
                    >
                      <div className="flex items-center gap-2 min-w-0">
                        <Hash className="h-3.5 w-3.5 text-[#55A985] shrink-0" />
                        <span className="text-stone-900 dark:text-white font-bold truncate">{evt.type}</span>
                        <span className="text-stone-500 font-sans text-3xs shrink-0">by {evt.source}</span>
                      </div>
                      <div className="flex items-center gap-4 text-stone-500 dark:text-stone-400 min-w-0 shrink-0">
                        <span className="text-[#477BC4] dark:text-[#83A9E8]/80 font-mono text-3xs truncate max-w-[200px]">{evt.hash}...</span>
                        <span className="text-stone-500 shrink-0">{evt.time}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="mt-6 pt-3 border-t border-stone-200 dark:border-brand-slate-border text-center text-3xs font-mono text-stone-500 dark:text-stone-400">
              <span className="px-2 py-0.5 rounded bg-stone-200/80 dark:bg-brand-slate-border/50 text-stone-700 dark:text-stone-300">
                ILLUSTRATIVE OPERATOR CONSOLE PREVIEW • DEMONSTRATION DATA
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION G: STRUCTURED CAPABILITIES
          What users accomplish with RAMPART
      ========================================================================= */}
      <section id="capabilities" className="w-full py-20 bg-white dark:bg-brand-slate text-stone-900 dark:text-stone-100 border-b border-stone-200/90 dark:border-brand-slate-border scroll-mt-16 transition-colors duration-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-3xl mb-14">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-[#477BC4] dark:text-[#83A9E8]">
              System Capabilities
            </span>
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-stone-900 dark:text-white mt-1 font-sans">
              Engineered for progressive rollout safety.
            </h2>
            <p className="mt-3 text-stone-600 dark:text-stone-400 text-base leading-relaxed">
              Purpose-built capabilities designed to bridge feature flagging and observability into a reliable safety harness.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-stone-50/70 dark:bg-brand-slate-card shadow-2xs hover:shadow-sm transition-colors">
              <div className="h-9 w-9 rounded-lg bg-[#EAF1FA] dark:bg-[#26364B] text-[#477BC4] dark:text-[#83A9E8] flex items-center justify-center mb-4 border border-[#477BC4]/20 dark:border-[#83A9E8]/35">
                <Cpu className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 dark:text-white mb-2 font-sans">
                Flagsmith Management Adapter
              </h3>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-sans">
                Discovers projects, environments, and feature versioning (v1 & v2) via read-only endpoints.
                Computes deterministic configuration fingerprints with zero remote mutation risk.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-stone-50/70 dark:bg-brand-slate-card shadow-2xs hover:shadow-sm transition-colors">
              <div className="h-9 w-9 rounded-lg bg-blue-50 dark:bg-blue-950/60 text-brand-blue dark:text-blue-300 flex items-center justify-center mb-4 border border-blue-200 dark:border-brand-blue/30">
                <Activity className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 dark:text-white mb-2 font-sans">
                Prometheus Observability Engine
              </h3>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-sans">
                Executes native PromQL queries for latency percentiles, error rates, and traffic throughput.
                Parses Prometheus histogram formats and validates outbound request endpoints.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-stone-50/70 dark:bg-brand-slate-card shadow-2xs hover:shadow-sm transition-colors">
              <div className="h-9 w-9 rounded-lg bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 flex items-center justify-center mb-4 border border-emerald-200 dark:border-emerald-800">
                <Scale className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 dark:text-white mb-2 font-sans">
                Deterministic Gate Scenarios
              </h3>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-sans">
                Simulates 6 predefined failure scenarios through the real Guard engine. Tests policy response against
                error spikes, latency regressions, traffic dips, stale metrics, and omitted monitoring before operators change live traffic.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-stone-50/70 dark:bg-brand-slate-card shadow-2xs hover:shadow-sm transition-colors">
              <div className="h-9 w-9 rounded-lg bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 flex items-center justify-center mb-4 border border-amber-200 dark:border-amber-800">
                <Clock className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 dark:text-white mb-2 font-sans">
                Hysteresis & Cooldown Dampening
              </h3>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-sans">
                Prevents alert flapping through dual threshold gates and minimum stabilization dwell times.
                Requires multiple consecutive clean windows before recommending rollout progression.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-stone-50/70 dark:bg-brand-slate-card shadow-2xs hover:shadow-sm transition-colors">
              <div className="h-9 w-9 rounded-lg bg-[#EAF1FA] dark:bg-[#26364B] text-[#477BC4] dark:text-[#83A9E8] flex items-center justify-center mb-4 border border-[#477BC4]/20 dark:border-[#83A9E8]/35">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 dark:text-white mb-2 font-sans">
                Evidence-Backed Recommendations
              </h3>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-sans">
                Produces prescriptive operator guidance (CONTINUE, INVESTIGATE, PAUSE_ROLLOUT, ROLLBACK_RECOMMENDED) backed by
                observed telemetry values, threshold deltas, and evidence sufficiency assessments.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-stone-50/70 dark:bg-brand-slate-card shadow-2xs hover:shadow-sm transition-colors">
              <div className="h-9 w-9 rounded-lg bg-stone-100 dark:bg-stone-800 text-stone-700 dark:text-stone-300 flex items-center justify-center mb-4 border border-stone-300 dark:border-stone-700">
                <Hash className="h-5 w-5" />
              </div>
              <h3 className="text-base font-bold text-stone-900 dark:text-white mb-2 font-sans">
                Tamper-Evident Event History
              </h3>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-sans">
                Preserves configuration snapshots, pre-rollout simulations, and Guard telemetry assessments in an
                append-only PostgreSQL table chained with SHA-256 hashes for post-incident review and integrity verification.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION H: ARCHITECTURE & TRUST
          Real engineering guarantees without hype
      ========================================================================= */}
      <section id="architecture" className="w-full py-20 bg-stone-100/70 dark:bg-brand-slate text-stone-900 dark:text-stone-100 border-b border-stone-200/90 dark:border-brand-slate-border scroll-mt-16 transition-colors duration-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-3xl mb-14">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-[#477BC4] dark:text-[#83A9E8]">
              Architecture & Security
            </span>
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-stone-900 dark:text-white mt-1 font-sans">
              Built for high-assurance infrastructure.
            </h2>
            <p className="mt-3 text-stone-600 dark:text-stone-300 text-base leading-relaxed font-light">
              RAMPART is self-hosted, deterministic, and built strictly within zero-trust architectural boundaries.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card shadow-2xs transition-colors">
              <div className="flex items-center gap-2 text-[#477BC4] dark:text-[#83A9E8] font-mono text-xs font-bold mb-2">
                <Server className="h-4 w-4" />
                <span>SELF-HOSTED DEPLOYMENT</span>
              </div>
              <h4 className="text-base font-bold text-stone-900 dark:text-white mb-1.5 font-sans">Self-Hosted Infrastructure</h4>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-light">
                Runs on your own servers or VMs via Docker Compose. Operates without sending telemetry or feature configuration to third-party SaaS analytics services.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card shadow-2xs transition-colors">
              <div className="flex items-center gap-2 text-[#477BC4] dark:text-[#83A9E8] font-mono text-xs font-bold mb-2">
                <Database className="h-4 w-4" />
                <span>POSTGRESQL PERSISTENCE</span>
              </div>
              <h4 className="text-base font-bold text-stone-900 dark:text-white mb-1.5 font-sans">ACID Relational Storage</h4>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-light">
                Backed by robust PostgreSQL tables with Alembic schema migrations. Snapshots and Chronicle events are transactionally committed with strict schema constraints.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card shadow-2xs transition-colors">
              <div className="flex items-center gap-2 text-[#477BC4] dark:text-[#83A9E8] font-mono text-xs font-bold mb-2">
                <Lock className="h-4 w-4" />
                <span>READ-ONLY FLAGSMITH ADAPTER</span>
              </div>
              <h4 className="text-base font-bold text-stone-900 dark:text-white mb-1.5 font-sans">Immutable Remote Flags</h4>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-light">
                The Flagsmith adapter possesses zero mutating endpoints. It cannot create, update, or delete production flags, safeguarding against unauthorized changes.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card shadow-2xs transition-colors">
              <div className="flex items-center gap-2 text-brand-blue dark:text-blue-400 font-mono text-xs font-bold mb-2">
                <Scale className="h-4 w-4" />
                <span>DETERMINISTIC EVALUATION</span>
              </div>
              <h4 className="text-base font-bold text-stone-900 dark:text-white mb-1.5 font-sans">Pure Mathematical Verification</h4>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-light">
                Policy decisions are computed using explicit, reproducible rules and hysteresis windows. No opaque AI models or unpredictable heuristic judgements.
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card shadow-2xs transition-colors">
              <div className="flex items-center gap-2 text-brand-blue dark:text-blue-400 font-mono text-xs font-bold mb-2">
                <ShieldCheck className="h-4 w-4" />
                <span>OUTBOUND TARGET VALIDATION</span>
              </div>
              <h4 className="text-base font-bold text-stone-900 dark:text-white mb-1.5 font-sans">Outbound SSRF Filtering</h4>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-light">
                All outbound HTTP requests to Flagsmith and Prometheus validate destination IPs against private, link-local, and cloud metadata blocks (with environment-level developer overrides).
              </p>
            </div>

            <div className="p-6 rounded-xl border border-stone-200 dark:border-brand-slate-border bg-white dark:bg-brand-slate-card shadow-2xs transition-colors">
              <div className="flex items-center gap-2 text-stone-700 dark:text-stone-300 font-mono text-xs font-bold mb-2">
                <Lock className="h-4 w-4" />
                <span>SESSION HARDENING</span>
              </div>
              <h4 className="text-base font-bold text-stone-900 dark:text-white mb-1.5 font-sans">Single-Admin Security Boundary</h4>
              <p className="text-xs text-stone-600 dark:text-stone-400 leading-relaxed font-light">
                Root operator authentication is secured via Argon2id password hashing, server-side HttpOnly cookies, in-memory CSRF tokens, and zero tokens stored in localStorage.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION I: FINAL CALL TO ACTION
          Massive editorial typography
      ========================================================================= */}
      <section className="w-full py-24 md:py-32 bg-stone-900 dark:bg-black text-white border-b border-stone-800 dark:border-brand-slate-border transition-colors duration-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="max-w-4xl">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-[#83A9E8]">
              Deploy with Confidence
            </span>
            <h2 className="text-4xl sm:text-6xl md:text-7xl font-extrabold tracking-tight text-white mt-2 mb-6 font-sans leading-none">
              Zero blind rollouts.{' '}
              <span className="text-stone-400 dark:text-stone-500">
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
                className="bg-[#477BC4] hover:bg-[#356BAF] dark:bg-[#83A9E8] dark:hover:bg-[#9AB9ED] text-white dark:text-[#111318] shadow-xl text-sm font-semibold"
              >
                {setupRequired ? 'Create Administrator Account' : isAuthenticated ? 'Go to Operator Console' : 'Sign In to Console'}
              </Button>
              <a
                href="https://github.com/Nithin-Bhargav-07/Rampart-demo"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-md border border-stone-700 dark:border-stone-800 bg-stone-800/80 dark:bg-stone-900 text-sm font-medium text-stone-200 dark:text-stone-300 hover:text-white hover:bg-stone-700 dark:hover:bg-stone-800 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8]"
              >
                <Terminal className="h-4 w-4" />
                View on GitHub
                <ArrowUpRight className="h-3.5 w-3.5 text-stone-400 dark:text-stone-500" />
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION J: FOOTER
          Multi-Column Footer adapting cleanly in both themes
      ========================================================================= */}
      <footer className="w-full py-14 bg-stone-100 text-stone-600 dark:bg-brand-slate-shell dark:text-stone-400 font-sans text-xs border-t border-stone-200/90 dark:border-brand-slate-border transition-colors duration-200">
        <div className="max-w-7xl mx-auto px-6">
          <div className="grid grid-cols-1 md:grid-cols-5 gap-10 pb-12 border-b border-stone-200 dark:border-brand-slate-border">
            {/* Brand Column */}
            <div className="md:col-span-2 space-y-4">
              <RampartLogo iconSize="sm" showWordmark={true} />
              <p className="text-xs text-stone-600 dark:text-stone-400 max-w-sm leading-relaxed font-light">
                Risk-Aware Monitoring and Protection for Adaptive Rollouts and Treatments.
                A self-hosted safety engine bridging feature flags and observability.
              </p>
              {systemOnline !== null && (
                <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded bg-stone-200/80 dark:bg-brand-slate border border-stone-300 dark:border-brand-slate-border text-3xs font-mono text-stone-700 dark:text-stone-300 transition-colors">
                  <span className={`h-1.5 w-1.5 rounded-full ${systemOnline ? 'bg-emerald-500 dark:bg-emerald-400' : 'bg-rose-500 dark:bg-rose-400'}`} />
                  {systemOnline ? 'System Core: Online (PostgreSQL Ready)' : 'System Core: Degraded'}
                </div>
              )}
            </div>

            {/* Column 1: Engines */}
            <div className="space-y-3">
              <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-stone-900 dark:text-white">
                Safety Engines
              </h4>
              <ul className="space-y-2 text-stone-600 dark:text-stone-400">
                <li><button type="button" onClick={() => scrollToSection('workflow')} className="hover:text-stone-900 dark:hover:text-white transition-colors">Gate Pre-Rollout</button></li>
                <li><button type="button" onClick={() => scrollToSection('workflow')} className="hover:text-stone-900 dark:hover:text-white transition-colors">Guard Telemetry</button></li>
                <li><button type="button" onClick={() => scrollToSection('workflow')} className="hover:text-stone-900 dark:hover:text-white transition-colors">Chronicle Journal</button></li>
                <li><button type="button" onClick={() => scrollToSection('visibility')} className="hover:text-stone-900 dark:hover:text-white transition-colors">Operational Visibility</button></li>
              </ul>
            </div>

            {/* Column 2: Architecture */}
            <div className="space-y-3">
              <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-stone-900 dark:text-white">
                Architecture
              </h4>
              <ul className="space-y-2 text-stone-600 dark:text-stone-400">
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="hover:text-stone-900 dark:hover:text-white transition-colors">Read-Only Adapter</button></li>
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="hover:text-stone-900 dark:hover:text-white transition-colors">Prometheus PromQL</button></li>
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="hover:text-stone-900 dark:hover:text-white transition-colors">PostgreSQL Persistence</button></li>
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="hover:text-stone-900 dark:hover:text-white transition-colors">SHA-256 Ledger</button></li>
              </ul>
            </div>

            {/* Column 3: Resources */}
            <div className="space-y-3">
              <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-stone-900 dark:text-white">
                Repository
              </h4>
              <ul className="space-y-2 text-stone-600 dark:text-stone-400">
                <li>
                  <a
                    href="https://github.com/Nithin-Bhargav-07/Rampart-demo"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-stone-900 dark:hover:text-white transition-colors inline-flex items-center gap-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#477BC4] dark:focus-visible:ring-[#83A9E8] rounded"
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
