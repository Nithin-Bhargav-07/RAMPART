import React, { useEffect, useState } from 'react';
import { Sun, Moon, Server, AlertCircle } from 'lucide-react';
import { useTheme } from '../../context/ThemeContext';
import { AccountMenu } from './AccountMenu';
import { getHealth, getReadiness } from '../../api/health';
import { Tooltip } from '../ui/Tooltip';

export const Header: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const [systemReady, setSystemReady] = useState<boolean | null>(null);
  const [appVersion, setAppVersion] = useState<string>('v0.1.0');

  useEffect(() => {
    let isMounted = true;
    const checkStatus = async () => {
      try {
        const [health, readiness] = await Promise.all([getHealth(), getReadiness()]);
        if (isMounted) {
          setSystemReady(health.status === 'ok' && readiness.database === 'connected');
          if (health.version) {
            setAppVersion(`v${health.version}`);
          }
        }
      } catch {
        if (isMounted) {
          setSystemReady(false);
        }
      }
    };

    checkStatus();
    const interval = setInterval(checkStatus, 30000); // 30s background poll
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, []);

  return (
    <header className="sticky top-0 z-20 flex h-16 w-full items-center justify-between border-b border-stone-200/90 dark:border-brand-slate-border bg-white/80 dark:bg-brand-slate-shell/80 px-6 backdrop-blur-md transition-colors">
      {/* Left side: System status badge */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          {systemReady === true && (
            <Tooltip content="Application process & database responsive">
              <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-mono font-semibold uppercase tracking-wider bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                APP ONLINE
              </span>
            </Tooltip>
          )}
          {systemReady === false && (
            <Tooltip content="Database disconnected or backend service unavailable">
              <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-mono font-semibold uppercase tracking-wider bg-rose-50 text-rose-700 border border-rose-200 dark:bg-rose-950/40 dark:text-rose-300 dark:border-rose-800">
                <AlertCircle className="h-3 w-3 text-status-critical" />
                SERVICE DEGRADED
              </span>
            </Tooltip>
          )}
          {systemReady === null && (
            <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-mono font-semibold uppercase tracking-wider bg-stone-100 text-stone-600 border border-stone-200 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700">
              <Server className="h-3 w-3 animate-pulse" />
              CONNECTING...
            </span>
          )}

          <span className="hidden md:inline-block text-2xs font-mono text-stone-400 dark:text-stone-500">
            {appVersion}
          </span>
        </div>
      </div>

      {/* Right side: Actions (Theme Toggle & Account Menu) */}
      <div className="flex items-center gap-2 sm:gap-3">
        {/* Theme Toggle Button */}
        <Tooltip content={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}>
          <button
            type="button"
            onClick={toggleTheme}
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-stone-200 dark:border-brand-slate-border text-stone-600 dark:text-stone-300 hover:bg-stone-100 dark:hover:bg-slate-800 transition-colors"
            aria-label="Toggle theme"
          >
            {theme === 'dark' ? (
              <Sun className="h-4 w-4 text-amber-400" />
            ) : (
              <Moon className="h-4 w-4 text-stone-600" />
            )}
          </button>
        </Tooltip>

        <div className="h-5 w-px bg-stone-200 dark:bg-brand-slate-border mx-1" />

        {/* Account Menu */}
        <AccountMenu />
      </div>
    </header>
  );
};
