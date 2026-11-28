import React, { useEffect, useState } from 'react';
import { Sun, Moon, Server, AlertCircle } from 'lucide-react';
import { useTheme } from '../../context/ThemeContext';
import { useDemo } from '../../context/DemoContext';
import { AccountMenu } from './AccountMenu';
import { getHealth, getReadiness } from '../../api/health';
import { Tooltip } from '../ui/Tooltip';

export const Header: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const { demoStatus, scenarioVersion } = useDemo();
  const [systemReady, setSystemReady] = useState<boolean | null>(null);
  const [appVersion, setAppVersion] = useState<string>('v0.1.0');
  const [operatingMode, setOperatingMode] = useState<string>('OPERATIONAL');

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
          if (health.operating_mode) {
            setOperatingMode(health.operating_mode);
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
  }, [demoStatus?.active, scenarioVersion]);

  const effectiveMode = demoStatus?.active ? 'DEMO' : operatingMode;

  return (
    <header className="sticky top-0 z-20 flex h-16 w-full items-center justify-between border-b border-[#E5E5E5] dark:border-[#2B3241] bg-white/95 dark:bg-[#10131A]/95 px-6 backdrop-blur-md transition-colors">
      {/* Left side: System status badge */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          {systemReady === true && (
            <Tooltip content="Application process & database responsive">
              <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-mono font-semibold uppercase tracking-wider bg-[#EBF6F1] text-[#245942] border border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#59B99A] animate-pulse" />
                APP ONLINE
              </span>
            </Tooltip>
          )}
          {systemReady === false && (
            <Tooltip content="Database disconnected or backend service unavailable">
              <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-mono font-semibold uppercase tracking-wider bg-[#FDF1F2] text-[#8B2127] border border-[#F4B6BA] dark:bg-[#2B171A] dark:text-[#EF727C] dark:border-[#4E2228]">
                <AlertCircle className="h-3 w-3 text-[#EF727C]" />
                SERVICE DEGRADED
              </span>
            </Tooltip>
          )}
          {systemReady === null && (
            <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-2xs font-mono font-semibold uppercase tracking-wider bg-[#F4F4F4] text-[#777777] border border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]">
              <Server className="h-3 w-3 animate-pulse text-[#999999] dark:text-[#777F90]" />
              CONNECTING...
            </span>
          )}

          <span className="hidden md:inline-block text-2xs font-mono text-[#999999] dark:text-[#777F90]">
            {appVersion}
          </span>

          {effectiveMode === 'DEMO' && (
            <span className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-2xs font-mono font-semibold uppercase tracking-wider bg-[#FDF9ED] text-[#7B5B28] border border-[#E8DAB2] dark:bg-[#282216] dark:text-[#E6B45C] dark:border-[#463923]">
              DEMO MODE
            </span>
          )}
          {effectiveMode === 'TEST' && (
            <span className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-2xs font-mono font-semibold uppercase tracking-wider bg-[#EEF2F6] text-[#2C4A6F] border border-[#C3D2E5] dark:bg-[#1A2533] dark:text-[#88A9CE] dark:border-[#2C3E55]">
              TEST MODE
            </span>
          )}
        </div>
      </div>

      {/* Right side: Actions (Theme Toggle & Account Menu) */}
      <div className="flex items-center gap-2 sm:gap-3">
        {/* Theme Toggle Button */}
        <Tooltip content={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}>
          <button
            type="button"
            onClick={toggleTheme}
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] text-[#777777] dark:text-[#A1A5B5] hover:bg-[#F4F4F4] dark:hover:bg-[#202635] transition-colors"
            aria-label="Toggle theme"
          >
            {theme === 'dark' ? (
              <Sun className="h-4 w-4 text-[#E6B45C]" />
            ) : (
              <Moon className="h-4 w-4 text-[#1F1F1F]" />
            )}
          </button>
        </Tooltip>

        <div className="h-5 w-px bg-[#E5E5E5] dark:bg-[#2B3241] mx-1" />

        {/* Account Menu */}
        <AccountMenu />
      </div>
    </header>
  );
};
