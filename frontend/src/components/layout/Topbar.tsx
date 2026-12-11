import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate, Link } from 'react-router-dom';
import { useAppStore } from '../../store';
import {
  Menu,
  Bell,
  Calendar,
  Users,
  AlertTriangle,
  ChevronDown,
  LogOut,
  User as UserIcon,
  Settings as SettingsIcon,
  Check,
} from 'lucide-react';
import { authService } from '../../services/auth.service';
import { apiClient, hasAuthToken, USE_MOCK_API } from '../../services/api';
import { auraBridge } from '../../services/auraBridge.service';

const ROUTE_NAMES: Record<string, string> = {
  '/dashboard': 'Health Overview',
  '/aura': 'Aura Clinical Companion',
  '/check-in': 'Daily Check-In',
  '/body-map': 'Interactive Body Map',
  '/medications': 'Medication Schedule',
  '/reports': 'Medical Report Analyzer',
  '/analytics': 'Health Analytics',
  '/appointments': 'Appointments & Reminders',
  '/emergency': 'Emergency Contacts & SOS',
  '/settings': 'Profile & Preferences',
};

export const Topbar: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { toggleSidebar, user, openSosModal, addToast } = useAppStore();
  const isAuthenticated = Boolean(user?.id && (USE_MOCK_API || hasAuthToken()));
  const [isProfileMenuOpen, setIsProfileMenuOpen] = useState(false);
  const [isCaregiverMenuOpen, setIsCaregiverMenuOpen] = useState(false);
  const [isNotifMenuOpen, setIsNotifMenuOpen] = useState(false);
  const [notifications, setNotifications] = useState<Array<{
    id: string;
    title: string;
    message: string;
    category: string;
    isRead: boolean;
    actionUrl?: string;
    createdAt?: string;
  }>>([]);

  const fetchNotifications = async () => {
    if (!isAuthenticated || USE_MOCK_API) return;
    try {
      const res = await apiClient.get('/api/v1/notifications', { params: { limit: 12 } });
      setNotifications(Array.isArray(res.data) ? res.data : []);
    } catch {
      // Ignore transient offline error
    }
  };

  useEffect(() => {
    void fetchNotifications();
    if (USE_MOCK_API) return;
    const interval = window.setInterval(() => void fetchNotifications(), 30000);
    const unsub = auraBridge.subscribeToDataChanges(() => void fetchNotifications());
    return () => {
      window.clearInterval(interval);
      unsub();
    };
  }, [isAuthenticated]);

  const unreadCount = notifications.filter((n) => !n.isRead).length;

  const markNotificationRead = async (id: string) => {
    if (USE_MOCK_API) {
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, isRead: true } : n)));
      return;
    }
    try {
      await apiClient.patch(`/api/v1/notifications/${id}`, { isRead: true });
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, isRead: true } : n)));
    } catch {
      // Ignore
    }
  };

  const currentPageTitle = ROUTE_NAMES[location.pathname] || 'Healthcare Portal';
  const todayFormatted = new Date().toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
  });

  const handleLogout = async () => {
    await authService.logout();
    addToast({
      type: 'info',
      title: 'Logged out successfully',
      message: 'You have been signed out of Senior Sathi.',
    });
    navigate('/login');
  };

  return (
    <header className="fixed top-0 left-0 lg:left-[240px] right-0 h-[68px] bg-white/95 backdrop-blur-md border-b border-[#CBD9E2] z-40 px-4 sm:px-6 lg:px-space-xl flex items-center justify-between shadow-xs">
      {/* Left: Mobile Toggle & Breadcrumbs */}
      <div className="flex items-center gap-3 sm:gap-space-md">
        <button
          type="button"
          onClick={toggleSidebar}
          className="lg:hidden p-2 rounded-lg text-secondary hover:bg-surface-container-low hover:text-on-surface transition-colors"
          aria-label="Open sidebar"
        >
          <Menu className="w-6 h-6" />
        </button>

        <div className="flex items-center gap-2 font-label-md text-label-md text-secondary">
          <Link to="/dashboard" className="hover:text-on-surface transition-colors hidden sm:inline">
            Senior Sathi
          </Link>
          <span className="text-outline-variant hidden sm:inline">/</span>
          <span className="text-on-surface font-semibold truncate max-w-[180px] sm:max-w-none">
            {currentPageTitle}
          </span>
        </div>

        <div className="h-4 w-[1px] bg-outline-variant/40 hidden md:block" />

        <div className="hidden md:flex items-center gap-1.5 px-space-xs py-1 rounded bg-surface border border-outline-variant/30 font-label-sm text-label-sm text-secondary">
          <Calendar className="w-4 h-4 text-primary" />
          <span>Today, {todayFormatted}</span>
        </div>
      </div>

      {/* Right: Actions, SOS, Notifications & Profile */}
      <div className="flex items-center gap-2 sm:gap-space-md">
        {/* Sync Pill */}
        <div className="hidden xl:flex items-center gap-2 px-space-xs py-1 rounded-full bg-surface-container border border-outline-variant/40 font-label-sm text-label-sm text-on-secondary-container">
          <span className="w-2 h-2 rounded-full bg-tertiary" />
          <span>Last synced: 8:45 AM</span>
        </div>

        {/* Emergency SOS Button */}
        <button
          type="button"
          onClick={openSosModal}
          className="min-h-[40px] px-3 sm:px-3.5 py-1.5 rounded-lg bg-error-container hover:bg-[#ffdad6]/80 text-error font-semibold text-xs sm:text-sm flex items-center gap-1.5 transition-colors border border-error/20 shadow-xs"
          title="Emergency Help & SOS Dispatch"
        >
          <AlertTriangle className="w-4 h-4 text-error" />
          <span className="font-bold">SOS</span>
        </button>

        {/* Notifications */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              const next = !isNotifMenuOpen;
              setIsNotifMenuOpen(next);
              if (next) void fetchNotifications();
            }}
            className="min-h-[44px] min-w-[44px] p-2 relative rounded-lg text-secondary hover:bg-surface-container-low hover:text-on-surface transition-colors flex items-center justify-center"
            aria-label={`View notifications${unreadCount > 0 ? `, ${unreadCount} unread` : ''}`}
          >
            <Bell className="w-5 h-5" />
            {unreadCount > 0 && (
              <span className="absolute top-1.5 right-1.5 min-w-[18px] h-[18px] px-1 rounded-full bg-error text-white text-[10px] font-bold flex items-center justify-center ring-2 ring-white">
                {unreadCount > 9 ? '9+' : unreadCount}
              </span>
            )}
          </button>

          {isNotifMenuOpen && (
            <div className="absolute right-0 mt-2 w-80 max-w-[90vw] rounded-2xl bg-white border border-outline-variant/40 shadow-xl p-3 z-50 space-y-2">
              <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                <span className="text-xs font-bold text-on-surface">Alerts &amp; Medication Reminders</span>
                <span className="text-[11px] font-semibold text-primary">{unreadCount} unread</span>
              </div>
              {notifications.length === 0 ? (
                <p className="text-xs text-secondary py-4 text-center">No recent notifications right now.</p>
              ) : (
                <div className="max-h-72 overflow-y-auto space-y-2 pr-1">
                  {notifications.map((n) => (
                    <div
                      key={n.id}
                      className={`p-2.5 rounded-xl border text-left transition-colors ${
                        n.isRead ? 'bg-slate-50/70 border-slate-100' : 'bg-[#F0F9F8] border-[#0F766E]/25'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="text-xs font-bold text-on-surface leading-snug">{n.title}</p>
                        {!n.isRead && (
                          <button
                            type="button"
                            onClick={() => void markNotificationRead(n.id)}
                            title="Mark as read"
                            className="p-1 rounded hover:bg-white text-primary shrink-0"
                          >
                            <Check className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </div>
                      <p className="text-[11px] text-secondary mt-0.5 leading-snug">{n.message}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Caregiver Switcher Pill */}
        <div className="relative hidden lg:block">
          <button
            type="button"
            onClick={() => setIsCaregiverMenuOpen(!isCaregiverMenuOpen)}
            className="min-h-[44px] flex items-center gap-1.5 px-space-xs py-1 rounded-lg border border-outline-variant/40 bg-surface-container-lowest text-secondary hover:text-on-surface hover:bg-surface transition-colors font-label-sm text-label-sm"
          >
            <Users className="w-4 h-4 text-primary" />
            <span>{user.primaryCaregiver?.name || 'Caregiver (Son)'}</span>
            <ChevronDown className="w-3.5 h-3.5 text-secondary" />
          </button>

          {isCaregiverMenuOpen && (
            <div className="absolute right-0 mt-2 w-56 rounded-xl bg-white border border-outline-variant/30 shadow-lg p-2 z-50 text-left">
              <span className="text-xs font-bold text-secondary uppercase px-2 py-1 block">Linked Caregivers</span>
              <div className="p-2 rounded-lg bg-surface-container-low flex items-center justify-between">
                <div>
                  <p className="text-xs font-semibold text-on-surface">{user.primaryCaregiver?.name || 'Caregiver Example'}</p>
                  <p className="text-[11px] text-secondary">Primary • Full Permission</p>
                </div>
                <span className="w-2 h-2 rounded-full bg-tertiary" />
              </div>
              <div className="p-2 rounded-lg hover:bg-slate-50 transition-colors mt-1">
                <p className="text-xs font-semibold text-on-surface">Pooja Sharma (Daughter)</p>
                <p className="text-[11px] text-secondary">Secondary Caregiver</p>
              </div>
            </div>
          )}
        </div>

        {/* User Profile Pill */}
        <div className="relative">
          <button
            type="button"
            onClick={() => setIsProfileMenuOpen(!isProfileMenuOpen)}
            className="flex items-center gap-space-xs pl-space-xs border-l border-outline-variant/30 min-h-[44px]"
            aria-label="User profile menu"
          >
            <div className="w-8 h-8 rounded-full bg-primary text-white flex items-center justify-center font-bold text-xs ring-1 ring-outline-variant/40">
              {user.name.split(' ').map((n) => n[0]).join('')}
            </div>
            <div className="hidden xl:flex flex-col text-left">
              <span className="font-label-md text-label-md text-on-surface font-semibold leading-tight truncate max-w-[120px]">
                {user.name}
              </span>
              <span className="font-label-sm text-[11px] text-secondary leading-tight">
                Age {user.age} • {user.city}
              </span>
            </div>
            <ChevronDown className="w-4 h-4 text-secondary hidden xl:block" />
          </button>

          {isProfileMenuOpen && (
            <div className="absolute right-0 mt-2 w-52 rounded-xl bg-white border border-outline-variant/30 shadow-lg p-1.5 z-50">
              <div className="px-3 py-2 border-b border-slate-100 mb-1">
                <p className="text-xs font-bold text-slate-800">{user.name}</p>
                <p className="text-[11px] text-slate-500 truncate">{user.email}</p>
              </div>
              <Link
                to="/settings"
                onClick={() => setIsProfileMenuOpen(false)}
                className="flex items-center gap-2 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 rounded-lg"
              >
                <UserIcon className="w-4 h-4 text-slate-500" />
                <span>Profile Details</span>
              </Link>
              <Link
                to="/settings"
                onClick={() => setIsProfileMenuOpen(false)}
                className="flex items-center gap-2 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 rounded-lg"
              >
                <SettingsIcon className="w-4 h-4 text-slate-500" />
                <span>Accessibility & Settings</span>
              </Link>
              <button
                type="button"
                onClick={() => {
                  setIsProfileMenuOpen(false);
                  handleLogout();
                }}
                className="w-full flex items-center gap-2 px-3 py-2 text-xs font-medium text-error hover:bg-error-container/20 rounded-lg transition-colors mt-1"
              >
                <LogOut className="w-4 h-4" />
                <span>Sign Out</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

