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
    <header className="sticky top-0 z-20 flex h-16 w-full items-center justify-between border-b border-[#E1E5EB] dark:border-[#303946] bg-white/95 dark:bg-[#11151C]/95 px-6 backdrop-blur-md transition-colors">
      {/* Left side: System status badge */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          {systemReady === true && (
            <Tooltip content="Application process & database responsive">
              <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-mono font-semibold uppercase tracking-wider bg-[#EBF6F1] text-[#245942] border border-[#B6DEC9] dark:bg-[#1B2B23] dark:text-[#7BCBB0] dark:border-[#2D4A3B]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#55A985] animate-pulse" />
                APP ONLINE
              </span>
            </Tooltip>
          )}
          {systemReady === false && (
            <Tooltip content="Database disconnected or backend service unavailable">
              <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-mono font-semibold uppercase tracking-wider bg-[#FDF1F2] text-[#8B2127] border border-[#F4B6BA] dark:bg-[#2D1B1E] dark:text-[#F09B9F] dark:border-[#4F2B30]">
                <AlertCircle className="h-3 w-3 text-[#E36B72]" />
                SERVICE DEGRADED
              </span>
            </Tooltip>
          )}
          {systemReady === null && (
            <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-mono font-semibold uppercase tracking-wider bg-[#F4F5F7] text-[#626C7A] border border-[#E1E5EB] dark:bg-[#252D38] dark:text-[#A0A8B5] dark:border-[#303946]">
              <Server className="h-3 w-3 animate-pulse text-[#8992A0] dark:text-[#737E8D]" />
              CONNECTING...
            </span>
          )}

          <span className="hidden md:inline-block text-2xs font-mono text-[#8992A0] dark:text-[#737E8D]">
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
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#E1E5EB] dark:border-[#303946] text-[#626C7A] dark:text-[#A0A8B5] hover:bg-[#F4F5F7] dark:hover:bg-[#252D38] transition-colors"
            aria-label="Toggle theme"
          >
            {theme === 'dark' ? (
              <Sun className="h-4 w-4 text-[#D6A34D]" />
            ) : (
              <Moon className="h-4 w-4 text-[#626C7A]" />
            )}
          </button>
        </Tooltip>

        <div className="h-5 w-px bg-[#E1E5EB] dark:bg-[#303946] mx-1" />

        {/* Account Menu */}
        <AccountMenu />
      </div>
    </header>
  );
};
