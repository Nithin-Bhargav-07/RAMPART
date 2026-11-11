import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  GitBranch,
  ShieldCheck,
  Activity,
  ScrollText,
  Settings,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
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
        'bg-[#171B22] dark:bg-[#191D25]',
        'border-r border-[#303946] text-[#A0A8B5]',
        isCollapsed ? 'w-[72px]' : 'w-64'
      )}
    >
      {/* Brand Header */}
      <div className="flex items-center justify-between h-16 px-4 border-b border-[#303946] shrink-0">
        <NavLink to="/app" className="flex items-center gap-3 overflow-hidden group">
          <div className="h-9 w-9 rounded-lg bg-[#477BC4] dark:bg-[#83A9E8] flex items-center justify-center text-white dark:text-[#111318] shadow-2xs group-hover:bg-[#356BAF] dark:group-hover:bg-[#9AB9ED] transition-colors shrink-0">
            <RampartMark className="h-5 w-5" />
          </div>
          {!isCollapsed && (
            <div className="flex flex-col min-w-0 transition-opacity duration-200">
              <span className="font-mono font-bold tracking-wider text-base text-[#F1F3F6] flex items-center gap-1.5">
                RAMPART
                <span className="text-2xs font-mono font-normal uppercase px-1.5 py-0.2 rounded bg-[#26364B] text-[#83A9E8] border border-[#83A9E8]/35">
                  v0.1
                </span>
              </span>
              <span className="text-3xs text-[#737E8D] font-mono tracking-widest uppercase truncate">
                Command Center
              </span>
            </div>
          )}
        </NavLink>

        <button
          type="button"
          onClick={onToggleCollapse}
          className="rounded p-1 text-[#737E8D] hover:text-[#F1F3F6] hover:bg-[#252D38] transition-colors"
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
                    ? 'bg-[#26364B] text-[#F1F3F6] font-semibold shadow-xs'
                    : 'text-[#A0A8B5] hover:text-[#F1F3F6] hover:bg-[#252D38]/60'
                )
              }
            >
              {({ isActive }) => {
                const content = (
                  <div className="flex items-center gap-3 w-full">
                    <Icon
                      className={clsx(
                        'h-5 w-5 shrink-0 transition-colors',
                        isActive ? 'text-[#83A9E8]' : 'text-[#737E8D] group-hover:text-[#A0A8B5]'
                      )}
                    />
                    {!isCollapsed && (
                      <div className="flex flex-col truncate">
                        <span className="truncate text-xs">{item.label}</span>
                        <span className="text-3xs text-[#737E8D] font-normal truncate">
                          {item.description}
                        </span>
                      </div>
                    )}
                    {isActive && (
                      <span className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-5 rounded-r bg-[#83A9E8]" />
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

      {/* Footer / Engine Status */}
      <div className="p-3 border-t border-[#303946] shrink-0">
        {!isCollapsed ? (
          <div className="p-2.5 rounded-lg bg-[#202630] border border-[#303946]">
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-3xs font-mono font-bold tracking-wider text-[#A0A8B5] uppercase">
                Architecture
              </span>
              <span className="h-1.5 w-1.5 rounded-full bg-[#55A985] animate-pulse" />
            </div>
            <p className="text-3xs text-[#737E8D] font-mono leading-tight">
              Gate → Guard → Chronicle
            </p>
            <div className="mt-2 pt-2 border-t border-[#303946] flex items-center justify-between text-3xs text-[#737E8D]">
              <span>Docs</span>
              <a
                href="https://github.com/Nithin-Bhargav-07/Rampart-demo"
                target="_blank"
                rel="noreferrer"
                className="hover:text-[#83A9E8] inline-flex items-center gap-0.5 transition-colors"
              >
                GitHub <ExternalLink className="h-2.5 w-2.5" />
              </a>
            </div>
          </div>
        ) : (
          <div className="flex justify-center">
            <Tooltip content="Gate → Guard → Chronicle Active" position="right">
              <span className="h-2 w-2 rounded-full bg-[#55A985] animate-pulse" />
            </Tooltip>
          </div>
        )}
      </div>
    </aside>
  );
};
