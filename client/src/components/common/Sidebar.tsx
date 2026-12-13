import React from 'react';
import { UserProfile } from '../../types';

interface SidebarProps {
  activeView: 'overview' | 'kb' | 'roles' | 'audit' | 'approvals' | 'query';
  setActiveView: (view: 'overview' | 'kb' | 'roles' | 'audit' | 'approvals' | 'query') => void;
  auditCount: number;
  approvalsCount: number;
  selectedUser: UserProfile | null;
  users: UserProfile[];
  onSelectUser: (user: UserProfile) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeView,
  setActiveView,
  auditCount,
  approvalsCount,
  selectedUser,
  users,
  onSelectUser,
}) => {
  const navItems = [
    {
      id: 'query' as const,
      label: 'Knowledge Assistant',
      icon: 'chat_bubble',
      badge: null,
    },
    {
      id: 'kb' as const,
      label: 'Knowledge Bases',
      icon: 'dataset',
      badge: null,
    },
    {
      id: 'approvals' as const,
      label: 'Approval Queue',
      icon: 'verified',
      badge: approvalsCount > 0 ? approvalsCount : null,
      badgeColor: 'bg-amber-500/20 text-amber-300 border border-amber-500/30',
    },
    {
      id: 'audit' as const,
      label: 'Audit Log',
      icon: 'rule',
      badge: auditCount > 0 ? auditCount : null,
      badgeColor: 'bg-slate-800 text-slate-300 border border-slate-700',
    },
    {
      id: 'roles' as const,
      label: 'Roles & Access',
      icon: 'security',
      badge: null,
    },
    {
      id: 'overview' as const,
      label: 'System Overview',
      icon: 'dashboard',
      badge: null,
    },
  ];

  return (
    <aside className="fixed left-0 top-0 h-full w-[260px] bg-[#17304f] dark:bg-[#0f172a] z-50 flex flex-col border-r border-slate-700/50 dark:border-[#1e293b] select-none shadow-lg">
      {/* Brand Header */}
      <div className="h-16 px-4 flex items-center gap-3 border-b border-white/10 dark:border-[#1e293b]">
        <div className="w-8 h-8 rounded-lg bg-teal-600 flex items-center justify-center text-white shadow-sm flex-shrink-0">
          <span className="material-symbols-outlined text-[20px]">lock</span>
        </div>
        <div className="flex flex-col">
          <span className="font-semibold text-[15px] text-white tracking-tight leading-tight">
            Governed Memory
          </span>
          <span className="font-mono text-[10px] text-teal-300 tracking-wider uppercase font-medium">
            Enterprise Knowledge AI
          </span>
        </div>
      </div>

      {/* Organization Indicator */}
      <div className="px-3.5 py-3">
        <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-black/20 dark:bg-slate-900/80 border border-white/10 dark:border-[#1e293b] text-slate-200 text-xs">
          <span className="material-symbols-outlined text-[16px] text-teal-400 flex-shrink-0">domain</span>
          <span className="truncate font-semibold tracking-tight">
            {selectedUser?.org_name || 'Novavita BioPharma Inc.'}
          </span>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 px-3 py-1.5 space-y-1 overflow-y-auto">
        <div className="px-3 py-1 font-mono text-[10px] uppercase tracking-wider text-slate-300/80 font-bold">
          Navigation
        </div>
        {navItems.map((item) => {
          const isActive = activeView === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveView(item.id)}
              className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all text-left ${
                isActive
                  ? 'bg-white text-[#0f172a] dark:bg-teal-500/15 dark:text-teal-300 dark:border dark:border-teal-500/30 font-semibold shadow-sm'
                  : 'text-slate-300 hover:bg-white/10 dark:hover:bg-slate-800/60 hover:text-white'
              }`}
            >
              <div className="flex items-center gap-2.5">
                <span
                  className={`material-symbols-outlined text-[19px] ${
                    isActive ? 'text-teal-600 dark:text-teal-400' : 'text-slate-400'
                  }`}
                >
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </div>
              {item.badge !== null && (
                <span
                  className={`px-2 py-0.5 rounded-full font-mono text-[10px] font-semibold ${
                    item.badgeColor || 'bg-slate-800 text-slate-200'
                  }`}
                >
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Active Persona Simulator */}
      {users.length > 1 && (
        <div className="px-3.5 py-3 border-t border-white/10 dark:border-[#1e293b] bg-black/10">
          <label className="block text-[11px] uppercase text-slate-300/80 mb-1.5 font-semibold tracking-wider">
            Active Role Persona
          </label>
          <div className="relative">
            <select
              value={selectedUser?.user_id || ''}
              onChange={(e) => {
                const u = users.find((user) => user.user_id === e.target.value);
                if (u) onSelectUser(u);
              }}
              style={{ backgroundColor: '#0f1f38', color: '#e2e8f0' }}
              className="w-full h-8 rounded-lg bg-[#0f1f38] dark:bg-[#1e293b] text-slate-200 border border-slate-600/60 dark:border-[#334155] text-xs px-2.5 focus:outline-none focus:border-teal-400 cursor-pointer appearance-none pr-7 shadow-inner"
            >
              {users.map((u) => (
                <option
                  key={u.user_id}
                  value={u.user_id}
                  style={{ backgroundColor: '#0f172a', color: '#e2e8f0' }}
                  className="bg-[#0f172a] text-slate-200"
                >
                  {u.email.split('@')[0]} ({u.role || (u.is_org_admin ? 'Admin' : 'Member')})
                </option>
              ))}
            </select>
            <span className="material-symbols-outlined absolute right-2 top-2 text-[14px] text-slate-400 pointer-events-none">
              expand_more
            </span>
          </div>
        </div>
      )}

      {/* Compliance Badge Footer */}
      <div className="p-3 border-t border-white/10 dark:border-[#1e293b]">
        <div className="p-2.5 rounded-lg bg-black/20 dark:bg-slate-900/80 border border-white/10 dark:border-[#1e293b] flex items-center justify-between text-slate-300">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-teal-400 text-[18px]">verified_user</span>
            <span className="text-xs text-slate-200 font-medium">Audit Ledger</span>
          </div>
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-teal-950/80 border border-teal-500/40 text-teal-300 font-semibold tracking-wide">
            TAMPER-EVIDENT
          </span>
        </div>
      </div>
    </aside>
  );
};
