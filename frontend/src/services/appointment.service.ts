import { Appointment } from '../types';
import { apiClient, USE_MOCK_API, mockDelay } from './api';
import { mockDb } from '../mocks/mockDb';

export const appointmentService = {
  async getAppointments(): Promise<Appointment[]> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getAppointments(), 200);
    }
    const response = await apiClient.get('/api/v1/appointments');
    return response.data;
  },

  async addAppointment(apt: Omit<Appointment, 'id'>): Promise<Appointment> {
    if (USE_MOCK_API) {
      const created = mockDb.addAppointment(apt);
      return mockDelay(created, 300);
    }
    const response = await apiClient.post('/api/v1/appointments', apt);
    return response.data;
  },

  async updateAppointment(id: string, updates: Partial<Appointment>): Promise<Appointment> {
    if (USE_MOCK_API) {
      const updated = mockDb.updateAppointment(id, updates);
      if (!updated) throw new Error('Appointment not found');
      return mockDelay(updated, 250);
    }
    const response = await apiClient.patch(`/api/v1/appointments/${id}`, updates);
    return response.data;
  },

  async deleteAppointment(id: string): Promise<void> {
    if (USE_MOCK_API) {
      mockDb.deleteAppointment(id);
      return mockDelay(undefined, 200);
    }
    await apiClient.delete(`/api/v1/appointments/${id}`);
  },
};

