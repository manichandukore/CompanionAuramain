import { HealthCheckIn, Symptom, WellnessSummary } from '../types';
import { apiClient, USE_MOCK_API, mockDelay } from './api';
import { mockDb } from '../mocks/mockDb';

export const healthService = {
  // Check-Ins
  async getCheckIns(): Promise<HealthCheckIn[]> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getCheckIns(), 200);
    }
    const response = await apiClient.get('/api/v1/health/check-ins');
    return response.data;
  },

  async saveCheckIn(checkIn: Omit<HealthCheckIn, 'id' | 'timestamp'>): Promise<HealthCheckIn> {
    if (USE_MOCK_API) {
      const record = mockDb.saveCheckIn(checkIn);
      return mockDelay(record, 300);
    }
    const response = await apiClient.post('/api/v1/health/check-ins', checkIn);
    return response.data;
  },

  // Symptoms & Body Map
  async getSymptoms(): Promise<Symptom[]> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getSymptoms(), 200);
    }
    const response = await apiClient.get('/api/v1/health/symptoms');
    return response.data;
  },

  async addSymptom(symptom: Omit<Symptom, 'id' | 'loggedAt'>): Promise<Symptom> {
    if (USE_MOCK_API) {
      const saved = mockDb.addSymptom(symptom);
      return mockDelay(saved, 300);
    }
    const response = await apiClient.post('/api/v1/health/symptoms', symptom);
    return response.data;
  },

  async updateSymptom(id: string, updates: Partial<Symptom>): Promise<Symptom> {
    if (USE_MOCK_API) {
      const updated = mockDb.updateSymptom(id, updates);
      if (!updated) throw new Error('Symptom not found');
      return mockDelay(updated, 250);
    }
    const response = await apiClient.patch(`/api/v1/health/symptoms/${id}`, updates);
    return response.data;
  },

  async resolveSymptom(id: string): Promise<Symptom> {
    if (USE_MOCK_API) {
      const resolved = mockDb.resolveSymptom(id);
      if (!resolved) throw new Error('Symptom not found');
      return mockDelay(resolved, 250);
    }
    const response = await apiClient.post(`/api/v1/health/symptoms/${id}/resolve`);
    return response.data;
  },

  async deleteSymptom(id: string): Promise<void> {
    if (USE_MOCK_API) {
      mockDb.deleteSymptom(id);
      return mockDelay(undefined, 200);
    }
    await apiClient.delete(`/api/v1/health/symptoms/${id}`);
  },

  // Wellness Summary & Analytics
  async getWellnessSummary(period: '7d' | '30d' | '90d' = '7d'): Promise<WellnessSummary> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getWellnessSummary(period), 250);
    }
    const response = await apiClient.get(`/api/v1/health/analytics?period=${period}`);
    return response.data;
  },

  async getDetailedAnalytics(period: '7d' | '30d' | '90d' = '7d'): Promise<any> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getWellnessSummary(period), 250);
    }
    const response = await apiClient.get(`/api/v1/analytics/overview?period=${period}`);
    return response.data;
  },
};

