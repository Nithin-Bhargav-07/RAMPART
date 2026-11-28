import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  Check,
  CheckCircle2,
  ChevronRight,
  Clock,
  Cpu,
  Database,
  ExternalLink,
  Eye,
  Gauge,
  GitBranch,
  Hash,
  Layers,
  Lock,
  Menu,
  Radio,
  Scale,
  Server,
  ShieldCheck,
  Sparkles,
  Terminal,
  X,
  Zap,
} from 'lucide-react';
import { RampartLogo } from '../../components/ui/RampartLogo';
import { useAuth } from '../../context/AuthContext';
import { getHealth, getReadiness } from '../../api/health';

const NAV_LINKS = [
  { id: 'workflow', label: 'Workflow' },
  { id: 'visibility', label: 'Visibility' },
  { id: 'capabilities', label: 'Capabilities' },
  { id: 'architecture', label: 'Architecture' },
];

const PIPELINE = [
  { label: 'Flagsmith', sub: 'Read-only snapshot', dot: 'bg-[#1F1F1F]', text: 'text-[#1F1F1F]' },
  { label: 'Gate', sub: 'Simulate failure', dot: 'bg-[#8B5CF6]', text: 'text-[#6D28D9]' },
  { label: 'Guard', sub: 'Observe telemetry', dot: 'bg-[#22D3EE]', text: 'text-[#0E7490]' },
  { label: 'Chronicle', sub: 'Record evidence', dot: 'bg-[#F5B544]', text: 'text-[#A16207]' },
  { label: 'Decision', sub: 'Advise operator', dot: 'bg-[#34D399]', text: 'text-[#047857]' },
];

const WORKFLOW_STEPS = [
  {
    step: '01',
    title: 'Gate pre-validation',
    tag: 'PRE-TRAFFIC',
    desc: 'Simulate six failure scenarios before adjusting traffic in Flagsmith.',
    accent: 'text-[#6D28D9]',
    active: 'border-[#8B5CF6] bg-[#8B5CF6]/[0.08] ring-1 ring-[#8B5CF6]/40',
    dot: 'bg-[#8B5CF6]',
  },
  {
    step: '02',
    title: 'Guard live telemetry',
    tag: 'DURING CANARY',
    desc: 'Evaluate live Prometheus metrics with stateful cooldown timers.',
    accent: 'text-[#22D3EE]',
    active: 'border-[#22D3EE] bg-[#22D3EE]/[0.08] ring-1 ring-[#22D3EE]/40',
    dot: 'bg-[#22D3EE]',
  },
  {
    step: '03',
    title: 'Chronicle evidence',
    tag: 'AFTER DECISION',
    desc: 'Record snapshots, metrics, and decisions in a SHA-256 hash chain.',
    accent: 'text-[#F5B544]',
    active: 'border-[#F5B544] bg-[#F5B544]/[0.08] ring-1 ring-[#F5B544]/40',
    dot: 'bg-[#F5B544]',
  },
];

const CAPABILITIES = [
  {
    icon: Cpu,
    title: 'Flagsmith management adapter',
    body: 'Discovers projects, environments, and feature versioning (v1 & v2) through read-only endpoints. Computes deterministic configuration fingerprints with zero remote mutation risk.',
    iconClass: 'bg-[#1F1F1F]/[0.06] text-[#1F1F1F] border-[#1F1F1F]/20',
  },
  {
    icon: Gauge,
    title: 'Prometheus observability engine',
    body: 'Runs native PromQL for latency percentiles, error rates, and throughput. Parses histogram formats and validates every outbound request endpoint.',
    iconClass: 'bg-[#22D3EE]/10 text-[#0E7490] border-[#22D3EE]/25',
  },
  {
    icon: Scale,
    title: 'Deterministic Gate scenarios',
    body: 'Simulates six predefined failure scenarios through the real Guard engine — error spikes, latency regressions, traffic dips, stale metrics, and omitted monitoring.',
    iconClass: 'bg-[#8B5CF6]/10 text-[#6D28D9] border-[#8B5CF6]/25',
  },
  {
    icon: Clock,
    title: 'Hysteresis & cooldown dampening',
    body: 'Prevents alert flapping with dual threshold gates and minimum stabilization dwell times, requiring consecutive clean windows before recommending progress.',
    iconClass: 'bg-[#F5B544]/10 text-[#A16207] border-[#F5B544]/25',
  },
  {
    icon: ShieldCheck,
    title: 'Evidence-backed recommendations',
    body: 'Produces prescriptive guidance — CONTINUE, INVESTIGATE, PAUSE_ROLLOUT, ROLLBACK_RECOMMENDED — backed by observed values and threshold deltas.',
    iconClass: 'bg-[#34D399]/10 text-[#047857] border-[#34D399]/25',
  },
  {
    icon: Hash,
    title: 'Tamper-evident event history',
    body: 'Preserves snapshots, simulations, and Guard assessments in an append-only PostgreSQL ledger chained with SHA-256 hashes for post-incident review.',
    iconClass: 'bg-[#FB7185]/10 text-[#BE123C] border-[#FB7185]/25',
  },
];

const GUARANTEES = [
  { label: 'Deployment', value: 'Self-hosted via Docker Compose', tag: 'SELF-HOSTED', tagClass: 'text-[#1F1F1F] bg-[#1F1F1F]/[0.06] border-[#1F1F1F]/20' },
  { label: 'Persistence', value: 'PostgreSQL with Alembic migrations', tag: 'ACID', tagClass: 'text-[#047857] bg-[#34D399]/10 border-[#34D399]/25' },
  { label: 'Remote mutation', value: 'None — read-only Flagsmith adapter', tag: 'READ-ONLY', tagClass: 'text-[#6D28D9] bg-[#8B5CF6]/10 border-[#8B5CF6]/25' },
  { label: 'Evaluation', value: 'Explicit rules and hysteresis windows', tag: 'DETERMINISTIC', tagClass: 'text-[#A16207] bg-[#F5B544]/10 border-[#F5B544]/25' },
  { label: 'Audit', value: 'Append-only SHA-256 hash chain', tag: 'VERIFIABLE', tagClass: 'text-[#0E7490] bg-[#22D3EE]/10 border-[#22D3EE]/25' },
  { label: 'Outbound security', value: 'Private IP, link-local, metadata blocks', tag: 'FILTERED', tagClass: 'text-[#BE123C] bg-[#FB7185]/10 border-[#FB7185]/25' },
  { label: 'Session security', value: 'Argon2id, HttpOnly cookies, CSRF', tag: 'HARDENED', tagClass: 'text-[#1F1F1F] bg-[#1F1F1F]/[0.06] border-[#1F1F1F]/20' },
];

