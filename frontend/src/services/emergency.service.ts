import {
  DailySummaryPreview,
  DailySummarySendResult,
  EmergencyContact,
  EmergencyEvent,
} from '../types';
import { apiClient, USE_MOCK_API, mockDelay } from './api';
import { mockDb } from '../mocks/mockDb';

export const emergencyService = {
  async getContacts(): Promise<EmergencyContact[]> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getEmergencyContacts(), 200);
    }
    const response = await apiClient.get('/api/v1/emergency/contacts');
    return response.data;
  },

  async addContact(contact: Omit<EmergencyContact, 'id'>): Promise<EmergencyContact> {
    if (USE_MOCK_API) {
      const added = mockDb.addEmergencyContact(contact);
      return mockDelay(added, 300);
    }
    const response = await apiClient.post('/api/v1/emergency/contacts', contact);
    return response.data;
  },

  async updateContact(id: string, updates: Partial<EmergencyContact>): Promise<EmergencyContact> {
    if (USE_MOCK_API) {
      const updated = mockDb.updateEmergencyContact(id, updates);
      if (!updated) throw new Error('Emergency contact not found');
      return mockDelay(updated, 250);
    }
    const response = await apiClient.patch(`/api/v1/emergency/contacts/${id}`, updates);
    return response.data;
  },

  async deleteContact(id: string): Promise<void> {
    if (USE_MOCK_API) {
      mockDb.deleteEmergencyContact(id);
      return mockDelay(undefined, 200);
    }
    await apiClient.delete(`/api/v1/emergency/contacts/${id}`);
  },

  async triggerSOS(notes?: string): Promise<EmergencyEvent> {
    if (USE_MOCK_API) {
      const event = mockDb.triggerSOS(notes);
      return mockDelay(event, 350);
    }
    const response = await apiClient.post('/api/v1/emergency/sos', { notes });
    return response.data;
  },

  async getEvents(): Promise<EmergencyEvent[]> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getEmergencyEvents(), 200);
    }
    const response = await apiClient.get('/api/v1/emergency/events');
    return response.data;
  },

  async resolveEvent(id: string): Promise<void> {
    if (USE_MOCK_API) {
      mockDb.resolveEmergencyEvent(id);
      return mockDelay(undefined, 200);
    }
    await apiClient.post(`/api/v1/emergency/events/${id}/resolve`);
  },

  async getDailySummaryPreview(): Promise<DailySummaryPreview> {
    if (USE_MOCK_API) {
      const today = new Date().toISOString().slice(0, 10);
      const contacts = mockDb
        .getEmergencyContacts()
        .filter((c) => Boolean(c.email && c.email.trim()))
        .map((c) => ({
          id: c.id,
          name: c.name,
          relationship: c.relationship,
          email: c.email || '',
          phone: c.phone,
          isPrimary: c.isPrimary,
        }));
      return mockDelay(
        {
          summaryDate: today,
          summaryDateLabel: new Date().toDateString(),
          generatedAt: new Date().toISOString(),
          elderName: 'Senior Elder',
          headline: 'Mock daily summary preview',
          plainTextSummary: 'Mock summary preview generated locally.',
          metrics: {
            dosesTotal: 0,
            dosesTaken: 0,
            dosesUpcoming: 0,
            dosesMissed: 0,
            medicationsAddedToday: 0,
            checkinsToday: 0,
            newPainsToday: 0,
            painChangesToday: 0,
            painsResolvedToday: 0,
            activePainsTotal: 0,
            reportsAddedToday: 0,
            reportUpdatesToday: 0,
            appointmentsToday: 0,
            chatMessagesToday: 0,
            chatbotActionsToday: 0,
            sosEventsToday: 0,
          },
          sections: [],
          eligibleEmailContacts: contacts,
        },
        200
      );
    }
    const response = await apiClient.get('/api/v1/emergency/daily-summary');
    return response.data;
  },

  async sendDailySummaryEmail(payload?: {
    contactIds?: string[];
    customNote?: string;
  }): Promise<DailySummarySendResult> {
    if (USE_MOCK_API) {
      const preview = await this.getDailySummaryPreview();
      return mockDelay(
        {
          summaryDate: preview.summaryDate,
          summaryDateLabel: preview.summaryDateLabel,
          elderName: preview.elderName,
          totalTargeted: preview.eligibleEmailContacts.length,
          sentCount: 0,
          simulatedCount: preview.eligibleEmailContacts.length,
          failedCount: 0,
          message: 'Simulated daily summary email dispatch in mock mode.',
          recipients: preview.eligibleEmailContacts.map((c) => ({
            contactId: c.id,
            name: c.name,
            relationship: c.relationship,
            email: c.email,
            status: 'simulated',
          })),
          summaryPreview: preview,
        },
        350
      );
    }
    const response = await apiClient.post(
      '/api/v1/emergency/daily-summary/send',
      payload ?? {}
    );
    return response.data;
  },
};

