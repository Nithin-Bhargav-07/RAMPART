import React from 'react';
import { Link, NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  GitBranch,
  ShieldCheck,
  Activity,
  ScrollText,
  Settings,
  ChevronLeft,
  ChevronRight,
  BookOpen,
} from 'lucide-react';
import { clsx } from 'clsx';
import { Tooltip } from '../ui/Tooltip';
import { RampartMark } from '../ui/RampartLogo';

interface NavItem {
  label: string;
  to: string;
  icon: React.ElementType;
  description: string;
}

const NAV_ITEMS: NavItem[] = [
  {
    label: 'Overview',
    to: '/app',
    icon: LayoutDashboard,
    description: 'System metrics & rollout summary',
  },
  {
    label: 'Rollouts',
    to: '/app/rollouts',
    icon: GitBranch,
    description: 'Active & canary rollouts',
  },
  {
    label: 'Gate',
    to: '/app/gate',
    icon: ShieldCheck,
    description: 'Pre-rollout verification & scenarios',
  },
  {
    label: 'Guard',
    to: '/app/guard',
    icon: Activity,
    description: 'Telemetry risk & recommendations',
  },
  {
    label: 'Chronicle',
    to: '/app/chronicle',
    icon: ScrollText,
    description: 'Tamper-evident audit timeline',
  },
  {
    label: 'Settings',
    to: '/app/settings',
    icon: Settings,
    description: 'Flagsmith & Prometheus connections',
  },
];

export interface SidebarProps {
  isCollapsed: boolean;
  onToggleCollapse: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ isCollapsed, onToggleCollapse }) => {
  return (
    <aside
      className={clsx(
        'relative flex flex-col h-screen select-none transition-all duration-300 z-30',
        'bg-[#12151D] dark:bg-[#12151D]',
        'border-r border-[#2B3241] text-[#A1A5B5]',
        isCollapsed ? 'w-[72px]' : 'w-64'
      )}
    >
      {/* Brand Header */}
      <div className="flex items-center justify-between h-16 px-4 border-b border-[#2B3241] shrink-0">
        <NavLink to="/app" className="flex items-center gap-3 overflow-hidden group">
          <div className="h-9 w-9 rounded-lg bg-white/10 flex items-center justify-center text-white shadow-2xs group-hover:bg-white/15 transition-colors shrink-0">
            <RampartMark className="h-5 w-5" />
          </div>
          {!isCollapsed && (
            <div className="flex flex-col min-w-0 transition-opacity duration-200">
              <span className="font-mono font-bold tracking-wider text-base text-[#ECECF4] flex items-center gap-1.5">
                RAMPART
                <span className="text-2xs font-mono font-normal uppercase px-1.5 py-0.2 rounded bg-[#202635] text-[#A1A5B5] border border-[#2B3241]">
                  v0.1
                </span>
              </span>
              <span className="text-3xs text-[#777F90] font-mono tracking-widest uppercase truncate">
                Command Center
              </span>
            </div>
          )}
        </NavLink>

        <button
          type="button"
          onClick={onToggleCollapse}
          className="rounded p-1 text-[#777F90] hover:text-[#ECECF4] hover:bg-[#202635] transition-colors"
          title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {isCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 overflow-y-auto py-4 px-2 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/app'}
              className={({ isActive }) =>
                clsx(
                  'group flex items-center rounded-lg px-3 py-2.5 text-xs font-medium transition-all relative',
                  isActive
                    ? 'bg-[#202635] text-[#ECECF4] font-semibold shadow-xs'
                    : 'text-[#A1A5B5] hover:text-[#ECECF4] hover:bg-[#1A1E29]'
                )
              }
            >
              {({ isActive }) => {
                const content = (
                  <div className="flex items-center gap-3 w-full">
                    <Icon
                      className={clsx(
                        'h-5 w-5 shrink-0 transition-colors',
                        isActive ? 'text-[#F6F7ED]' : 'text-[#777F90] group-hover:text-[#A1A5B5]'
                      )}
                    />
                    {!isCollapsed && (
                      <div className="flex flex-col truncate">
                        <span className="truncate text-xs">{item.label}</span>
                        <span className="text-3xs text-[#777F90] font-normal truncate">
                          {item.description}
                        </span>
                      </div>
                    )}
                    {isActive && (
                      <span className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-5 rounded-r bg-[#F6F7ED]" />
                    )}
                  </div>
                );

                if (isCollapsed) {
                  return (
                    <Tooltip content={`${item.label} — ${item.description}`} position="right">
                      {content}
                    </Tooltip>
                  );
                }

                return content;
              }}
            </NavLink>
          );
        })}
      </nav>

      {/* Sidebar Footer */}
      <div className="p-3 border-t border-[#2B3241] shrink-0">
        {!isCollapsed ? (
          <div className="p-3 rounded-lg bg-[#191E29] border border-[#2B3241] text-2xs space-y-2">
            <div className="flex items-center justify-between text-[#ECECF4] font-medium">
              <span>Operational Mode</span>
              <span className="inline-flex items-center gap-1 text-3xs font-mono px-1.5 py-0.5 rounded bg-[#152720] text-[#59B99A] border border-[#204437]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#59B99A]" />
                SAFE
              </span>
            </div>
            <p className="text-3xs text-[#777F90] leading-relaxed">
              Read-only safety barrier active. No remote feature modifications.
            </p>
            <Link
              to="/app/docs"
              className="text-3xs text-[#A1A5B5] hover:text-white inline-flex items-center gap-1 font-mono transition-colors"
            >
              RAMPART Documentation <BookOpen className="h-2.5 w-2.5" />
            </Link>
          </div>
        ) : (
          <div className="flex justify-center">
            <Tooltip content="Operational Mode: SAFE (Read-Only)" position="right">
              <span className="h-2.5 w-2.5 rounded-full bg-[#59B99A]" />
            </Tooltip>
          </div>
        )}
      </div>
    </aside>
  );
};
