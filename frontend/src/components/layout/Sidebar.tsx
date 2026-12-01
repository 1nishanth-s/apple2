import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Cpu,
  RefreshCw,
  Folder,
  History,
  Settings,
  Sparkles,
} from 'lucide-react';

export const Sidebar: React.FC = () => {
  const navItems = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/build', label: 'Build a PC', icon: Cpu },
    { to: '/upgrade', label: 'Upgrade a PC', icon: RefreshCw },
    { to: '/my-builds', label: 'My Builds', icon: Folder },
    { to: '/my-upgrades', label: 'My Upgrades', icon: Folder },
    { to: '/history', label: 'History', icon: History },
    { to: '/settings', label: 'Settings', icon: Settings },
  ];

  return (
    <aside className="w-56 shrink-0 border-r border-[#DECDB3] bg-[#E6D5B8] flex flex-col justify-between p-3 select-none">
      <div className="space-y-1">
        <div className="px-3 py-2 text-[10px] font-mono font-bold uppercase tracking-wider text-[#635D50]">
          Navigation
        </div>
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium transition ${
                  isActive
                    ? 'bg-[#B34230] text-[#FFFDF8] font-semibold shadow-sm'
                    : 'text-[#2B2923]/85 hover:text-[#2B2923] hover:bg-[#DECDB3]/70'
                }`
              }
            >
              <Icon size={16} />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </div>

      <div className="rounded-xl border border-[#DECDB3] bg-[#FFFDF8] p-3 shadow-sm">
        <div className="flex items-center gap-2 text-xs font-semibold text-[#2B2923] mb-1">
          <Sparkles size={13} className="text-[#B34230]" />
          <span>ML Inference</span>
        </div>
        <p className="text-[11px] text-[#635D50] leading-snug">
          Predictions strictly isolated to CPU Multi-Core & GPU Graphics pipelines.
        </p>
      </div>
    </aside>
  );
};
