import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { useDemo } from '../../context/DemoContext';
import {
  DemoModeBanner,
  DemoScenarioManagerModal,
  GuidedWalkthroughBar,
} from '../demo';

export const AppShell: React.FC = () => {
  const { demoStatus, scenarioVersion } = useDemo();
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState<boolean>(() => {
    return localStorage.getItem('rampart_sidebar_collapsed') === 'true';
  });

  const toggleSidebar = () => {
    setIsSidebarCollapsed((prev) => {
      const next = !prev;
      localStorage.setItem('rampart_sidebar_collapsed', String(next));
      return next;
    });
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#F4F4F4] dark:bg-[#0D0F14] transition-colors font-sans antialiased text-[#1F1F1F] dark:text-[#ECECF4]">
      {/* Dark frosted navigation sidebar */}
      <Sidebar isCollapsed={isSidebarCollapsed} onToggleCollapse={toggleSidebar} />

      {/* Main content column */}
      <div className="flex flex-col flex-1 min-w-0 h-screen overflow-hidden">
        <Header />
        <DemoModeBanner />

        {/* Scrollable workspace area */}
        <main className="flex-1 overflow-y-auto p-6 md:p-8 bg-[#F4F4F4] dark:bg-[#0D0F14]">
          <div className="max-w-7xl mx-auto space-y-6">
            <Outlet key={`${demoStatus?.scenario_id || 'operational'}-${scenarioVersion}`} />
          </div>
        </main>

        <GuidedWalkthroughBar />
      </div>

      <DemoScenarioManagerModal />
    </div>
  );
};
