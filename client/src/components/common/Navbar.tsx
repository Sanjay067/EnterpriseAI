import React from 'react';
import { UserProfile } from '../../types';
import { useTheme } from '../../theme/ThemeContext';

interface NavbarProps {
  activeView: string;
  viewTitles: Record<string, { title: string; crumb: string }>;
  searchQuery: string;
  setSearchQuery: (q: string) => void;
  searchInputRef: React.RefObject<HTMLInputElement>;
  selectedUser: UserProfile | null;
  onLogout: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  activeView,
  viewTitles,
  searchQuery,
  setSearchQuery,
  searchInputRef,
  selectedUser,
  onLogout,
}) => {
  const { resolvedTheme, toggleTheme } = useTheme();
  const current = viewTitles[activeView] || { title: 'Governed Memory', crumb: 'Platform' };

  return (
    <header className="fixed top-0 left-[260px] right-0 h-16 bg-surface-container-lowest/95 dark:bg-[#0f172a]/95 backdrop-blur border-b border-outline-variant/60 dark:border-[#1e293b] z-40 px-5 flex items-center justify-between shadow-sm">
      {/* Left: Breadcrumbs */}
      <div className="flex items-center gap-3 min-w-0 flex-1 mr-4">
        <div className="flex items-center gap-1.5 text-on-surface-variant font-body-sm text-xs truncate">
          <span className="hover:text-on-surface transition-colors cursor-pointer truncate">
            {current.crumb}
          </span>
          <span className="material-symbols-outlined text-[14px] text-outline flex-shrink-0">
            chevron_right
          </span>
          <span className="font-semibold text-on-surface truncate">
            {current.title}
          </span>
        </div>
      </div>

      {/* Right: Search, Theme Toggle, Role Chip, Profile, Logout */}
      <div className="flex items-center gap-2.5 flex-shrink-0">
        {/* Search Input */}
        <div className="relative hidden md:flex items-center">
          <span className="material-symbols-outlined absolute left-2.5 text-outline text-[16px] pointer-events-none">
            search
          </span>
          <input
            ref={searchInputRef}
            type="text"
            placeholder="Search workspace... (/)"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-36 lg:w-48 h-8 pl-8 pr-7 rounded-lg border border-outline-variant bg-surface-container-low text-on-surface text-xs placeholder:text-outline focus:outline-none focus:border-secondary transition-colors"
          />
          <kbd className="absolute right-2 px-1 rounded bg-surface-container font-mono text-[9px] text-outline border border-outline-variant pointer-events-none">
            /
          </kbd>
        </div>

        {/* Theme Toggle */}
        <button
          onClick={toggleTheme}
          title={resolvedTheme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
          className="w-8 h-8 rounded-lg border border-outline-variant flex items-center justify-center text-on-surface-variant hover:text-on-surface hover:bg-surface-container transition-colors cursor-pointer flex-shrink-0"
        >
          <span className="material-symbols-outlined text-[17px]">
            {resolvedTheme === 'dark' ? 'light_mode' : 'dark_mode'}
          </span>
        </button>

        {/* Single-line Role Badge */}
        {selectedUser && (
          <div className="hidden xl:flex items-center flex-shrink-0">
            <span
              title={selectedUser.role || (selectedUser.is_org_admin ? 'Admin' : 'Member')}
              className="font-mono text-[11px] px-2.5 py-1 rounded-full whitespace-nowrap bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 border border-teal-300/60 dark:border-teal-500/40 font-medium truncate max-w-[170px]"
            >
              {selectedUser.role || (selectedUser.is_org_admin ? 'Admin' : 'Member')}
            </span>
          </div>
        )}

        <div className="h-5 w-px bg-outline-variant/60 hidden sm:block flex-shrink-0"></div>

        {/* Profile Info */}
        {selectedUser && (
          <div className="flex items-center gap-2 flex-shrink-0">
            <div className="text-right hidden sm:block">
              <div className="font-semibold text-xs text-on-surface leading-tight truncate max-w-[110px]">
                {selectedUser.email.split('@')[0]}
              </div>
              <div className="font-mono text-[10px] text-on-surface-variant leading-tight truncate max-w-[110px]">
                {selectedUser.email}
              </div>
            </div>

            <div className="w-7 h-7 rounded-full bg-primary-container text-on-primary font-mono text-[11px] flex items-center justify-center font-bold border border-outline-variant flex-shrink-0 shadow-sm">
              {selectedUser.email.slice(0, 2).toUpperCase()}
            </div>

            <button
              onClick={onLogout}
              title="Sign out"
              className="p-1 rounded-lg text-outline hover:text-error hover:bg-error-container/20 transition-colors flex-shrink-0"
            >
              <span className="material-symbols-outlined text-[18px]">logout</span>
            </button>
          </div>
        )}
      </div>
    </header>
  );
};
