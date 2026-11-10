import React from 'react';
import { User, LogOut, ShieldAlert } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { Dropdown, DropdownItem } from '../ui/Dropdown';

export const AccountMenu: React.FC = () => {
  const { user, logout } = useAuth();

  const handleLogout = async () => {
    try {
      await logout();
    } catch (err) {
      console.error('Logout error:', err);
    }
  };

  const menuItems: (DropdownItem | 'divider')[] = [
    {
      id: 'user-info',
      label: `Role: Administrator`,
      disabled: true,
      icon: <ShieldAlert className="h-3.5 w-3.5 text-brand-teal" />,
    },
    'divider',
    {
      id: 'logout',
      label: 'Sign out',
      icon: <LogOut className="h-3.5 w-3.5" />,
      onClick: handleLogout,
      destructive: true,
    },
  ];

  return (
    <Dropdown
      align="right"
      trigger={
        <div className="flex items-center gap-2 p-1.5 rounded-lg hover:bg-stone-100 dark:hover:bg-slate-800 transition-colors border border-transparent hover:border-stone-200 dark:hover:border-slate-700">
          <div className="h-7 w-7 rounded-full bg-brand-teal text-white flex items-center justify-center font-bold text-xs shadow-xs">
            {user?.username ? user.username.charAt(0).toUpperCase() : <User className="h-3.5 w-3.5" />}
          </div>
          <div className="hidden sm:flex flex-col text-left leading-tight">
            <span className="text-xs font-semibold text-stone-800 dark:text-stone-200 font-mono">
              {user?.username || 'admin'}
            </span>
            <span className="text-3xs text-stone-500 dark:text-stone-400 font-mono">
              Operator
            </span>
          </div>
        </div>
      }
      items={menuItems}
    />
  );
};
