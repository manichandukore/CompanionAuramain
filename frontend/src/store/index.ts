import { create } from 'zustand';
import { User } from '../types';
import { mockDb } from '../mocks/mockDb';
import { authService } from '../services/auth.service';
import { USE_MOCK_API } from '../services/api';

export interface ToastMessage {
  id: string;
  type: 'success' | 'info' | 'warning' | 'error';
  title: string;
  message?: string;
  duration?: number;
}

interface AppState {
  user: User;
  isSidebarOpen: boolean;
  fontSize: 'normal' | 'large' | 'extra-large';
  highContrast: boolean;
  toasts: ToastMessage[];
  isSosModalOpen: boolean;

  // Actions
  setUser: (user: User) => void;
  updateUserPreferences: (prefs: Partial<User['preferences']>) => Promise<void>;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  setFontSize: (size: 'normal' | 'large' | 'extra-large') => void;
  setHighContrast: (contrast: boolean) => void;
  addToast: (toast: Omit<ToastMessage, 'id'>) => void;
  removeToast: (id: string) => void;
  openSosModal: () => void;
  closeSosModal: () => void;
}

const getStoredUser = (): User => {
  try {
    const raw = localStorage.getItem('senior_sathi_current_user');
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed && parsed.name && parsed.preferences) {
        return parsed;
      }
    }
  } catch {}
  return mockDb.getUser();
};

const initialUser = getStoredUser();

export const useAppStore = create<AppState>((set, get) => ({
  user: initialUser,
  isSidebarOpen: false,
  fontSize: initialUser.preferences?.fontSize || 'normal',
  highContrast: initialUser.preferences?.highContrast || false,
  toasts: [],
  isSosModalOpen: false,

  setUser: (user) => {
    localStorage.setItem('senior_sathi_current_user', JSON.stringify(user));
    set({
      user,
      fontSize: user.preferences?.fontSize || 'normal',
      highContrast: user.preferences?.highContrast || false,
    });
  },
  updateUserPreferences: async (prefs) => {
    const currentPrefs = get().user.preferences || {};
    const newPrefs = { ...currentPrefs, ...prefs };

    if (!USE_MOCK_API) {
      try {
        await authService.updatePreferences(prefs);
      } catch (err) {
        console.error('Failed to sync preferences to backend:', err);
      }
    } else {
      mockDb.updateUser({ preferences: newPrefs });
    }

    const updatedUser = { ...get().user, preferences: newPrefs };
    localStorage.setItem('senior_sathi_current_user', JSON.stringify(updatedUser));
    set({
      user: updatedUser,
      fontSize: newPrefs.fontSize || 'normal',
      highContrast: newPrefs.highContrast || false,
    });
  },
  toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
  setSidebarOpen: (open) => set({ isSidebarOpen: open }),
  setFontSize: (size) => {
    set({ fontSize: size });
    get().updateUserPreferences({ fontSize: size });
  },
  setHighContrast: (contrast) => {
    set({ highContrast: contrast });
    get().updateUserPreferences({ highContrast: contrast });
  },
  addToast: (toast) => {
    const id = `toast_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
    const newToast: ToastMessage = { ...toast, id };
    set((state) => ({ toasts: [...state.toasts, newToast] }));
    const dur = toast.duration || 4500;
    setTimeout(() => {
      get().removeToast(id);
    }, dur);
  },
  removeToast: (id) =>
    set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })),
  openSosModal: () => set({ isSosModalOpen: true }),
  closeSosModal: () => set({ isSosModalOpen: false }),
}));

