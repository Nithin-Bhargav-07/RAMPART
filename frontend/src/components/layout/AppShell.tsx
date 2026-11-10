import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Header } from './Header';

export const AppShell: React.FC = () => {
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
    <div className="flex h-screen w-screen overflow-hidden bg-brand-ivory dark:bg-brand-slate-shell transition-colors font-sans antialiased text-stone-900 dark:text-stone-100">
      {/* Dark frosted navigation sidebar */}
      <Sidebar isCollapsed={isSidebarCollapsed} onToggleCollapse={toggleSidebar} />

      {/* Main content column */}
      <div className="flex flex-col flex-1 min-w-0 h-screen overflow-hidden">
        <Header />

        {/* Scrollable workspace area */}
        <main className="flex-1 overflow-y-auto p-6 md:p-8 bg-brand-ivory dark:bg-brand-slate-shell">
          <div className="max-w-7xl mx-auto space-y-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};
