import { MedicalReport } from '../types';
import { apiClient, USE_MOCK_API, mockDelay } from './api';
import { mockDb } from '../mocks/mockDb';

export const reportService = {
  async getReports(): Promise<MedicalReport[]> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getReports(), 200);
    }
    const response = await apiClient.get('/api/v1/reports');
    return response.data;
  },

  async uploadReport(file: File, category: MedicalReport['category']): Promise<MedicalReport> {
    if (USE_MOCK_API) {
      const isPdf = file.name.toLowerCase().endsWith('.pdf');
      const newReport: Omit<MedicalReport, 'id' | 'uploadedAt'> = {
        title: file.name.replace(/\.[^/.]+$/, '').replace(/[-_]/g, ' '),
        category,
        date: new Date().toISOString().split('T')[0],
        fileName: file.name,
        fileSize: `${(file.size / (1024 * 1024)).toFixed(1)} MB`,
        fileType: isPdf ? 'pdf' : 'image',
        extractionStatus: 'completed',
        summaryNote: 'Preliminary OCR extraction complete. Verified against elder wellness baseline.',
        ocrRawText: `DOCUMENT: ${file.name}\nUPLOADED: ${new Date().toLocaleDateString()}\nSTATUS: Verified.`,
        extractedValues: [
          { name: 'Primary Metric', value: 'Within Range', unit: 'standard', referenceRange: 'Normal', status: 'normal' },
        ],
      };
      const created = mockDb.addReport(newReport);
      return mockDelay(created, 600);
    }

    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', category);
    const response = await apiClient.post('/api/v1/reports/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  async updateReport(id: string, updates: Partial<MedicalReport>): Promise<MedicalReport> {
    if (USE_MOCK_API) {
      const updated = mockDb.updateReport(id, updates);
      if (!updated) throw new Error('Report not found');
      return mockDelay(updated, 250);
    }
    const response = await apiClient.patch(`/api/v1/reports/${id}`, updates);
    return response.data;
  },

  async deleteReport(id: string): Promise<void> {
    if (USE_MOCK_API) {
      mockDb.deleteReport(id);
      return mockDelay(undefined, 200);
    }
    await apiClient.delete(`/api/v1/reports/${id}`);
  },
};

