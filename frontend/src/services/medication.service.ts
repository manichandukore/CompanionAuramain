import { Medication, MedicationDose } from '../types';
import { apiClient, USE_MOCK_API, mockDelay } from './api';
import { mockDb } from '../mocks/mockDb';

export const medicationService = {
  async getMedications(): Promise<Medication[]> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getMedications(), 200);
    }
    const response = await apiClient.get('/api/v1/medications');
    return response.data;
  },

  async addMedication(medication: Omit<Medication, 'id'>): Promise<Medication> {
    if (USE_MOCK_API) {
      const added = mockDb.addMedication(medication);
      return mockDelay(added, 300);
    }
    const response = await apiClient.post('/api/v1/medications', medication);
    return response.data;
  },

  async updateMedication(id: string, updates: Partial<Medication>): Promise<Medication> {
    if (USE_MOCK_API) {
      const updated = mockDb.updateMedication(id, updates);
      if (!updated) throw new Error('Medication not found');
      return mockDelay(updated, 250);
    }
    const response = await apiClient.patch(`/api/v1/medications/${id}`, updates);
    return response.data;
  },

  async deleteMedication(id: string): Promise<void> {
    if (USE_MOCK_API) {
      mockDb.deleteMedication(id);
      return mockDelay(undefined, 200);
    }
    await apiClient.delete(`/api/v1/medications/${id}`);
  },

  async getTodayDoses(): Promise<MedicationDose[]> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getDoses(), 200);
    }
    const response = await apiClient.get('/api/v1/medications/doses/today');
    return response.data;
  },

  async markDoseStatus(doseId: string, status: 'taken' | 'missed' | 'skipped' | 'pending'): Promise<MedicationDose> {
    if (USE_MOCK_API) {
      const updated = mockDb.markDoseStatus(doseId, status as 'taken' | 'missed' | 'pending');
      if (!updated) throw new Error('Dose not found');
      return mockDelay(updated, 200);
    }
    const response = await apiClient.post(`/api/v1/medications/doses/${doseId}/status`, { status });
    return response.data;
  },

  async snoozeDose(doseId: string, minutes?: number): Promise<MedicationDose> {
    if (USE_MOCK_API) {
      const dose = mockDb.getDoses().find((d) => d.id === doseId);
      if (!dose) throw new Error('Dose not found');
      return mockDelay(dose, 200);
    }
    const response = await apiClient.post(`/api/v1/medications/doses/${doseId}/snooze`, {
      minutes,
    });
    return response.data;
  },

  async getDueReminders(): Promise<import('../types').DueMedicationReminder[]> {
    if (USE_MOCK_API) {
      return [];
    }
    const response = await apiClient.get('/api/v1/medications/reminders/due');
    return response.data;
  },
};