export const LandingPage: React.FC = () => {
  const { isAuthenticated, setupRequired } = useAuth();
  const navigate = useNavigate();

  // Navigation state
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [systemOnline, setSystemOnline] = useState<boolean | null>(null);

  // Interactive Product in Action tab (0: Gate, 1: Guard, 2: Chronicle)
  const [activeWorkflowStep, setActiveWorkflowStep] = useState<number>(0);

  // Interactive Operational Visibility facet
  const [activeVisibilityFacet, setActiveVisibilityFacet] = useState<
    'rollout' | 'telemetry' | 'recommendation' | 'chronicle'
  >('rollout');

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

  const primaryCtaLabel = setupRequired
    ? 'Configure root administrator'
    : isAuthenticated
      ? 'Open the console'
      : 'Start free';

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
    <div className="flex min-h-screen flex-col bg-[#F6F7ED] font-sans text-[#1F1F1F] selection:bg-[#1F1F1F]/15 selection:text-[#1F1F1F]">
      {/* =========================================================================
          SECTION A: NAVIGATION
          Fixed warm-ivory header. The landing page no longer exposes a
          light/dark toggle — the dashboard keeps its own theme control.
      ========================================================================= */}
      <header className="sticky top-0 z-50 border-b border-[#E5E5E5] bg-[#F6F7ED]/85 backdrop-blur-xl">
        <div className="h-px w-full bg-gradient-to-r from-[#8B5CF6] via-[#22D3EE] to-[#F5B544]" />
        <div className="mx-auto flex h-16 max-w-[1200px] items-center justify-between px-6">
          <button
            type="button"
            onClick={() => scrollToSection('top')}
            className="rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6]"
            aria-label="RAMPART home"
          >
            <RampartLogo iconSize="md" showWordmark={true} className="[&>span]:text-[#1F1F1F]" />
          </button>

          <nav className="hidden items-center gap-8 lg:flex" aria-label="Main navigation">
            {NAV_LINKS.map((link) => (
              <button
                key={link.id}
                type="button"
                onClick={() => scrollToSection(link.id)}
                className="group relative py-1 text-sm font-medium text-[#6B6B6B] transition-colors hover:text-[#1F1F1F] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] focus-visible:ring-offset-2 focus-visible:ring-offset-[#F6F7ED] rounded"
              >
                {link.label}
                <span className="absolute bottom-0 left-0 h-0.5 w-0 rounded-full bg-gradient-to-r from-[#8B5CF6] to-[#22D3EE] transition-all duration-200 group-hover:w-full" />
              </button>
            ))}
          </nav>

          <div className="hidden items-center gap-3 lg:flex">
            {setupRequired ? (
              <>
                <button
                  type="button"
                  onClick={() => navigate('/login')}
                  className="rounded-lg px-3 py-2 text-sm font-medium text-[#6B6B6B] transition-colors hover:text-[#1F1F1F] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6]"
                >
                  Sign in
                </button>
                <button
                  type="button"
                  onClick={() => navigate('/setup')}
                  className="inline-flex items-center gap-2 rounded-lg bg-[#1F1F1F] px-4 py-2 text-sm font-semibold text-white shadow-[0_8px_24px_-8px_rgba(31,31,31,0.22)] transition-colors hover:bg-[#333333] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] focus-visible:ring-offset-2 focus-visible:ring-offset-[#F6F7ED]"
                >
                  Create admin
                  <ArrowRight className="h-4 w-4" />
                </button>
              </>
            ) : isAuthenticated ? (
              <button
                type="button"
                onClick={() => navigate('/app')}
                className="inline-flex items-center gap-2 rounded-lg bg-[#1F1F1F] px-4 py-2 text-sm font-semibold text-white shadow-[0_8px_24px_-8px_rgba(31,31,31,0.22)] transition-colors hover:bg-[#333333] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] focus-visible:ring-offset-2 focus-visible:ring-offset-[#F6F7ED]"
              >
                Open console
                <ArrowRight className="h-4 w-4" />
              </button>
            ) : (
              <>
                <button
                  type="button"
                  onClick={() => navigate('/login')}
                  className="rounded-lg px-3 py-2 text-sm font-medium text-[#6B6B6B] transition-colors hover:text-[#1F1F1F] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6]"
                >
                  Sign in
                </button>
                <button
                  type="button"
                  onClick={() => navigate('/register')}
                  className="inline-flex items-center gap-2 rounded-lg bg-[#1F1F1F] px-4 py-2 text-sm font-semibold text-white shadow-[0_8px_24px_-8px_rgba(31,31,31,0.22)] transition-colors hover:bg-[#333333] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] focus-visible:ring-offset-2 focus-visible:ring-offset-[#F6F7ED]"
                >
                  Get started
                  <ArrowRight className="h-4 w-4" />
                </button>
              </>
            )}
          </div>

          <button
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            className="rounded-lg border border-[#E5E5E5] p-2 text-[#4B4B4B] transition-colors hover:text-[#1F1F1F] lg:hidden"
            aria-label="Toggle menu"
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {mobileMenuOpen && (
          <div className="border-t border-[#E5E5E5] bg-white p-6 lg:hidden">
            <nav className="flex flex-col gap-1" aria-label="Mobile navigation">
              {NAV_LINKS.map((link) => (
                <button
                  key={link.id}
                  type="button"
                  onClick={() => scrollToSection(link.id)}
                  className="rounded-lg px-3 py-2.5 text-left text-sm font-medium text-[#4B4B4B] transition-colors hover:bg-[#1F1F1F]/5 hover:text-[#1F1F1F]"
                >
                  {link.label}
                </button>
              ))}
            </nav>
            <div className="mt-4 flex flex-col gap-2 border-t border-[#E5E5E5] pt-4">
              {setupRequired ? (
                <>
                  <button
                    type="button"
                    onClick={() => {
                      setMobileMenuOpen(false);
                      navigate('/setup');
                    }}
                    className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#1F1F1F] px-4 py-2.5 text-sm font-semibold text-white"
                  >
                    Create admin account
                    <ArrowRight className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMobileMenuOpen(false);
                      navigate('/login');
                    }}
                    className="rounded-lg border border-[#D8D9CE] px-4 py-2.5 text-sm font-medium text-[#1F1F1F]"
                  >
                    Sign in
                  </button>
                </>
              ) : isAuthenticated ? (
                <button
                  type="button"
                  onClick={() => {
                    setMobileMenuOpen(false);
                    navigate('/app');
                  }}
                  className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#1F1F1F] px-4 py-2.5 text-sm font-semibold text-white"
                >
                  Open console
                  <ArrowRight className="h-4 w-4" />
                </button>
              ) : (
                <>
                  <button
                    type="button"
                    onClick={() => {
                      setMobileMenuOpen(false);
                      navigate('/register');
                    }}
                    className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#1F1F1F] px-4 py-2.5 text-sm font-semibold text-white"
                  >
                    Get started
                    <ArrowRight className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMobileMenuOpen(false);
                      navigate('/login');
                    }}
                    className="rounded-lg border border-[#D8D9CE] px-4 py-2.5 text-sm font-medium text-[#1F1F1F]"
                  >
                    Sign in
                  </button>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      {/* =========================================================================
          SECTION B: HERO
          Warm-ivory editorial hero with a light rollout-topology console.
      ========================================================================= */}
      <section id="top" className="relative overflow-hidden bg-[#F6F7ED]">
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.5]"
          style={{
            backgroundImage:
              'linear-gradient(to right, rgba(31,31,31,0.06) 1px, transparent 1px), linear-gradient(to bottom, rgba(31,31,31,0.06) 1px, transparent 1px)',
            backgroundSize: '64px 64px',
            maskImage: 'radial-gradient(ellipse 85% 65% at 50% 0%, #000 45%, transparent 100%)',
            WebkitMaskImage: 'radial-gradient(ellipse 85% 65% at 50% 0%, #000 45%, transparent 100%)',
          }}
        />
        <div className="pointer-events-none absolute -top-40 left-1/4 h-[460px] w-[460px] rounded-full bg-[#D9DCC8]/70 blur-[130px]" />
        <div className="pointer-events-none absolute -top-24 right-0 h-[380px] w-[380px] rounded-full bg-[#55C6D8]/20 blur-[130px]" />
        <div className="pointer-events-none absolute bottom-0 left-1/2 h-[260px] w-[520px] -translate-x-1/2 rounded-full bg-[#F5B544]/10 blur-[120px]" />

        <div className="relative mx-auto max-w-[1200px] px-6 pb-16 pt-20 md:pb-24 md:pt-28">
          <div className="grid items-end gap-10 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <div className="mb-7 inline-flex items-center gap-2.5 rounded-full border border-[#E0E1D6] bg-white/70 px-3.5 py-1.5">
                <Sparkles className="h-3.5 w-3.5 text-[#0E7490]" />
                <span className="text-[11px] font-medium uppercase tracking-[0.18em] text-[#6B6B6B]">
                  Deterministic rollout safety
                </span>
                <span className="ml-1 flex items-center gap-1">
                  <span className="h-1.5 w-1.5 rounded-full bg-[#8B5CF6]" />
                  <span className="h-1.5 w-1.5 rounded-full bg-[#22D3EE]" />
                  <span className="h-1.5 w-1.5 rounded-full bg-[#F5B544]" />
                </span>
              </div>

              <h1 className="max-w-3xl text-[44px] font-semibold leading-[0.98] tracking-[-0.045em] sm:text-6xl lg:text-[78px]">
                Ship changes
                <br />
                without{' '}
                <span className="bg-gradient-to-r from-[#1F1F1F] via-[#5B5B5B] to-[#1F1F1F] bg-clip-text text-transparent">
                  flying blind.
                </span>
              </h1>
            </div>

            <div className="lg:col-span-5 lg:pb-2">
              <p className="max-w-md text-[15px] leading-relaxed text-[#5B5B5B]">
                RAMPART is the safety and evidence layer for feature rollouts. Validate
                configurations, watch production telemetry, and keep a tamper-evident record
                of every decision — without ever mutating your live flags.
              </p>

              <div className="mt-7 flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  onClick={handlePrimaryCta}
                  className="inline-flex items-center gap-2 rounded-lg bg-[#1F1F1F] px-5 py-3 text-sm font-semibold text-white shadow-[0_16px_40px_-12px_rgba(31,31,31,0.22)] transition-colors hover:bg-[#333333] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] focus-visible:ring-offset-2 focus-visible:ring-offset-[#F6F7ED]"
                >
                  {primaryCtaLabel}
                  <ArrowRight className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={() => scrollToSection('workflow')}
                  className="inline-flex items-center gap-2 rounded-lg border border-[#D8D9CE] bg-white/60 px-5 py-3 text-sm font-medium text-[#1F1F1F] transition-colors hover:border-[#C4C6B8] hover:bg-white hover:text-[#1F1F1F] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6]"
                >
                  Explore the lifecycle
                  <ChevronRight className="h-4 w-4 text-[#8A8A8A]" />
                </button>
              </div>

              <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#8A8A8A]">
                <span className="inline-flex items-center gap-1.5">
                  <ShieldCheck className="h-3.5 w-3.5 text-[#047857]" />
                  Read-only adapter
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Server className="h-3.5 w-3.5 text-[#0E7490]" />
                  Self-hosted
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Hash className="h-3.5 w-3.5 text-[#B45309]" />
                  SHA-256 evidence
                </span>
              </div>
            </div>
          </div>

          {/* Product console preview */}
          <div className="relative mt-14 overflow-hidden rounded-2xl border border-[#E1E2D6] bg-white shadow-[0_40px_100px_-50px_rgba(31,31,31,0.35)]">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#EDEEE4] bg-[#FAFBF5] px-4 py-3">
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-[#FB7185]/80" />
                <span className="h-2.5 w-2.5 rounded-full bg-[#F5B544]/80" />
                <span className="h-2.5 w-2.5 rounded-full bg-[#34D399]/80" />
                <span className="ml-2 font-mono text-[11px] text-[#8A8A8A]">
                  rampart-console // production-us-east
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-full border border-[#34D399]/30 bg-[#34D399]/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-[#047857]">
                  <Radio className="h-3 w-3" />
                  LIVE
                </span>
                <span className="rounded-full border border-[#E5E5E5] bg-white px-2.5 py-0.5 font-mono text-[10px] text-[#6B6B6B]">
                  rollout-8f4a
                </span>
              </div>
            </div>

            <div className="grid gap-4 p-4 lg:grid-cols-12 lg:p-5">
              {/* Topology panel */}
              <div className="lg:col-span-7">
                <div className="flex items-center justify-between px-1 pb-3">
                  <div className="flex items-center gap-2">
                    <GitBranch className="h-4 w-4 text-[#0E7490]" />
                    <span className="text-xs font-semibold text-[#1F1F1F]">Rollout topology</span>
                  </div>
                  <span className="font-mono text-[10px] uppercase tracking-wider text-[#8A8A8A]">
                    read-only snapshot
                  </span>
                </div>

                <div className="overflow-hidden rounded-xl border border-[#E5E5E5] bg-[#FAFBF5]">
                  <svg
                    viewBox="0 0 640 250"
                    className="h-auto w-full"
                    role="img"
                    aria-label="Rollout topology from Flagsmith through Gate, Guard, and Chronicle"
                  >
                    <defs>
                      <pattern id="rampart-dots" width="16" height="16" patternUnits="userSpaceOnUse">
                        <circle cx="1.4" cy="1.4" r="1.1" fill="rgba(31,31,31,0.12)" />
                      </pattern>
                      <linearGradient id="rampart-line-a" x1="0" y1="0" x2="1" y2="1">
                        <stop offset="0%" stopColor="#1F1F1F" />
                        <stop offset="100%" stopColor="#22D3EE" />
                      </linearGradient>
                      <linearGradient id="rampart-line-b" x1="0" y1="0" x2="1" y2="1">
                        <stop offset="0%" stopColor="#8B5CF6" />
                        <stop offset="100%" stopColor="#F5B544" />
                      </linearGradient>
                    </defs>
                    <rect width="640" height="250" fill="url(#rampart-dots)" />
                    <path
                      d="M78 128 C 150 128, 168 66, 246 66 S 344 178, 420 178 S 512 92, 574 92"
                      fill="none"
                      stroke="url(#rampart-line-a)"
                      strokeWidth="1.6"
                      strokeOpacity="0.85"
                    />
                    <path
                      d="M78 128 C 150 128, 168 186, 246 186 S 344 72, 420 72 S 512 156, 574 156"
                      fill="none"
                      stroke="url(#rampart-line-b)"
                      strokeWidth="1.3"
                      strokeDasharray="4 6"
                      strokeOpacity="0.7"
                    />

                    <g>
                      <circle cx="78" cy="128" r="16" fill="#1F1F1F" opacity="0.16" />
                      <circle cx="78" cy="128" r="7" fill="#1F1F1F" />
                      <text x="78" y="158" textAnchor="middle" fill="rgba(31,31,31,0.62)" fontSize="9" fontFamily="monospace">FLAGSMITH</text>
                    </g>
                    <g>
                      <circle cx="246" cy="66" r="16" fill="#8B5CF6" opacity="0.16" />
                      <circle cx="246" cy="66" r="7" fill="#8B5CF6" />
                      <text x="246" y="42" textAnchor="middle" fill="rgba(31,31,31,0.62)" fontSize="9" fontFamily="monospace">GATE</text>
                    </g>
                    <g>
                      <circle cx="420" cy="178" r="16" fill="#22D3EE" opacity="0.16" />
                      <circle cx="420" cy="178" r="7" fill="#22D3EE" />
                      <text x="420" y="208" textAnchor="middle" fill="rgba(31,31,31,0.62)" fontSize="9" fontFamily="monospace">GUARD</text>
                    </g>
                    <g>
                      <circle cx="574" cy="92" r="16" fill="#F5B544" opacity="0.16" />
                      <circle cx="574" cy="92" r="7" fill="#F5B544" />
                      <text x="574" y="68" textAnchor="middle" fill="rgba(31,31,31,0.62)" fontSize="9" fontFamily="monospace">CHRONICLE</text>
                    </g>
                    <g>
                      <circle cx="246" cy="186" r="4" fill="#67E8F9" />
                      <circle cx="344" cy="118" r="4" fill="#A78BFA" />
                      <circle cx="512" cy="156" r="4" fill="#6EE7B7" />
                    </g>
                  </svg>
                </div>

                <div className="mt-3 rounded-xl border border-[#E5E5E5] bg-[#FAFBF5] p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="font-mono text-[10px] uppercase tracking-wider text-[#8A8A8A]">
                        Target feature flag
                      </span>
                      <div className="mt-0.5 flex items-center gap-2 font-mono text-xs font-semibold text-[#1F1F1F]">
                        checkout_v2_express_payment
                        <span className="rounded border border-[#8B5CF6]/30 bg-[#8B5CF6]/10 px-1.5 py-0.5 text-[9px] font-semibold text-[#6D28D9]">
                          CANARY 25%
                        </span>
                      </div>
                    </div>
                    <span className="font-mono text-[10px] text-[#8A8A8A]">
                      snap-9a4f21b7
                    </span>
                  </div>
                  <div className="mt-3">
                    <div className="flex justify-between font-mono text-[10px] text-[#5B5B5B]">
                      <span>Control 75.0%</span>
                      <span>Treatment 25.0%</span>
                    </div>
                    <div className="mt-1.5 flex h-2.5 w-full overflow-hidden rounded-full border border-[#E5E5E5] bg-[#ECEDE4]">
                      <div className="h-full bg-[#C9CBBF]" style={{ width: '75%' }} />
                      <div className="h-full bg-gradient-to-r from-[#8B5CF6] to-[#22D3EE]" style={{ width: '25%' }} />
                    </div>
                  </div>
                </div>
              </div>

              {/* Decision panels */}
              <div className="space-y-3 lg:col-span-5">
                <div className="rounded-xl border border-[#8B5CF6]/25 bg-[#8B5CF6]/[0.07] p-3.5">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-2 text-xs font-semibold text-[#6D28D9]">
                      <ShieldCheck className="h-4 w-4" />
                      Gate · pre-rollout
                    </span>
                    <span className="font-mono text-[10px] font-bold text-[#6D28D9]">6/6 PASS</span>
                  </div>
                  <div className="mt-2.5 grid grid-cols-2 gap-x-3 gap-y-1 font-mono text-[10px] text-[#5B5B5B]">
                    <span className="inline-flex items-center gap-1"><Check className="h-3 w-3 text-[#047857]" />Normal: healthy</span>
                    <span className="inline-flex items-center gap-1"><Check className="h-3 w-3 text-[#047857]" />Errors: caught</span>
                    <span className="inline-flex items-center gap-1"><Check className="h-3 w-3 text-[#047857]" />Latency: caught</span>
                    <span className="inline-flex items-center gap-1"><Check className="h-3 w-3 text-[#047857]" />Traffic: checked</span>
                  </div>
                </div>

                <div className="rounded-xl border border-[#22D3EE]/25 bg-[#22D3EE]/[0.06] p-3.5">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-2 text-xs font-semibold text-[#0E7490]">
                      <Activity className="h-4 w-4" />
                      Guard · live window
                    </span>
                    <span className="font-mono text-[10px] font-bold text-[#0E7490]">CONTINUE</span>
                  </div>
                  <div className="mt-2.5 space-y-1.5 font-mono text-[10px]">
                    <div className="flex justify-between text-[#5B5B5B]">
                      <span>P95 latency</span>
                      <span className="font-semibold text-[#1F1F1F]">142ms / 200ms</span>
                    </div>
                    <div className="flex justify-between text-[#5B5B5B]">
                      <span>Error rate</span>
                      <span className="font-semibold text-[#047857]">0.012% / 0.050%</span>
                    </div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#1F1F1F]/10">
                      <div className="h-full w-[71%] bg-gradient-to-r from-[#22D3EE] to-[#34D399]" />
                    </div>
                  </div>
                </div>

                <div className="rounded-xl border border-[#F5B544]/25 bg-[#F5B544]/[0.06] p-3.5">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-2 text-xs font-semibold text-[#A16207]">
                      <Hash className="h-4 w-4" />
                      Chronicle · evidence
                    </span>
                    <span className="font-mono text-[10px] font-bold text-[#B45309]">VERIFIED</span>
                  </div>
                  <div className="mt-2 flex items-center justify-between font-mono text-[10px] text-[#5B5B5B]">
                    <span>SHA-256 chain</span>
                    <span className="text-[#B45309]">8f4a10c…3d9e</span>
                  </div>
                </div>
              </div>
            </div>

            <div className="border-t border-[#EDEEE4] bg-[#FAFBF5] px-4 py-2 text-center">
              <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-[#8A8A8A]">
                Illustrative product preview · demonstration data
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION C: TRUST & STATS
          White band with integration wordmarks and oversized editorial metrics.
      ========================================================================= */}
      <section className="bg-white text-[#1F1F1F]">
        <div className="mx-auto max-w-[1200px] px-6 py-16 md:py-20">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#8A8A8A]">
              Running in production today
            </p>
            <h2 className="mt-3 text-3xl font-semibold tracking-[-0.03em] sm:text-[40px] sm:leading-[1.08]">
              One safety layer across your entire rollout stack.
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-sm leading-relaxed text-[#5B5B5B]">
              Built to sit beside the tools you already trust — not replace them.
            </p>
          </div>

          <div className="mt-10 flex flex-wrap items-center justify-center gap-x-10 gap-y-5 border-y border-[#E5E5E5] py-6">
            {[
              { icon: Cpu, label: 'Flagsmith', color: 'text-[#1F1F1F]' },
              { icon: Activity, label: 'Prometheus', color: 'text-[#E6522C]' },
              { icon: Database, label: 'PostgreSQL', color: 'text-[#336791]' },
              { icon: Server, label: 'FastAPI', color: 'text-[#059669]' },
              { icon: Layers, label: 'React 18', color: 'text-[#0891B2]' },
            ].map((item) => (
              <div key={item.label} className="inline-flex items-center gap-2 text-[#4B4B4B]">
                <item.icon className={`h-4 w-4 ${item.color}`} />
                <span className="text-sm font-semibold tracking-tight">{item.label}</span>
              </div>
            ))}
          </div>

          <div className="mt-12 grid grid-cols-1 divide-y divide-[#E5E5E5] sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
            {[
              { value: '6', label: 'Pre-rollout scenarios', body: 'Deterministic failure simulations evaluated before an operator advances traffic.', color: 'text-[#8B5CF6]' },
              { value: '100%', label: 'Read-only adapter', body: 'Zero remote flag mutations. RAMPART never changes live Flagsmith state.', color: 'text-[#1F1F1F]' },
              { value: 'SHA-256', label: 'Hash-chained evidence', body: 'Every snapshot, assessment, and recommendation is cryptographically linked.', color: 'text-[#D99A1F]' },
              { value: '0ms', label: 'User-path overhead', body: 'Out-of-band evaluation means no latency penalty on end-user traffic.', color: 'text-[#0E9F6E]' },
            ].map((stat) => (
              <div key={stat.label} className="px-0 py-6 sm:px-6 lg:py-0">
                <div className={`text-[42px] font-semibold leading-none tracking-[-0.04em] ${stat.color}`}>
                  {stat.value}
                </div>
                <div className="mt-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-[#4B4B4B]">
                  {stat.label}
                </div>
                <p className="mt-2 max-w-[220px] text-xs leading-relaxed text-[#8A8A8A]">
                  {stat.body}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION D: ARCHITECTURAL PILLARS
      ========================================================================= */}
      <section className="border-t border-[#E5E5E5] bg-[#F6F7ED]">
        <div className="mx-auto max-w-[1200px] px-6 py-20 md:py-24">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-semibold tracking-[-0.035em] sm:text-5xl">
              Composable. Predictable. Trustworthy.
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-sm leading-relaxed text-[#5B5B5B]">
              Independent, testable engines that combine into a single autonomous rollout
              control loop.
            </p>
          </div>

          <div className="mt-14 grid gap-5 md:grid-cols-3">
            {[
              {
                icon: ShieldCheck,
                index: '01',
                title: 'Gate',
                subtitle: 'Pre-rollout simulation',
                body: 'Tests a proposed rollout against six deterministic failure conditions — error spikes, latency regressions, traffic dips, stale metrics, missing telemetry, and a nominal baseline.',
                footer: 'READY / WARNING / BLOCKED',
                accent: 'text-[#A78BFA]',
                tile: 'bg-[#8B5CF6]/10 border-[#8B5CF6]/25 text-[#A78BFA]',
                line: 'bg-[#8B5CF6]',
              },
              {
                icon: Activity,
                index: '02',
                title: 'Guard',
                subtitle: 'Live telemetry risk',
                body: 'Evaluates Prometheus PromQL with hysteresis, cooldown dwell times, and consecutive-window requirements so transient spikes never trigger a premature rollback.',
                footer: 'CONTINUE / INVESTIGATE / PAUSE / ROLLBACK',
                accent: 'text-[#67E8F9]',
                tile: 'bg-[#22D3EE]/10 border-[#22D3EE]/25 text-[#67E8F9]',
                line: 'bg-[#22D3EE]',
              },
              {
                icon: Hash,
                index: '03',
                title: 'Chronicle',
                subtitle: 'Tamper-evident history',
                body: 'An append-only event ledger. Every snapshot, assessment, and recommendation is sequenced and linked with SHA-256 hashes for post-incident verification.',
                footer: 'SHA-256 CHAINED',
                accent: 'text-[#FCD34D]',
                tile: 'bg-[#F5B544]/10 border-[#F5B544]/25 text-[#FCD34D]',
                line: 'bg-[#F5B544]',
              },
            ].map((pillar) => (
              <div
                key={pillar.title}
                className="group relative flex flex-col justify-between overflow-hidden rounded-2xl border border-[#E5E5E5] bg-white p-7 transition-colors hover:border-[#D5D6C9] hover:bg-white"
              >
                <span className="absolute right-6 top-6 font-mono text-xs text-[#1F1F1F]/20">
                  {pillar.index}
                </span>
                <div>
                  <div className={`mb-5 inline-flex h-11 w-11 items-center justify-center rounded-xl border ${pillar.tile}`}>
                    <pillar.icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-xl font-semibold tracking-tight text-[#1F1F1F]">
                    {pillar.title}
                    <span className="ml-2 text-sm font-normal text-[#8A8A8A]">
                      {pillar.subtitle}
                    </span>
                  </h3>
                  <p className="mt-3 text-sm leading-relaxed text-[#5B5B5B]">
                    {pillar.body}
                  </p>
                </div>
                <div className="mt-7 flex items-center justify-between border-t border-[#EDEEE4] pt-4">
                  <span className="inline-flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.14em] text-[#8A8A8A]">
                    <span className={`h-1.5 w-1.5 rounded-full ${pillar.line}`} />
                    Engine output
                  </span>
                  <span className={`font-mono text-[10px] font-semibold ${pillar.accent}`}>
                    {pillar.footer}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION E: PRODUCT IN ACTION
          White section with a colourful pipeline and interactive stage tabs.
      ========================================================================= */}
      <section id="workflow" className="scroll-mt-20 bg-white text-[#1F1F1F]">
        <div className="mx-auto max-w-[1200px] px-6 py-20 md:py-24">
          <div className="max-w-3xl">
            <span className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#1F1F1F]">
              Product in action
            </span>
            <h2 className="mt-3 text-3xl font-semibold tracking-[-0.035em] sm:text-[46px] sm:leading-[1.06]">
              Unstructured rollout data.
              <br />
              Production-ready safety decisions.
            </h2>
            <p className="mt-4 max-w-2xl text-sm leading-relaxed text-[#5B5B5B]">
              RAMPART turns raw flag configuration and live metrics into an explicit,
              evidence-backed recommendation — then records why.
            </p>
          </div>

          {/* Pipeline */}
          <div className="mt-12 rounded-2xl border border-[#E5E5E5] bg-[#FAFBF5] p-5">
            <div className="mb-4 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-[#8A8A8A]">
              <GitBranch className="h-3.5 w-3.5 text-[#1F1F1F]" />
              Evidence pipeline
            </div>
            <div className="flex flex-col items-stretch gap-3 lg:flex-row lg:items-center">
              {PIPELINE.map((node, index) => (
                <React.Fragment key={node.label}>
                  <div className="flex min-w-0 flex-1 items-center gap-3 rounded-xl border border-[#E5E5E5] bg-white px-4 py-3">
                    <span className={`h-2 w-2 shrink-0 rounded-full ${node.dot}`} />
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-[#1F1F1F]">{node.label}</div>
                      <div className="truncate text-[11px] text-[#8A8A8A]">{node.sub}</div>
                    </div>
                  </div>
                  {index < PIPELINE.length - 1 && (
                    <ArrowRight className="mx-auto h-4 w-4 shrink-0 rotate-90 text-[#C9CBBF] lg:rotate-0" />
                  )}
                </React.Fragment>
              ))}
            </div>
          </div>

          {/* Stage selector */}
          <div className="mt-8 grid gap-3 md:grid-cols-3" role="tablist" aria-label="Product workflow stages">
            {WORKFLOW_STEPS.map((item, idx) => {
              const isActive = activeWorkflowStep === idx;
              return (
                <button
                  key={item.step}
                  type="button"
                  role="tab"
                  id={`workflow-tab-${idx}`}
                  aria-selected={isActive}
                  aria-controls={`workflow-panel-${idx}`}
                  tabIndex={isActive ? 0 : -1}
                  onClick={() => setActiveWorkflowStep(idx)}
                  onKeyDown={(e) => handleWorkflowKeyDown(e, idx)}
                  className={`rounded-xl border p-5 text-left transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] ${
                    isActive
                      ? item.active
                      : 'border-[#E5E5E5] bg-[#FAFBF5] hover:border-[#D5D6C9] hover:bg-white'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className={`font-mono text-[11px] font-semibold ${item.accent}`}>
                      STEP {item.step}
                    </span>
                    <span className="rounded border border-[#E5E5E5] bg-white px-2 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-wider text-[#8A8A8A]">
                      {item.tag}
                    </span>
                  </div>
                  <h3 className="mt-2 text-sm font-semibold text-[#1F1F1F]">{item.title}</h3>
                  <p className="mt-1 text-xs leading-relaxed text-[#8A8A8A]">{item.desc}</p>
                </button>
              );
            })}
          </div>

          {/* Active stage panel */}
          <div
            className="mt-4 overflow-hidden rounded-2xl border border-[#E5E5E5] bg-[#FAFBF5]"
            role="tabpanel"
            id={`workflow-panel-${activeWorkflowStep}`}
            aria-labelledby={`workflow-tab-${activeWorkflowStep}`}
          >
            {activeWorkflowStep === 0 && (
              <div className="grid items-center gap-8 p-6 sm:p-8 lg:grid-cols-12">
                <div className="lg:col-span-6">
                  <span className="inline-flex rounded-full border border-[#8B5CF6]/25 bg-[#8B5CF6]/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-[#7C3AED]">
                    Stage 1 · Gate
                  </span>
                  <h3 className="mt-3 text-2xl font-semibold tracking-tight text-[#1F1F1F]">
                    Evaluate failure scenarios before advancing a rollout.
                  </h3>
                  <p className="mt-3 text-sm leading-relaxed text-[#5B5B5B]">
                    Gate inspects proposed rollout configurations — validating variant
                    percentages and Prometheus label safety — then runs six deterministic
                    failure simulations through the Guard engine. It produces an
                    evidence-backed READY, WARNING, or BLOCKED assessment before manual
                    traffic changes are published in Flagsmith.
                  </p>
                  <ul className="mt-5 space-y-2.5">
                    {[
                      'Static configuration checks (non-negative weights, distinct variants)',
                      'Six simulated failure conditions tested through real Guard logic',
                      'Readiness assessment informs operators without mutating Flagsmith',
                    ].map((item) => (
                      <li key={item} className="flex items-start gap-2.5 text-xs text-[#4B4B4B]">
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#7C3AED]" />
                        {item}
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="lg:col-span-6">
                  <TerminalPanel accent="#8B5CF6" label="gate-pre-rollout.log">
                    <div className="text-[#8A8A8A]">// Gate pre-rollout scenario output</div>
                    <div className="font-semibold text-[#6D28D9]">&gt; EVALUATING SNAPSHOT: snap-7c3a09</div>
                    <div>✓ Scenario 1 (Normal Rollout): HEALTHY baseline confirmed [PASSED]</div>
                    <div>✓ Scenario 2 (Error Degradation): Correctly triggers AT_RISK [PASSED]</div>
                    <div>✓ Scenario 3 (Latency Degradation): Correctly triggers CRITICAL [PASSED]</div>
                    <div>✓ Scenario 4 (Insufficient Traffic): Catches INSUFFICIENT_EVIDENCE [PASSED]</div>
                    <div>✓ Scenario 5 (Stale Metrics): Telemetry lag detected [PASSED]</div>
                    <div>✓ Scenario 6 (Missing Monitoring): Telemetry omission caught [PASSED]</div>
                    <div className="mt-2 border-t border-[#E5E5E5] pt-2 font-semibold text-[#047857]">
                      GATE ASSESSMENT: READY (pre-rollout scenarios validated)
                    </div>
                  </TerminalPanel>
                </div>
              </div>
            )}

            {activeWorkflowStep === 1 && (
              <div className="grid items-center gap-8 p-6 sm:p-8 lg:grid-cols-12">
                <div className="lg:col-span-6">
                  <span className="inline-flex rounded-full border border-[#22D3EE]/25 bg-[#22D3EE]/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-[#0E7490]">
                    Stage 2 · Guard
                  </span>
                  <h3 className="mt-3 text-2xl font-semibold tracking-tight text-[#1F1F1F]">
                    Continuous telemetry evaluation with hysteresis dampening.
                  </h3>
                  <p className="mt-3 text-sm leading-relaxed text-[#5B5B5B]">
                    Once a canary is active, Guard queries Prometheus for actual system
                    response across a configurable sliding window. Unlike simple alert rules
                    that flap on transient spikes, Guard enforces minimum cooldown dwell times
                    and requires consecutive clean windows before recommending continuation.
                  </p>
                  <ul className="mt-5 space-y-2.5">
                    {[
                      'PromQL latency percentiles (P50, P90, P95) and error-rate tracking',
                      'Dual-threshold gating: warning investigation vs critical rollback advice',
                      'Stateful cooldown timers prevent premature rollout progression',
                    ].map((item) => (
                      <li key={item} className="flex items-start gap-2.5 text-xs text-[#4B4B4B]">
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#0891B2]" />
                        {item}
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="lg:col-span-6">
                  <TerminalPanel accent="#22D3EE" label="guard-window.log">
                    <div className="text-[#8A8A8A]">// Guard observation window (5 minutes)</div>
                    <div className="font-semibold text-[#0E7490]">&gt; OBSERVATION: CANARY ALLOCATION 25%</div>
                    <div>Target Metric: http_requests_duration_seconds:p95</div>
                    <div>Observed: 142ms | Configured Threshold: 200ms (Nominal)</div>
                    <div>Observed Error Rate: 0.012% | Threshold: 0.050%</div>
                    <div>Cooldown Dwell: 00:04:45 / 00:05:00 (Elapsed)</div>
                    <div>Consecutive Clean Windows: 2 / 2 required</div>
                    <div className="mt-2 border-t border-[#E5E5E5] pt-2 font-semibold text-[#047857]">
                      RECOMMENDATION: CONTINUE (safe for operator to advance)
                    </div>
                  </TerminalPanel>
                </div>
              </div>
            )}

            {activeWorkflowStep === 2 && (
              <div className="grid items-center gap-8 p-6 sm:p-8 lg:grid-cols-12">
                <div className="lg:col-span-6">
                  <span className="inline-flex rounded-full border border-[#F5B544]/30 bg-[#F5B544]/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-[#A16207]">
                    Stage 3 · Chronicle
                  </span>
                  <h3 className="mt-3 text-2xl font-semibold tracking-tight text-[#1F1F1F]">
                    Preserve tamper-evident context behind every operational event.
                  </h3>
                  <p className="mt-3 text-sm leading-relaxed text-[#5B5B5B]">
                    Chronicle packages configuration snapshots, Gate simulation outcomes,
                    telemetry summaries, and operator decisions into an append-only
                    PostgreSQL table linked via SHA-256 hash chaining. Historical records can
                    be verified as untampered during post-incident review.
                  </p>
                  <ul className="mt-5 space-y-2.5">
                    {[
                      'SHA-256 hash chaining links envelope and payload cryptographically',
                      'Append-only event history stored directly in PostgreSQL',
                      'Verifiable evidence for post-incident investigations',
                    ].map((item) => (
                      <li key={item} className="flex items-start gap-2.5 text-xs text-[#4B4B4B]">
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#D99A1F]" />
                        {item}
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="lg:col-span-6">
                  <TerminalPanel accent="#F5B544" label="chronicle-envelope.log">
                    <div className="text-[#8A8A8A]">// Chronicle event envelope (SHA-256 chained)</div>
                    <div className="font-semibold text-[#A16207]">&gt; EVENT ID: evt-018f4a10c9d7</div>
                    <div>event_type: ROLLOUT_CANARY_PROMOTED</div>
                    <div className="break-all">
                      <span className="text-[#8A8A8A]">prev_hash: </span>
                      e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
                    </div>
                    <div className="break-all">
                      <span className="text-[#8A8A8A]">event_hash: </span>
                      8f4a10c9d7a2283bf3589b21a814de3910c2830a84b01e9124a9193d9e80211a
                    </div>
                    <div>evidence_kind: EVIDENCE_GUARD_TELEMETRY</div>
                    <div>chain_verified: true (sequential hash linkage valid)</div>
                    <div className="mt-2 border-t border-[#E5E5E5] pt-2 font-semibold text-[#A16207]">
                      STATUS: COMMITTED TO TAMPER-EVIDENT EVENT HISTORY
                    </div>
                  </TerminalPanel>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION F: OPERATIONAL VISIBILITY
          Full-bleed charcoal statement with a dark interactive console.
      ========================================================================= */}
      <section id="visibility" className="relative scroll-mt-20 overflow-hidden bg-[#1F1F1F] text-white">
        <div className="pointer-events-none absolute -left-24 top-0 h-[420px] w-[420px] rounded-full bg-[#22D3EE]/25 blur-[130px]" />
        <div className="pointer-events-none absolute -right-20 bottom-0 h-[420px] w-[420px] rounded-full bg-[#8B5CF6]/30 blur-[130px]" />
        <div
          className="pointer-events-none absolute inset-0 opacity-20"
          style={{
            backgroundImage:
              'linear-gradient(to right, rgba(255,255,255,0.18) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.18) 1px, transparent 1px)',
            backgroundSize: '56px 56px',
            maskImage: 'radial-gradient(ellipse 70% 60% at 50% 30%, #000 40%, transparent 100%)',
            WebkitMaskImage: 'radial-gradient(ellipse 70% 60% at 50% 30%, #000 40%, transparent 100%)',
          }}
        />

        <div className="relative mx-auto max-w-[1200px] px-6 py-20 md:py-24">
          <div className="mx-auto max-w-3xl text-center">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.18em]">
              <Eye className="h-3.5 w-3.5" />
              Operational visibility
            </span>
            <h2 className="mt-4 text-3xl font-semibold tracking-[-0.035em] sm:text-5xl sm:leading-[1.05]">
              Built for work you can't afford to get wrong.
            </h2>
            <p className="mx-auto mt-4 max-w-2xl text-sm leading-relaxed text-white/80">
              No black boxes. Every recommendation arrives with observed telemetry,
              configured thresholds, and audit evidence attached.
            </p>
          </div>

          {/* Facet tabs */}
          <div
            className="mt-10 flex flex-wrap justify-center gap-2"
            role="tablist"
            aria-label="Operational facet tabs"
          >
            {[
              { id: 'rollout', label: '1 · Rollout state' },
              { id: 'telemetry', label: '2 · Risk indicators' },
              { id: 'recommendation', label: '3 · Recommendations' },
              { id: 'chronicle', label: '4 · Audit chain' },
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
                className={`rounded-lg px-4 py-2 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white ${
                  activeVisibilityFacet === facet.id
                    ? 'bg-[#F6F7ED] text-[#1F1F1F] shadow-lg'
                    : 'border border-white/20 bg-white/10 text-white/80 hover:bg-white/15 hover:text-white'
                }`}
              >
                {facet.label}
              </button>
            ))}
          </div>

          {/* Dark console card */}
          <div
            className="mt-6 overflow-hidden rounded-2xl border border-white/15 bg-[#141414] shadow-[0_40px_120px_-40px_rgba(0,0,0,0.8)]"
            role="tabpanel"
            id={`facet-panel-${activeVisibilityFacet}`}
            aria-labelledby={`facet-tab-${activeVisibilityFacet}`}
          >
            {activeVisibilityFacet === 'rollout' && (
              <div className="space-y-6 p-6 sm:p-8">
                <div className="flex flex-col justify-between gap-4 border-b border-white/10 pb-4 sm:flex-row sm:items-center">
                  <div>
                    <span className="font-mono text-[10px] uppercase tracking-wider text-[#A8A49B]">
                      Feature flag
                    </span>
                    <h3 className="mt-0.5 flex items-center gap-2 font-mono text-base font-semibold text-white">
                      payment_orchestrator_v3
                      <span className="rounded border border-[#34D399]/30 bg-[#34D399]/10 px-2 py-0.5 font-mono text-[9px] font-semibold text-[#6EE7B7]">
                        ACTIVE CANARY
                      </span>
                    </h3>
                  </div>
                  <div className="flex flex-wrap items-center gap-3 font-mono text-xs">
                    <span className="text-[#A8A49B]">
                      Environment: <strong className="text-white">production</strong>
                    </span>
                    <span className="text-[#A8A49B]">
                      Snapshot: <strong className="text-[#67E8F9]">snap-48a192b</strong>
                    </span>
                  </div>
                </div>

                <div className="grid gap-4 font-mono text-xs md:grid-cols-3">
                  <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                    <span className="text-[10px] uppercase tracking-wider text-[#A8A49B]">Control allocation</span>
                    <div className="mt-1 text-2xl font-semibold text-white">70.0%</div>
                    <span className="text-[10px] text-[#A8A49B]">Variant: legacy_checkout</span>
                  </div>
                  <div className="rounded-xl border border-[#8B5CF6]/30 bg-[#8B5CF6]/[0.08] p-4">
                    <span className="text-[10px] uppercase tracking-wider text-[#A78BFA]">Treatment canary</span>
                    <div className="mt-1 text-2xl font-semibold text-[#C4B5FD]">30.0%</div>
                    <span className="text-[10px] text-[#A8A49B]">Variant: express_checkout_v3</span>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[0.03] p-4">
                    <span className="text-[10px] uppercase tracking-wider text-[#A8A49B]">Fallback behaviour</span>
                    <div className="mt-1 text-2xl font-semibold text-[#6EE7B7]">DEFINED</div>
                    <span className="text-[10px] text-[#A8A49B]">Default: legacy_checkout</span>
                  </div>
                </div>

                <div className="flex items-center justify-between rounded-xl border border-white/10 bg-white/[0.02] px-4 py-3 font-mono text-[11px] text-[#B5B1A9]">
                  <span>Configuration validation: allocations sum to 100.0% (verified in snapshot)</span>
                  <span className="font-semibold text-[#6EE7B7]">100.00%</span>
                </div>
              </div>
            )}

            {activeVisibilityFacet === 'telemetry' && (
              <div className="space-y-6 p-6 sm:p-8">
                <div className="flex flex-col justify-between gap-2 border-b border-white/10 pb-4 sm:flex-row sm:items-center">
                  <h3 className="font-mono text-base font-semibold text-white">
                    Prometheus telemetry observations
                  </h3>
                  <span className="font-mono text-[11px] text-[#A8A49B]">
                    Resolution: 15s · Sliding window: 5m
                  </span>
                </div>

                <div className="grid gap-4 font-mono text-xs md:grid-cols-2">
                  <div className="space-y-2 rounded-xl border border-white/10 bg-white/[0.03] p-4">
                    <div className="flex justify-between text-[10px]">
                      <span className="text-[#A8A49B]">P95 LATENCY OBSERVATION</span>
                      <span className="font-semibold text-[#6EE7B7]">NOMINAL</span>
                    </div>
                    <div className="text-2xl font-semibold text-white">142ms</div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/10">
                      <div className="h-full w-[71%] bg-gradient-to-r from-[#8B5CF6] to-[#22D3EE]" />
                    </div>
                    <span className="text-[10px] text-[#A8A49B]">
                      Policy threshold: 200ms · Baseline: 135ms
                    </span>
                  </div>

                  <div className="space-y-2 rounded-xl border border-white/10 bg-white/[0.03] p-4">
                    <div className="flex justify-between text-[10px]">
                      <span className="text-[#A8A49B]">HTTP ERROR RATE</span>
                      <span className="font-semibold text-[#6EE7B7]">STABLE</span>
                    </div>
                    <div className="text-2xl font-semibold text-white">0.012%</div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/10">
                      <div className="h-full w-[24%] bg-gradient-to-r from-[#34D399] to-[#22D3EE]" />
                    </div>
                    <span className="text-[10px] text-[#A8A49B]">
                      Warning: 0.050% · Critical: 0.200%
                    </span>
                  </div>
                </div>

                <div className="flex flex-col justify-between gap-2 rounded-xl border border-white/10 bg-white/[0.02] px-4 py-3 font-mono text-[11px] text-[#B5B1A9] sm:flex-row sm:items-center">
                  <span>Outbound Prometheus query: host validated against private-IP restrictions</span>
                  <span className="font-semibold text-[#67E8F9]">VALIDATED</span>
                </div>
              </div>
            )}

            {activeVisibilityFacet === 'recommendation' && (
              <div className="space-y-6 p-6 sm:p-8">
                <div className="flex flex-col justify-between gap-2 border-b border-white/10 pb-4 sm:flex-row sm:items-center">
                  <h3 className="font-mono text-base font-semibold text-white">
                    Guard telemetry assessment &amp; guidance
                  </h3>
                  <span className="rounded border border-[#34D399]/30 bg-[#34D399]/10 px-2 py-0.5 font-mono text-[10px] font-semibold text-[#6EE7B7]">
                    EVIDENCE QUALITY: SUFFICIENT
                  </span>
                </div>

                <div className="space-y-3 rounded-xl border border-[#34D399]/25 bg-[#34D399]/[0.08] p-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <CheckCircle2 className="h-5 w-5 text-[#6EE7B7]" />
                      <span className="font-mono text-sm font-semibold text-[#A7F3D0]">
                        RECOMMENDED ACTION: CONTINUE
                      </span>
                    </div>
                    <span className="rounded border border-[#34D399]/25 bg-[#34D399]/10 px-2 py-0.5 font-mono text-[10px] text-[#A7F3D0]">
                      Cooldown dwell met (05:00 elapsed)
                    </span>
                  </div>
                  <p className="text-xs leading-relaxed text-[#B5B1A9]">
                    All observed metrics are comfortably within configured policy thresholds.
                    Zero breaches occurred across two consecutive five-minute sampling windows.
                    The Guard engine recommends that it is safe to continue advancing the
                    canary allocation.
                  </p>
                </div>

                <div className="grid gap-3 font-mono text-[11px] sm:grid-cols-3">
                  <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                    <span className="text-[#A8A49B]">Evaluation window</span>
                    <div className="mt-0.5 font-semibold text-white">5 minutes (sliding)</div>
                  </div>
                  <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                    <span className="text-[#A8A49B]">Consecutive clean windows</span>
                    <div className="mt-0.5 font-semibold text-[#6EE7B7]">2 / 2 required</div>
                  </div>
                  <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3">
                    <span className="text-[#A8A49B]">Evidence freshness</span>
                    <div className="mt-0.5 font-semibold text-white">10s lag (nominal)</div>
                  </div>
                </div>
              </div>
            )}

            {activeVisibilityFacet === 'chronicle' && (
              <div className="space-y-6 p-6 sm:p-8">
                <div className="flex flex-col justify-between gap-2 border-b border-white/10 pb-4 sm:flex-row sm:items-center">
                  <h3 className="font-mono text-base font-semibold text-white">
                    Recent tamper-evident evidence chain
                  </h3>
                  <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-semibold text-[#6EE7B7]">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Chain verified (SHA-256)
                  </span>
                </div>

                <div className="space-y-2.5 font-mono text-[11px]">
                  {[
                    { id: 'evt-018f4a10', type: 'ROLLOUT_DECISION_RECORDED', source: 'GuardOrchestrator', time: '2 minutes ago', hash: '8f4a10c9d7a2283bf3589b21a814de39', color: 'text-[#A78BFA]' },
                    { id: 'evt-018f49f2', type: 'TELEMETRY_WINDOW_EVALUATED', source: 'GuardEngine', time: '7 minutes ago', hash: '49f21b7e802a94f1082c918301928410', color: 'text-[#67E8F9]' },
                    { id: 'evt-018f49a1', type: 'GATE_EVALUATION_COMPLETED', source: 'GateEngine', time: '12 minutes ago', hash: '9a102c48192a83019284918230192849', color: 'text-[#FCD34D]' },
                    { id: 'evt-018f4970', type: 'SNAPSHOT_RETRIEVED', source: 'FlagsmithAdapter', time: '15 minutes ago', hash: '970a192840192849182301928491029481', color: 'text-[#D6D2C9]' },
                  ].map((evt) => (
                    <div
                      key={evt.id}
                      className="flex flex-col justify-between gap-2 rounded-lg border border-white/10 bg-white/[0.03] p-3 sm:flex-row sm:items-center"
                    >
                      <div className="flex min-w-0 items-center gap-2">
                        <Hash className={`h-3.5 w-3.5 shrink-0 ${evt.color}`} />
                        <span className="truncate font-semibold text-white">{evt.type}</span>
                        <span className="shrink-0 font-sans text-[10px] text-[#A8A49B]">
                          by {evt.source}
                        </span>
                      </div>
                      <div className="flex shrink-0 items-center gap-4 text-[#A8A49B]">
                        <span className={`max-w-[200px] truncate text-[10px] ${evt.color}`}>
                          {evt.hash}…
                        </span>
                        <span className="text-[10px]">{evt.time}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="border-t border-white/10 bg-white/[0.02] px-4 py-2 text-center">
              <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-[#8A857C]">
                Illustrative operator console preview · demonstration data
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION G: CAPABILITIES
      ========================================================================= */}
      <section id="capabilities" className="scroll-mt-20 bg-[#F6F7ED]">
        <div className="mx-auto max-w-[1200px] px-6 py-20 md:py-24">
          <div className="mx-auto max-w-3xl text-center">
            <span className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.2em] text-[#0E7490]">
              <Layers className="h-3.5 w-3.5" />
              System capabilities
            </span>
            <h2 className="mt-3 text-3xl font-semibold tracking-[-0.035em] sm:text-5xl">
              Components that compose into workflows.
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-sm leading-relaxed text-[#5B5B5B]">
              Purpose-built pieces that bridge feature flagging and observability into a
              reliable safety harness.
            </p>
          </div>

          {/* Component strip */}
          <div className="mt-12 overflow-hidden rounded-2xl border border-[#E5E5E5] bg-white p-5">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              {[
                { label: 'Snapshot', color: 'text-[#1F1F1F]' },
                { label: 'Simulate', color: 'text-[#6D28D9]' },
                { label: 'Observe', color: 'text-[#0E7490]' },
                { label: 'Recommend', color: 'text-[#047857]' },
                { label: 'Record', color: 'text-[#A16207]' },
              ].map((step, index) => (
                <React.Fragment key={step.label}>
                  <div className="flex min-w-0 flex-1 items-center gap-2.5">
                    <span className={`font-mono text-[10px] ${step.color}`}>0{index + 1}</span>
                    <span className="truncate text-sm font-semibold text-[#1F1F1F]">{step.label}</span>
                  </div>
                  {index < 4 && <ArrowRight className="hidden h-4 w-4 shrink-0 text-[#1F1F1F]/20 sm:block" />}
                </React.Fragment>
              ))}
            </div>
            <div className="mt-4 h-1 w-full overflow-hidden rounded-full bg-[#E5E5E5]">
              <div className="h-full w-full bg-gradient-to-r from-[#1F1F1F] via-[#8B5CF6] via-[#22D3EE] to-[#F5B544]" />
            </div>
          </div>

          <div className="mt-8 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {CAPABILITIES.map((capability) => (
              <div
                key={capability.title}
                className="rounded-2xl border border-[#E5E5E5] bg-white p-6 transition-colors hover:border-[#D5D6C9] hover:bg-white"
              >
                <div className={`mb-4 inline-flex h-10 w-10 items-center justify-center rounded-lg border ${capability.iconClass}`}>
                  <capability.icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-semibold tracking-tight text-[#1F1F1F]">
                  {capability.title}
                </h3>
                <p className="mt-2 text-xs leading-relaxed text-[#5B5B5B]">
                  {capability.body}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION H: ARCHITECTURE & TRUST
      ========================================================================= */}
      <section id="architecture" className="scroll-mt-20 border-t border-[#E5E5E5] bg-[#F6F7ED] text-[#1F1F1F]">
        <div className="mx-auto max-w-[1200px] px-6 py-20 md:py-24">
          <div className="grid gap-12 lg:grid-cols-12 lg:items-start">
            <div className="lg:col-span-5">
              <span className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.2em] text-[#1F1F1F]">
                <Lock className="h-3.5 w-3.5" />
                Architecture &amp; security
              </span>
              <h2 className="mt-3 text-3xl font-semibold tracking-[-0.035em] sm:text-[46px] sm:leading-[1.06]">
                Your flags. Your metrics.
                <br />
                Your infrastructure.
              </h2>
              <p className="mt-4 max-w-md text-sm leading-relaxed text-[#5B5B5B]">
                RAMPART is self-hosted, deterministic, and built inside zero-trust
                boundaries. Nothing about your rollout configuration leaves your
                infrastructure.
              </p>

              <ul className="mt-8 space-y-4">
                {[
                  {
                    icon: Scale,
                    title: 'Deterministic evaluation',
                    body: 'Explicit, reproducible rules and hysteresis windows — no opaque models or unpredictable heuristics.',
                  },
                  {
                    icon: Lock,
                    title: 'Session hardening',
                    body: 'Argon2id password hashing, server-side HttpOnly cookies, and in-memory CSRF tokens.',
                  },
                  {
                    icon: ShieldCheck,
                    title: 'Outbound SSRF filtering',
                    body: 'Every outbound request validates private, link-local, and cloud-metadata address blocks.',
                  },
                ].map((item) => (
                  <li key={item.title} className="flex gap-3">
                    <span className="mt-0.5 inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[#E1E2D6] bg-white text-[#1F1F1F]">
                      <item.icon className="h-4 w-4" />
                    </span>
                    <div>
                      <div className="text-sm font-semibold text-[#1F1F1F]">{item.title}</div>
                      <p className="mt-0.5 text-xs leading-relaxed text-[#5B5B5B]">{item.body}</p>
                    </div>
                  </li>
                ))}
              </ul>
            </div>

            <div className="lg:col-span-7">
              <div className="overflow-hidden rounded-2xl border border-[#E1E2D6] bg-white shadow-[0_24px_60px_-40px_rgba(31,31,31,0.15)]">
                <div className="flex items-center justify-between border-b border-[#E5E5E5] bg-[#FAFBF5] px-5 py-3">
                  <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-[#8A8A8A]">
                    Security &amp; deployment guarantees
                  </span>
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-[#34D399]/30 bg-[#34D399]/10 px-2 py-0.5 font-mono text-[9px] font-semibold text-[#0E9F6E]">
                    <Check className="h-3 w-3" />
                    VERIFIED
                  </span>
                </div>
                <div className="divide-y divide-[#EDEEE4]">
                  {GUARANTEES.map((row) => (
                    <div key={row.label} className="flex flex-col gap-2 px-5 py-3.5 sm:flex-row sm:items-center sm:justify-between">
                      <span className="text-xs font-semibold uppercase tracking-wider text-[#8A8A8A]">
                        {row.label}
                      </span>
                      <div className="flex flex-wrap items-center gap-3 sm:justify-end">
                        <span className="text-xs text-[#4B4B4B]">{row.value}</span>
                        <span className={`rounded border px-2 py-0.5 font-mono text-[9px] font-semibold ${row.tagClass}`}>
                          {row.tag}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-3">
                {[
                  { icon: Server, label: 'Docker Compose', value: 'One-command deploy' },
                  { icon: Database, label: 'PostgreSQL', value: 'Alembic migrations' },
                  { icon: Zap, label: 'Out-of-band', value: 'Zero user-path cost' },
                ].map((item) => (
                  <div key={item.label} className="rounded-xl border border-[#E1E2D6] bg-white p-4">
                    <item.icon className="h-4 w-4 text-[#1F1F1F]" />
                    <div className="mt-2 text-xs font-semibold text-[#1F1F1F]">{item.label}</div>
                    <div className="text-[11px] text-[#8A8A8A]">{item.value}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION I: FINAL CTA
      ========================================================================= */}
      <section className="relative overflow-hidden bg-[#1F1F1F] text-white">
        <div className="pointer-events-none absolute left-1/2 top-1/2 h-[520px] w-[720px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-[#22D3EE]/15 blur-[140px]" />
        <div className="pointer-events-none absolute bottom-0 right-1/4 h-[300px] w-[300px] rounded-full bg-[#8B5CF6]/20 blur-[120px]" />
        <div
          className="pointer-events-none absolute inset-0 opacity-30"
          style={{
            backgroundImage:
              'linear-gradient(to right, rgba(255,255,255,0.06) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.06) 1px, transparent 1px)',
            backgroundSize: '64px 64px',
            maskImage: 'radial-gradient(ellipse 60% 70% at 50% 50%, #000 30%, transparent 100%)',
            WebkitMaskImage: 'radial-gradient(ellipse 60% 70% at 50% 50%, #000 30%, transparent 100%)',
          }}
        />
        <div className="relative mx-auto max-w-[1200px] px-6 py-24 md:py-32">
          <div className="max-w-3xl">
            <span className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#67E8F9]">
              Deploy with confidence
            </span>
            <h2 className="mt-3 text-5xl font-semibold tracking-[-0.05em] sm:text-7xl lg:text-8xl">
              Start free.
            </h2>
            <p className="mt-5 max-w-xl text-sm leading-relaxed text-[#C9C5BC] sm:text-base">
              Connect Flagsmith and Prometheus to a deterministic safety layer. Self-hosted,
              MIT licensed, and auditable end to end.
            </p>

            <div className="mt-9 flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={handlePrimaryCta}
                className="inline-flex items-center gap-2 rounded-lg bg-[#F6F7ED] px-6 py-3.5 text-sm font-semibold text-[#1F1F1F] shadow-[0_20px_50px_-12px_rgba(0,0,0,0.35)] transition-colors hover:bg-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6] focus-visible:ring-offset-2 focus-visible:ring-offset-[#1F1F1F]"
              >
                {primaryCtaLabel}
                <ArrowRight className="h-4 w-4" />
              </button>
              <a
                href="https://github.com/Nithin-Bhargav-07/RAMPART"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-2 rounded-lg border border-white/20 bg-white/5 px-6 py-3.5 text-sm font-medium text-[#E7E3DA] transition-colors hover:border-white/30 hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#8B5CF6]"
              >
                <Terminal className="h-4 w-4" />
                View on GitHub
                <ArrowUpRight className="h-3.5 w-3.5 text-[#A8A49B]" />
              </a>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-2 text-[11px] uppercase tracking-[0.14em] text-[#A8A49B]">
              <span className="inline-flex items-center gap-1.5">
                <Check className="h-3.5 w-3.5 text-[#6EE7B7]" />
                No credit card
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Check className="h-3.5 w-3.5 text-[#6EE7B7]" />
                Self-hosted
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Check className="h-3.5 w-3.5 text-[#6EE7B7]" />
                MIT open source
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION J: FOOTER
      ========================================================================= */}
      <footer className="border-t border-white/10 bg-[#141414] text-white">
        <div className="mx-auto max-w-[1200px] px-6 py-14">
          <div className="grid gap-10 pb-12 md:grid-cols-5">
            <div className="space-y-4 md:col-span-2">
              <RampartLogo iconSize="sm" showWordmark={true} className="dark [&>span]:text-white" />
              <p className="max-w-sm text-xs leading-relaxed text-[#A8A49B]">
                Risk-Aware Monitoring and Protection for Adaptive Rollouts and Treatments.
                A self-hosted safety engine bridging feature flags and observability.
              </p>
              {systemOnline !== null && (
                <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.03] px-2.5 py-1 font-mono text-[10px] text-[#B5B1A9]">
                  <span className={`h-1.5 w-1.5 rounded-full ${systemOnline ? 'bg-[#34D399]' : 'bg-[#FB7185]'}`} />
                  {systemOnline ? 'System core: online (PostgreSQL ready)' : 'System core: degraded'}
                </div>
              )}
            </div>

            <div className="space-y-3">
              <h4 className="text-[10px] font-semibold uppercase tracking-[0.18em] text-white">
                Safety engines
              </h4>
              <ul className="space-y-2 text-xs text-[#A8A49B]">
                <li><button type="button" onClick={() => scrollToSection('workflow')} className="transition-colors hover:text-white">Gate pre-rollout</button></li>
                <li><button type="button" onClick={() => scrollToSection('workflow')} className="transition-colors hover:text-white">Guard telemetry</button></li>
                <li><button type="button" onClick={() => scrollToSection('workflow')} className="transition-colors hover:text-white">Chronicle journal</button></li>
                <li><button type="button" onClick={() => scrollToSection('visibility')} className="transition-colors hover:text-white">Operational visibility</button></li>
              </ul>
            </div>

            <div className="space-y-3">
              <h4 className="text-[10px] font-semibold uppercase tracking-[0.18em] text-white">
                Architecture
              </h4>
              <ul className="space-y-2 text-xs text-[#A8A49B]">
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="transition-colors hover:text-white">Read-only adapter</button></li>
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="transition-colors hover:text-white">Prometheus PromQL</button></li>
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="transition-colors hover:text-white">PostgreSQL persistence</button></li>
                <li><button type="button" onClick={() => scrollToSection('architecture')} className="transition-colors hover:text-white">SHA-256 ledger</button></li>
              </ul>
            </div>

            <div className="space-y-3">
              <h4 className="text-[10px] font-semibold uppercase tracking-[0.18em] text-white">
                Repository
              </h4>
              <ul className="space-y-2 text-xs text-[#A8A49B]">
                <li>
                  <a
                    href="https://github.com/Nithin-Bhargav-07/RAMPART"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 transition-colors hover:text-white"
                  >
                    GitHub source <ExternalLink className="h-3 w-3" />
                  </a>
                </li>
                <li>MIT open source</li>
                <li>FastAPI + React 18</li>
              </ul>
            </div>
          </div>

          <div className="flex flex-col items-center justify-between gap-3 border-t border-white/10 pt-8 font-mono text-[10px] text-[#8A857C] sm:flex-row">
            <p>© 2026 RAMPART Project. Autonomous progressive rollout safety infrastructure.</p>
            <p>Single-administrator session hardening · Zero token storage in localStorage</p>
          </div>
        </div>
      </footer>
    </div>
  );
};

/**
 * Shared light terminal card used by the workflow stage panels.
 * Keeps the mono styling consistent without repeating markup.
 */
const TerminalPanel: React.FC<{
  accent: string;
  label: string;
  children: React.ReactNode;
}> = ({ accent, label, children }) => (
  <div className="overflow-hidden rounded-xl border border-[#E1E2D6] bg-[#FAFBF5]">
    <div className="flex items-center justify-between border-b border-[#E5E5E5] px-4 py-2.5">
      <div className="flex items-center gap-1.5">
        <span className="h-2 w-2 rounded-full" style={{ backgroundColor: accent }} />
        <span className="font-mono text-[10px] text-[#8A8A8A]">{label}</span>
      </div>
      <span className="font-mono text-[9px] uppercase tracking-wider text-[#A8A8A8]">
        rampart
      </span>
    </div>
    <div className="space-y-1.5 p-4 font-mono text-[11px] leading-relaxed text-[#4B4B4B]">
      {children}
    </div>
  </div>
);
