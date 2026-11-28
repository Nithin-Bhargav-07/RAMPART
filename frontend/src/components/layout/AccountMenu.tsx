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
      icon: <ShieldAlert className="h-3.5 w-3.5 text-[#1F1F1F] dark:text-[#ECECF4]" />,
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
        <div className="flex items-center gap-2 p-1.5 rounded-lg hover:bg-[#F4F4F4] dark:hover:bg-[#202635] transition-colors border border-transparent hover:border-[#E5E5E5] dark:hover:border-[#2B3241]">
          <div className="h-7 w-7 rounded-full bg-[#1F1F1F] dark:bg-white text-white dark:text-[#1F1F1F] flex items-center justify-center font-bold text-xs shadow-2xs">
            {user?.username ? user.username.charAt(0).toUpperCase() : <User className="h-3.5 w-3.5" />}
          </div>
          <div className="hidden sm:flex flex-col text-left leading-tight">
            <span className="text-xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4] font-mono">
              {user?.username || 'admin'}
            </span>
            <span className="text-3xs text-[#777777] dark:text-[#A1A5B5] font-mono">
              Operator
            </span>
          </div>
        </div>
      }
      items={menuItems}
    />
  );
};
