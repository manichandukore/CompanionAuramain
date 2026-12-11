import React from 'react';
import { NavLink, Link } from 'react-router-dom';
import { useAppStore } from '../../store';
import {
  LayoutDashboard,
  Bot,
  ClipboardCheck,
  Activity,
  Pill,
  FileText,
  LineChart,
  Watch,
  CalendarDays,
  ShieldAlert,
  Settings,
  HelpCircle,
  X,
} from 'lucide-react';

const NAV_ITEMS = [
  { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard, materialIcon: 'grid_view' },
  { name: 'Aura Assistant', path: '/aura', icon: Bot, materialIcon: 'smart_toy' },
  { name: 'Daily Check-In', path: '/check-in', icon: ClipboardCheck, materialIcon: 'fact_check' },
  { name: 'Body Map', path: '/body-map', icon: Activity, materialIcon: 'accessibility_new' },
  { name: 'Medications', path: '/medications', icon: Pill, materialIcon: 'pill' },
  { name: 'Medical Reports', path: '/reports', icon: FileText, materialIcon: 'description' },
  { name: 'Health Analytics', path: '/analytics', icon: LineChart, materialIcon: 'monitoring' },
  { name: 'Smartwatch Monitoring', path: '/smartwatch', icon: Watch, materialIcon: 'watch' },
  { name: 'Appointments', path: '/appointments', icon: CalendarDays, materialIcon: 'event_available' },
  { name: 'Emergency Contacts', path: '/emergency', icon: ShieldAlert, materialIcon: 'emergency' },
  { name: 'Profile & Settings', path: '/settings', icon: Settings, materialIcon: 'tune' },
];

export const Sidebar: React.FC = () => {
  const { isSidebarOpen, setSidebarOpen, user } = useAppStore();

  return (
    <>
      {/* Mobile Backdrop */}
      {isSidebarOpen && (
        <div
          role="presentation"
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-40 bg-black/40 backdrop-blur-xs lg:hidden transition-opacity"
        />
      )}

      {/* Main Sidebar */}
      <aside
        className={`fixed left-0 top-0 h-screen w-[240px] bg-white border-r border-[#CBD9E2] shadow-sm z-50 flex flex-col justify-between select-none transition-transform duration-200 ease-in-out ${
          isSidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="flex flex-col flex-1 overflow-y-auto">
          {/* Logo Header */}
          <div className="h-[68px] px-space-md flex items-center justify-between border-b border-[#E7EDF0] shrink-0">
            <Link to="/dashboard" className="flex items-center gap-space-xs text-left">
              <div className="w-9 h-9 rounded-lg bg-primary-container text-white flex items-center justify-center font-bold text-lg shadow-sm">
                SS
              </div>
              <div className="flex flex-col">
                <span className="font-headline-sm text-headline-sm text-primary-container leading-none font-bold">
                  Senior Sathi
                </span>
                <span className="font-label-sm text-[11px] text-secondary font-medium tracking-tight mt-0.5">
                  Elder Care Ecosystem
                </span>
              </div>
            </Link>

            {/* Mobile Close Button */}
            <button
              type="button"
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden p-1.5 rounded-lg text-secondary hover:bg-slate-100"
              aria-label="Close menu"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Navigation Links */}
          <nav className="p-space-xs flex flex-col gap-1" aria-label="Main Navigation">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `min-h-[44px] px-[14px] py-[10px] rounded-lg flex items-center gap-space-xs transition-colors text-sm ${
                    isActive
                      ? 'bg-surface-container-low text-primary-container border-l-[3px] border-primary-container font-semibold'
                      : 'text-secondary hover:bg-surface-container-low hover:text-on-surface'
                  }`
                }
              >
                <item.icon className="w-5 h-5 shrink-0" />
                <span className="font-label-md text-label-md truncate">{item.name}</span>
              </NavLink>
            ))}
          </nav>
        </div>

        {/* Caregiver Sync Status & Support Footer */}
        <div className="p-space-xs flex flex-col gap-2 border-t border-outline-variant/20 shrink-0">
          <div className="bg-surface-container-low border border-outline-variant/30 rounded-lg p-space-xs flex items-start gap-2">
            <span className="inline-block w-2.5 h-2.5 rounded-full bg-tertiary-container mt-1 shrink-0 animate-pulse" />
            <div className="flex flex-col min-w-0">
              <span className="font-label-sm text-label-sm text-on-surface font-semibold truncate">
                Caregiver linked
              </span>
              <span className="font-label-sm text-[12px] text-secondary truncate">
                {user.primaryCaregiver?.name || 'Caregiver (Son)'} • Active
              </span>
            </div>
          </div>

          <Link
            to="/settings"
            onClick={() => setSidebarOpen(false)}
            className="min-h-[44px] px-[14px] py-[10px] rounded-lg text-secondary hover:bg-surface-container-low hover:text-on-surface flex items-center gap-space-xs transition-colors"
          >
            <HelpCircle className="w-5 h-5 shrink-0" />
            <span className="font-label-md text-label-md">Help & Support</span>
          </Link>
        </div>
      </aside>
    </>
  );
};

