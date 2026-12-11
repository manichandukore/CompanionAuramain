import { User } from '../types';
import {
  apiClient,
  USE_MOCK_API,
  mockDelay,
  getAuthToken,
  setAuthToken,
  clearAuthToken,
} from './api';
import { mockDb } from '../mocks/mockDb';

export interface LoginCredentials {
  identifier: string; // email or phone
  password?: string;
  otp?: string;
  rememberMe?: boolean;
}

export interface RegisterPayload {
  name: string;
  email: string;
  phone: string;
  age: number;
  gender: string;
  city: string;
  password?: string;
  caregiverName?: string;
  caregiverPhone?: string;
}

export const authService = {
  async login(credentials: LoginCredentials): Promise<{ user: User; token: string }> {
    if (USE_MOCK_API) {
      const user = mockDb.getUser();
      const token = `mock_jwt_token_${Date.now()}`;
      setAuthToken(token);
      return mockDelay({ user, token }, 300);
    }
    const response = await apiClient.post('/api/v1/auth/login', credentials);
    const { user, token } = response.data;
    setAuthToken(token);
    return { user, token };
  },

  async register(payload: RegisterPayload): Promise<{ user: User; token: string }> {
    if (USE_MOCK_API) {
      const newUser: User = {
        id: `usr_${Date.now()}`,
        name: payload.name,
        email: payload.email,
        phone: payload.phone,
        age: payload.age,
        gender: payload.gender,
        city: payload.city,
        primaryCaregiver: payload.caregiverName
          ? {
              name: payload.caregiverName,
              relationship: 'Family Member',
              phone: payload.caregiverPhone || '',
              status: 'active',
            }
          : undefined,
        preferences: {
          fontSize: 'normal',
          highContrast: false,
          voiceHints: true,
          smsNotifications: true,
          whatsappAlerts: true,
          emailSummary: true,
          caregiverSync: true,
        },
      };
      mockDb.updateUser(newUser);
      const token = `mock_jwt_token_${Date.now()}`;
      setAuthToken(token);
      return mockDelay({ user: newUser, token }, 400);
    }
    const response = await apiClient.post('/api/v1/auth/register', payload);
    const { user, token } = response.data;
    setAuthToken(token);
    return { user, token };
  },

  async requestPasswordReset(identifier: string): Promise<{ success: boolean; message: string }> {
    if (USE_MOCK_API) {
      return mockDelay({
        success: true,
        message: `A secure verification code has been dispatched to ${identifier}.`,
      }, 350);
    }
    const response = await apiClient.post('/api/v1/auth/forgot-password', { identifier });
    return response.data;
  },

  async getCurrentUser(): Promise<User | null> {
    if (!getAuthToken()) return null;
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getUser(), 100);
    }
    try {
      const response = await apiClient.get('/api/v1/auth/me');
      return response.data || null;
    } catch {
      clearAuthToken();
      return null;
    }
  },

  async updateProfile(updates: Partial<User>): Promise<User> {
    if (USE_MOCK_API) {
      const updated = mockDb.updateUser(updates);
      return mockDelay(updated, 250);
    }

    const profilePayload: Record<string, unknown> = {};
    if (updates.name) profilePayload.name = updates.name;
    if (updates.phone) profilePayload.phone = updates.phone;
    if (updates.city) profilePayload.city = updates.city;
    if (updates.bloodGroup) profilePayload.bloodGroup = updates.bloodGroup;
    if (updates.age) profilePayload.age = updates.age;
    if (updates.gender) profilePayload.gender = updates.gender;

    let updatedUser: User;
    if (Object.keys(profilePayload).length > 0) {
      const res = await apiClient.patch('/api/v1/users/me', profilePayload);
      updatedUser = res.data;
    } else {
      const res = await apiClient.get('/api/v1/users/me');
      updatedUser = res.data;
    }

    if (updates.preferences) {
      const prefRes = await apiClient.patch('/api/v1/users/me/preferences', updates.preferences);
      updatedUser.preferences = prefRes.data;
    }

    return updatedUser;
  },

  async updatePreferences(preferences: Partial<User['preferences']>): Promise<User['preferences']> {
    if (USE_MOCK_API) {
      const updated = mockDb.updateUser({ preferences: { ...mockDb.getUser().preferences, ...preferences } });
      return mockDelay(updated.preferences, 200);
    }
    const res = await apiClient.patch('/api/v1/users/me/preferences', preferences);
    return res.data;
  },

  async logout(): Promise<void> {
    if (!USE_MOCK_API && getAuthToken()) {
      try {
        await apiClient.post('/api/v1/auth/logout');
      } catch {
        // Ignored on logout
      }
    }
    clearAuthToken();
  },
};

